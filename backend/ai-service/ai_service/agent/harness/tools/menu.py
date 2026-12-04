from enum import StrEnum

from langchain_core.tools import BaseTool

from ai_service.agent.harness.tools.core.business import (
    get_logistics,
    get_order,
    get_product,
    list_after_sales,
    list_orders,
    list_products,
    search_products,
)
from ai_service.agent.harness.tools.core.guidance import expand_tools
from ai_service.agent.harness.tools.core.rag import search_knowledge


class ToolCategory(StrEnum):
    """
    工具的类别
    """

    BUSINESS = "BUSINESS"  # 业务类型工具
    KNOWLEDGE = "KNOWLEDGE"  # 知识检索类型工具
    GUIDANCE = "GUIDANCE"  # 引导类型工具(load_skill)


class ToolMenu:
    """
    工具目录：主要管理工具信息
    """

    def __init__(self, tools: list[tuple[BaseTool, ToolCategory]]):
        self.tools = tools  # 接收工具完整信息（工具对象以及工具类别）
        self.tool_categories = {
            tool.name: category for tool, category in tools
        }  # 接收工具对象和工具类比之间映射关系

    def get_agent_tools(self) -> list[BaseTool]:
        """
        职责: 返回所有的工具对象
        :return:
        """
        return [tool for tool, _ in self.tools]

    def get_tool_category(self, tool_name: str):
        """
        职责： 根据工具名获取工具类别
        :param tool_name:
        :return:
        """
        return self.tool_categories[tool_name]


# 实例对象
TOOL_MENU = ToolMenu(
    [
        # BUSINESS 领域
        (search_products, ToolCategory.BUSINESS),
        (get_product, ToolCategory.BUSINESS),
        (list_orders, ToolCategory.BUSINESS),
        (get_order, ToolCategory.BUSINESS),
        (get_logistics, ToolCategory.BUSINESS),
        (list_after_sales, ToolCategory.BUSINESS),
        (list_products, ToolCategory.BUSINESS),
        # RAG 领域
        (search_knowledge, ToolCategory.KNOWLEDGE),
        # GUIDANCE 领域
        (expand_tools, ToolCategory.GUIDANCE),
    ]
)
