import asyncio
import time
from dataclasses import replace
from typing import Any

from fastapi import HTTPException, status
from langchain.agents.structured_output import StructuredOutputError
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.errors import GraphRecursionError
from sqlalchemy.ext.asyncio import AsyncSession

from ai_service.agent.harness.prompt.system_prompt import PROMPT_VERSION
from ai_service.agent.harness.run.context import AgentRunContext
from ai_service.agent.harness.run.parser import build_messages
from ai_service.agent.harness.run.structured_output import AgentStructuredOutput
from ai_service.agent.harness.tools.tool_router import select_candidate_tools
from ai_service.agent.harness.validator.validator import (
    InvalidAgentOutputError,
    Validator,
)
from shopagent.common.settings import get_settings
from shopagent.infra.auth import CurrentUser, create_access_token
from shopagent.infra.logger import LOG
from shopagent.schemas.api.ai_service import AgentRunRequest
from shopagent.schemas.enums import UserRole
from shopagent.schemas.orm.ai_service import AgentTrace, AgentTraceStatus


class MaxRetryExceededError(Exception):
    """Agent 耗尽最大重试次数，仍未生成有效输出"""


class AgentBudgetExceededError(Exception):
    """Agent 超过运行预算（步数或时间）"""


def _structure_error_feedback(error_detail: str) -> BaseMessage:
    return HumanMessage(
        content=(
            "你上一次的输出未通过结构化输出校验，具体错误如下：\n"
            f"{error_detail}\n"
            "请修正结果，重新输出。\n"
            "只要结果，不要附加解释。"
        )
    )


def _output_invalid_feedback(error_detail: str) -> BaseMessage:
    """把上一次的无效输出与纠错要求拼进上下文，让模型自我修正。"""
    return HumanMessage(
        content=(
            "你上一次的输出未通过护栏校验，不是用户该看到的合法回答。\n"
            "具体错误如下：\n"
            f"{error_detail}\n"
            "请修正结果，重新输出。\n"
            "只要结果，不要附加解释。"
        )
    )


class AgentExecutor:
    def __init__(self, db_session: AsyncSession, agent: Any):
        self._settings = get_settings()
        self._db = db_session
        self._agent = agent
        self._validator = Validator(db_session)

    async def start_run(
        self,
        payload: AgentRunRequest,
    ) -> AgentStructuredOutput:
        """
        开始一次 Agent 调用。

        1. 创建 AgentTrace 对象.
        2. 调用 Agent 执行.
        3. 根据 Agent 执行结果记录状态.
        4. 提交事务
        5. 返回最终结果.

        """

        user = CurrentUser(
            user_id=payload.user_id,
            role=UserRole.USER,  # 只有 "user" 角色会调用 ai service
        )

        # 工具调用 ecommerce 服务时会需要用户 token
        user_token = create_access_token(user)

        # 创建 AgentTrace
        agent_trace = AgentTrace(
            conversation_id=payload.conversation_id,
            status=AgentTraceStatus.RUNNING,
            model_name=self._settings.llm_model,
            prompt_version=PROMPT_VERSION,
        )

        self._db.add(agent_trace)
        # 审计类记录及时入库，后面有长时 LLM 调用
        await self._db.commit()

        # 创建 Context
        run_context = AgentRunContext(
            access_token=user_token,
            trace_id=agent_trace.id,
        )

        # 调用 Agent 执行
        start_time = time.perf_counter()
        try:
            run_result = await self._invoke_agent(
                payload=payload,
                context=run_context,
                trace=agent_trace,
            )

            agent_trace.status = AgentTraceStatus.COMPLETED
            agent_trace.result = run_result.model_dump()

            return run_result

        except MaxRetryExceededError as e:
            # 自我纠错, 超过最大重试次数
            LOG.exception("Max retry exceeded")
            agent_trace.status = AgentTraceStatus.FAILED
            agent_trace.result = {"text": f"超最大重试次数: {e}"}

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI智能体执行出错, 自我纠错超最大重试次数",
            )

        except Exception as e:  # noqa
            # 其他运行时错误, 审计录入
            LOG.exception("Agent execution failed")
            agent_trace.status = AgentTraceStatus.FAILED
            agent_trace.result = {"text": f"AI 执行出错，原因:{e}"}

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="AI智能体执行出错",
            )

        finally:
            # 统计时间、记录入库
            end_time = time.perf_counter()
            agent_trace.latency_ms = int((end_time - start_time) * 1000)

            if agent_trace.status == AgentTraceStatus.RUNNING:
                agent_trace.status = AgentTraceStatus.FAILED
                agent_trace.result = {"text": "AI 执行超时或异常终止"}

            LOG.info(f"Agent run completed in {agent_trace.latency_ms} ms")
            await self._db.commit()

    async def _invoke_agent(
        self,
        payload: AgentRunRequest,
        context: AgentRunContext,
        trace: AgentTrace,
    ) -> AgentStructuredOutput | None:

        # 构建 LangChain 标准消息对象
        messages = build_messages(payload)

        # Jev 意图路由：在模型调用前圈定本轮候选工具（渐进式披露）
        candidate_tools = await select_candidate_tools(messages)
        context = replace(context, candidate_tools=candidate_tools)

        # 构建 config
        usage_callback = UsageMetadataCallbackHandler()
        config = {
            "callbacks": [usage_callback],
            # LangGraph 默认 recursion_limit 是 10007, 这里用 agent_max_steps 覆盖
            "recursion_limit": self._settings.agent_max_steps,
        }

        # Agent invoke
        last_error: Exception | None = None
        max_attempts = self._settings.llm_max_output_attempts
        deadline = time.monotonic() + self._settings.agent_run_timeout_seconds
        try:
            for attempt in range(1, max_attempts + 1):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise AgentBudgetExceededError(
                        f"Agent 执行超过 {self._settings.agent_run_timeout_seconds} 秒预算"
                    )
                try:
                    async with asyncio.timeout(remaining):
                        state = await self._agent.ainvoke(
                            # 这个字典里其他 key，可见 AgentState 定义
                            {"messages": messages},
                            context=context,
                            config=config,
                        )

                    # 按接口约定字段 structured_response 提取结构化输出字段
                    structured_response_json = state.get("structured_response", None)
                    if structured_response_json is None:
                        LOG.warning(
                            "Structured response is missing in the agent output"
                        )
                        raise StructuredOutputError(
                            "结构化输出内容中没有 structured_response 字段"
                        )

                    # pydantic 结构化校验
                    structured_output = AgentStructuredOutput.model_validate(
                        structured_response_json
                    )

                    # 护栏校验，如果校验失败，会抛出 InvalidAgentOutputError
                    # 额外副作用：如果出现 澄清类回答 (CLARIFY), 可能会补充 choice 字段
                    validated_output = await self._validator.validate_agent_output(
                        trace.id, structured_output
                    )

                    return validated_output

                except StructuredOutputError as e:
                    # 未通过结构化输出校验，提示模型修正输出
                    last_error = e
                    LOG.warning(
                        f"Structured output error (attempt {attempt}/{max_attempts}): {e}"
                    )
                    if attempt < max_attempts:
                        messages = [*messages, _structure_error_feedback(str(e))]

                except InvalidAgentOutputError as e:
                    # 未通过护栏校验，提示模型修正输出
                    last_error = e
                    LOG.warning(
                        f"Agent output invalid (attempt {attempt}/{max_attempts}): {e}"
                    )
                    if attempt < max_attempts:
                        messages = [*messages, _output_invalid_feedback(str(e))]

                except GraphRecursionError as e:
                    # 达到 LangGraph 步数上限，继续跑只会更慢，直接中止
                    raise AgentBudgetExceededError(
                        f"Agent 达到最大步数限制 {self._settings.agent_max_steps}"
                    ) from e

                except TimeoutError as e:
                    # 单次 run 超出总时间预算
                    raise AgentBudgetExceededError(
                        f"Agent 执行超过 {self._settings.agent_run_timeout_seconds} 秒预算"
                    ) from e

                except Exception:
                    # 别的未知异常直接向上级抛出, 不用重试了。
                    raise

            # 重试次数超过最大值，循环结束，走到这里抛异常
            raise MaxRetryExceededError(
                f"Agent output invalid after {max_attempts} attempts, "
                f"last error: {last_error}"
            ) from last_error

        finally:
            # 审计
            input_tokens, output_tokens = summary_tokens(usage_callback)
            trace.input_tokens = input_tokens
            trace.output_tokens = output_tokens

            await self._db.commit()


def summary_tokens(usage_callback: UsageMetadataCallbackHandler) -> tuple[int, int]:
    """
    统计调用 Agent 期间 Token 的用量
    """

    # TODO: research this struct
    all_model_usages: list[dict[str, Any]] = list(
        usage_callback.usage_metadata.values()
    )

    input_tokens = sum(
        model_usage.get("input_tokens", 0) for model_usage in all_model_usages
    )
    output_tokens = sum(
        model_usage.get("output_tokens", 0) for model_usage in all_model_usages
    )

    return input_tokens, output_tokens
