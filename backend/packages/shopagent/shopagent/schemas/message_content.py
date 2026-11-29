from typing import Literal

from pydantic import BaseModel

from shopagent.schemas.enums import ReplyType


class TextContent(BaseModel):
    """
    Pure text message content.

    Attributes:
        text (str): The text content of the message.
    """

    text: str


class ObjectContent(BaseModel):
    """
    Object message: The user clicked on an order or product.

    Attributes:
        object_type (Literal["order", "product"]): The type of the object.
        object_id (str): The ID of the object.
        query_text (str | None): The query text associated with the object, if any.
    """

    object_type: Literal["order", "product"]
    object_id: str
    query_text: str | None = None


class PageAction(BaseModel):
    """
    Page action message: Represents an action the user can take on a page.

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
    Choice message: Represents a selectable choice for the user.

    Attributes:
        object_type (Literal["order", "product"]): The type of the object.
        object_id (str): The ID of the object.
        label (str): The label of the choice.
        description (str): The description of the choice.
    """

    object_type: Literal["order", "product"]
    object_id: str
    label: str
    description: str


class AiReplyContent(BaseModel):
    """
    Reply content by AI Service.

    Attributes:
        reply_type (ReplyType): The type of the AI reply.
        text (str): The text content of the reply.
        summary (str | None): A summary of the reply, if any.
        page_action (PageAction | None): An optional page action associated with the reply.
        choices (list[Choice] | None): A list of selectable choices, if any.
    """

    reply_type: ReplyType
    text: str
    summary: str | None = None
    page_action: PageAction | None = None
    choices: list[Choice] | None = None


MessageContent = TextContent | ObjectContent | AiReplyContent
