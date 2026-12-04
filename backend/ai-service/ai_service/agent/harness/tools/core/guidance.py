from typing import Annotated

from langchain.tools import ToolRuntime
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.types import Command

EXPAND_TOOLS_NAME = "expand_tools"


@tool(EXPAND_TOOLS_NAME)
def expand_tools(
    reason: Annotated[str, "为什么当前可用工具不足以回答用户问题"],
    runtime: ToolRuntime,
) -> Command:
    """
    申请开放全部查询工具。
    仅当当前可用工具不足以回答用户问题时调用，调用后下一轮即可使用全部工具。
    """
    # context 是只读的运行时依赖，工具无法修改；可修改的是 state，
    # 这里通过 Command 写入 tools_expanded，供 ToolDisclosureMiddleware 读取
    return Command(
        update={
            "tools_expanded": True,
            "messages": [
                ToolMessage(
                    content=f"已开放全部查询工具（原因：{reason}），请继续处理用户问题。",
                    tool_call_id=runtime.tool_call_id,
                )
            ],
        }
    )
