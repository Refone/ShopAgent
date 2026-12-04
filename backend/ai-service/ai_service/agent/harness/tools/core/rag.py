from typing import Annotated, Any

from langchain.tools import ToolRuntime
from langchain_core.tools import tool

from ai_service.agent.harness.run.context import AgentRunContext
from ai_service.agent.harness.tools.tool_executor import tool_executor
from ai_service.app.services.knowledge import KnowledgeService
from shopagent.infra.pgsql import ai_db_session_factory


@tool
async def search_knowledge(
    query: Annotated[str, "需要查询的平台规则、服务政策或帮助说明"],
    runtime: ToolRuntime[AgentRunContext],
) -> str:
    """
    查询平台知识内容。
    用户询问售后规则、服务政策时调用。
    该工具不用于查询订单、商品、库存、物流进度等实时业务数据。
    """

    async def search_kb() -> dict[str, Any]:
        """查询知识库中的知识内容"""
        async with ai_db_session_factory() as session:
            kb_service = KnowledgeService(session)
            return await kb_service.search_kb()

    return await tool_executor.execute_tool(
        runtime=runtime,
        tool_name="search_knowledge",
        arguments={"query": query},
        operator=lambda: search_kb(),
    )
