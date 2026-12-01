import json
import time
from typing import Any

from fastapi import HTTPException, status
from langchain_core.callbacks import UsageMetadataCallbackHandler
from langchain_core.messages import BaseMessage, HumanMessage
from sqlalchemy.ext.asyncio import AsyncSession

from ai_service.agent.harness.run.context import AgentRunContext
from ai_service.agent.harness.validator.validator import (
    ValidateAgentOutError,
    Validator,
)
from shopagent.common.settings import get_settings
from shopagent.infra.auth import CurrentUser, create_access_token
from shopagent.infra.logger import LOG
from shopagent.schemas.api.ai_service import AgentRunRequest
from shopagent.schemas.enums import UserRole
from shopagent.schemas.orm.ai_service import AgentTrace, AgentTraceStatus


class AgentExecutor:
    def __init__(self, db_session: AsyncSession, agent: Any):
        self._settings = get_settings()
        self._db = db_session
        self._agent = agent
        self._validator = Validator()

    async def start_run(
        self,
        payload: AgentRunRequest,
    ) -> dict[str, Any]:
        """
        Start the execution of an agent run.

        1. Create a trace for an Agent run.
        2. Invoke the Agent to execute.
        3. Record the status based on the Agent execution outcome.
        4. Commit the transaction
        5. Return the final result.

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
            model_name="fixme",  # FIXME
            prompt_version=0,  # FIXME
        )

        self._db.add(agent_trace)
        await self._db.flush()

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

            result = build_result(run_result)

            agent_trace.status = AgentTraceStatus.COMPLETED
            agent_trace.result = result

            return result

        except RuntimeError as e:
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

            LOG.info(f"Agent run completed in {agent_trace.latency_ms} ms")
            await self._db.commit()

    async def _invoke_agent(
        self,
        payload: AgentRunRequest,
        context: AgentRunContext,
        trace: AgentTrace,
    ) -> dict[str, Any] | None:

        # 构建 LangChain 标准消息对象
        messages = build_messages(payload)

        # 构建 config
        usage_callback = UsageMetadataCallbackHandler()
        config = {
            "callbacks": [usage_callback],
        }

        # Agent invoke
        try:
            agent_result = await self._agent.ainvoke(
                {"messages": messages},  # 这个字典里其他 key，可见 AgentState 定义
                context=context,
                config=config,
            )

            return agent_result
        except ValidateAgentOutError:
            LOG.exception("Agent validation failed")

            # 重试纠错

        finally:
            # 审计
            input_tokens, output_tokens = summary_tokens(usage_callback)
            trace.input_tokens = input_tokens
            trace.output_tokens = output_tokens


def build_result(run_result: dict[str, Any]) -> dict[str, Any]:
    """
    构建最终的 Agent 执行结果

    Agent 状态中的 messages 是 LangChain 消息对象，不能直接 JSON 序列化，
    需要先转换为普通字典；其余字段再统一做一次 JSON 往返，保证可写入 JSONB。
    """

    state: dict[str, Any] = run_result or {}
    messages: list[Any] = state.get("messages") or []

    serialized_messages = [
        message.model_dump(mode="json") if isinstance(message, BaseMessage) else message
        for message in messages
    ]

    return json.loads(
        json.dumps(
            {**state, "messages": serialized_messages},
            ensure_ascii=False,
            default=str,
        )
    )


def build_messages(payload: AgentRunRequest) -> list[BaseMessage]:
    """
    根据 AgentRunRequest 构建 LangChain 标准消息对象
    """

    return [HumanMessage(content=payload.messages[-1].content.get("text", ""))]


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
