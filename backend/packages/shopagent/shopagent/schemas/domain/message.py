from __future__ import annotations

from typing import Annotated, Any, Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from shopagent.schemas.base import ViewModel
from shopagent.schemas.enums import MessageContentType, MessageObjectType, ReplyType
from shopagent.schemas.view.user_page import LinkCard


class MessageData(BaseModel):
    role: str
    type: str
    content: dict[str, Any]


class MessageContentBase(BaseModel):
    """
    Base class for all message content types.
    """

    model_config = ConfigDict(
        extra="forbid",  # 禁止出现未定义的字段
        frozen=True,  # 创建后不可修改
    )


class TextContent(MessageContentBase):
    """
    Pure text message content.
    Example:
    {
        "text": "我的订单什么时候发货？"
    }

    Attributes:
        text: pure text content.
    """

    type: Literal[MessageContentType.TEXT] = (
        MessageContentType.TEXT
    )  # Auto generated field
    text: str


class ObjectContent(MessageContentBase):
    """
    Object message: The user clicked on an order or product.
    Example:
    {
        "object_type": "order",
        "object_id": "ORDER_001",
        "query_text": "我想取消"
    }

    Attributes:
        object_type (MessageObjectType): "order" | "product".
        object_id (str): ID of the object.
        query_text (str | None): Optional, only required when something needs to be backfilled.
    """

    type: Literal[MessageContentType.OBJECT] = (
        MessageContentType.OBJECT
    )  # Auto generated field
    object_type: MessageObjectType
    object_id: str
    query_text: str | None = None


class AiReplyContent(MessageContentBase):
    """
    AI 回复的消息内容。

    Example:
    {
        "reply_type": "ANSWER",
        "text": "您的订单已取消。",
        "summary": None,
        "page_action": {...},
        "choices": [...],
    }

    {
        "reply_type": "REQUEST_HANDOFF",
        "text": "我处理不了您的问题，正在为您转接人工客服。",
        "summary": "用户在找茬，你去会会他",
        "page_action": {...},
        "choices": [...],
    }

    Attributes:
        reply_type (ReplyType): AI 回复的类型。
        text (str): 回复的文本内容。
        summary (str | None): 回复的摘要（如有）。
        page_action (LinkCard | None): 可选的页面动作（如有），展示为一个链接卡片。
        choices (list[Choice] | None): 可选的可选择项列表。
    """

    type: Literal[MessageContentType.AI_REPLY] = (
        MessageContentType.AI_REPLY
    )  # Auto generated field
    reply_type: ReplyType
    text: str
    summary: str | None = None
    page_action: LinkCard | None = None
    choices: list[Choice] | None = None


class Choice(ViewModel):
    """
    Choice message: Represents a selectable option in the AI reply.

    Example:
    {
        "object_type": "order",
        "object_id": "ORDER_001",
        "label": "ORDER_001 · 无线耳机、充电线",
        "description": "¥699.00 · 待发货",
    }

    Attributes:
        object_type (MessageObjectType): The type of the object.
        object_id (str): The ID of the object.
        label (str): The label of the choice.
        description (str): The description of the choice.
    """

    object_type: MessageObjectType
    object_id: str
    label: str
    description: str


MessageContent: TypeAlias = Annotated[
    # Message 目前支持这些款式的内容
    TextContent | ObjectContent | AiReplyContent,
    Field(discriminator="type"),
]

message_content_adapter = TypeAdapter(MessageContent)
