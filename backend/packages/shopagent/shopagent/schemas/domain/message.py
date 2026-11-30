from __future__ import annotations

from typing import Annotated, Any, Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from shopagent.schemas.enums import MessageContentType, MessageObjectType, ReplyType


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
        strict=True,  # 禁止隐式类型转换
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
    Reply content by AI Service.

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
        reply_type (ReplyType): The type of the AI reply.
        text (str): The text content of the reply.
        summary (str | None): A summary of the reply, if any.
        page_action (PageAction | None): An optional page action associated with the reply.
        choices (list[Choice] | None): A list of selectable choices, if any.
    """

    type: Literal[MessageContentType.AI_REPLY] = (
        MessageContentType.AI_REPLY
    )  # Auto generated field
    reply_type: ReplyType
    text: str
    summary: str | None = None
    page_action: PageAction | None = None
    choices: list[Choice] | None = None


class PageAction(BaseModel):
    """
    Page action message: Represents an action the user can take on a page.

    Example:
    {
        "label": "前往取消订单",
        "description": "进入订单页面和对状态并确认取消",
        "href": "/me/orders/ORDER_001/cancel"
    }

    Attributes:
        label (str): The label of the action.
        description (str): The description of the action.
        href (str): The URL associated with the action.
    """

    label: str
    description: str
    href: str


class Choice(BaseModel):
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
    TextContent | ObjectContent | AiReplyContent,
    Field(discriminator="type"),
]

message_content_adapter = TypeAdapter(MessageContent)
