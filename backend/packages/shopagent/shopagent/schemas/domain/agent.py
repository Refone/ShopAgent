from typing import Any

from pydantic import BaseModel, Field

from shopagent.schemas.enums import ToolResultCode


class ToolResult(BaseModel):
    """
    业务侧用的

    Attributes:
        success (bool): 工具调用是否成功
        code (ToolResultCode): 工具调用结果码
        message (str): 工具调用结果信息
        data (Any | None): 工具调用返回的数据
    """

    success: bool = Field(description="工具调用是否成功")
    code: ToolResultCode = Field(description="工具调用结果码")
    message: str = Field(description="工具调用结果信息")
    data: Any | None = Field(default=None, description="工具调用返回的数据")
