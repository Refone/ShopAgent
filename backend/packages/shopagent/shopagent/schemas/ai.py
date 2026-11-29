from typing import Any

from pydantic import BaseModel, Field

from shopagent.schemas.enums import ReplyType


class MessageContent(BaseModel):
    role: str
    type: str
    content: dict[str, Any]


class AgentRunRequest(BaseModel):
    conversation_id: int
    turn_id: int
    turn_revision: int
    history: list[MessageContent]
    messages: list[MessageContent] = Field(
        min_length=1, description="User messages to process in this turn."
    )


class AgentRunResponse(BaseModel):
    revision: int = Field(description="Turn revision, used to detect stale results.")
    reply_type: ReplyType = Field(description="Reply type, see the ReplyType enum.")
    reply_text: str = Field(description="Reply text that can be shown to the user.")

    handoff_summary: str | None = Field(
        default=None,
        description="Handoff summary, only set for REQUEST_HANDOFF replies.",
    )
    page_action: str | None = Field(
        default=None,
        description="Suggested page URL for a database write operation.",
    )
