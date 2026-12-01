import json
import time
from typing import Any

from langchain.tools import ToolRuntime

from ai_service.agent.harness.run.context import AgentRunContext
from shopagent.infra.pgsql import ai_db_session_factory
from shopagent.schemas.domain.agent import ToolResult
from shopagent.schemas.enums import ToolResultCode
from shopagent.schemas.orm.ai_service import AgentToolCall


class ToolExecutor:
    async def execute_tool(
        self,
        runtime: ToolRuntime[AgentRunContext],
        tool_name: str,
        arguments: dict[str, Any],
        operator: Any,
    ):
        """
        执行工具并记录调用结果
        """

        # 发送请求获取接口数据
        start_time = time.perf_counter()
        try:
            response: dict = await operator()  # ecommerce 对应的业务工具调用
            tool_result = ToolResult.model_validate(response)

        except Exception as exc:  # noqa
            tool_result = ToolResult(
                success=False,
                code=ToolResultCode.TOOL_CALL_FAILED,
                message=f"业务工具调用失败，无法获取可靠依据，异常原因:{exc}",  # LLM 需要这个信息
            )

        finally:
            end_time = time.perf_counter()

        tool_result_dict = tool_result.model_dump()

        # 工具调用结果入库
        async with ai_db_session_factory() as session:
            # 1. 构建AgentToolCall对象
            agent_tool_call = AgentToolCall(
                trace_id=runtime.context.trace_id,
                tool_call_id=runtime.tool_call_id,
                tool_name=tool_name,
                arguments=arguments,
                result=tool_result_dict,
                success=tool_result.success,
                latency_ms=int((end_time - start_time) * 1000),
            )

            # 2. 入库
            session.add(agent_tool_call)

            # 3. 提交
            await session.commit()

        # 返回结果 Agent -> LLM
        return json.dumps(tool_result_dict, ensure_ascii=False)


tool_executor = ToolExecutor()
