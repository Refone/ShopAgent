from __future__ import annotations

from typing import Any

from pydantic import BaseModel

from shopagent.schemas.base import ViewModel
from shopagent.schemas.enums import MessageObjectType, ReplyType
from shopagent.schemas.view.user_page import LinkCard


class MessageData(BaseModel):
    role: str
    type: str
    content: dict[str, Any]


class TextContent(ViewModel):
    """
    纯文本消息。

    Attributes:
        text (str): 消息的文本内容。

    Example:
    {
        "text": "我的订单什么时候发货？"
    }
    """

    text: str


class ObjectContent(ViewModel):
    """
    对象消息：用户点击了订单或商品。


    Attributes:
        object_type (MessageObjectType): "order" | "product".
        object_id (str): ID of the object.
        query_text (str | None): Optional, only required when something needs to be backfilled.

    Example:
        {
            "object_type": "order",
            "object_id": "ORDER_001",
            "query_text": "我想取消"
        }
    """

    object_type: MessageObjectType
    object_id: str
    query_text: str | None = None


class AiReplyContent(ViewModel):
    """
    AI 回复的消息内容。

    Attributes:
        reply_type (ReplyType): AI 回复的类型。
        text (str): 回复的文本内容。
        summary (str | None): 回复的摘要（如有）。
        page_action (LinkCard | None): 可选的页面动作（如有），展示为一个链接卡片。
        choices (list[Choice] | None): 可选的可选择项列表。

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
    """

    reply_type: ReplyType
    text: str
    summary: str | None = None
    page_action: LinkCard | None = None
    choices: list[Choice] | None = None


class Choice(ViewModel):
    """
    选择消息：表示 AI 回复中的可选项。

    Attributes:
        object_type (MessageObjectType): 对象的类型。
        object_id (str): 对象的 ID。
        label (str): 选项的标签。
        description (str): 选项的描述。

    Example:
    {
        "object_type": "order",
        "object_id": "ORDER_001",
        "label": "ORDER_001 · 无线耳机、充电线",
        "description": "¥699.00 · 待发货",
    }
    """

    object_type: MessageObjectType
    object_id: str
    label: str
    description: str
