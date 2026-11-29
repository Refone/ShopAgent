from typing import Literal

from pydantic import BaseModel

from shopagent.schemas.enums import ReplyType


class TextContent(BaseModel):
    """纯文本：用户发的文本 / 人工客服回复。"""

    text: str


class ObjectContent(BaseModel):
    """对象消息：用户点选了订单/商品。"""

    object_type: Literal["order", "product"]
    object_id: str
    query_text: str | None = None


class PageAction(BaseModel):
    label: str
    description: str
    href: str


class Choice(BaseModel):
    object_type: Literal["order", "product"]
    object_id: str
    label: str
    description: str


class AiReplyContent(BaseModel):
    """AI 回复：build_result 整包透传。"""

    reply_type: ReplyType
    text: str
    summary: str | None = None
    page_action: PageAction | None = None
    choices: list[Choice] | None = None


MessageContent = TextContent | ObjectContent | AiReplyContent
