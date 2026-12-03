from typing import Any

from pydantic import BaseModel, Field

from shopagent.schemas.enums import ConversationMode, MessageRole, MessageType


class RealtimeEventData(BaseModel):
    """
    实时事件通知数据基类
    """


class NewHandoffEventData(RealtimeEventData):
    """
    新的人工服务请求事件通知数据
    """

    conversation_uuid: str = Field(..., description="会话 UUID")
    handoff_summary: str = Field(..., description="交接摘要")


class NewMessageEventData(RealtimeEventData):
    """
    新消息事件通知数据

    不要乱动这些 key, key 名称和前端约定好了 (前端不知道是谁写的 shit)
    """

    conversation_mode: ConversationMode = Field(
        ..., description="会话模式, 前端通过这个字段更新会话状态"
    )
    uuid: str = Field(..., description="消息 UUID")
    conversation_uuid: str = Field(..., description="会话 UUID")
    role: MessageRole = Field(..., description="消息角色")
    message_type: MessageType = Field(..., description="消息类型")
    content: dict[str, Any] = Field(..., description="消息内容")
    created_at: str = Field(..., description="消息创建时间")
