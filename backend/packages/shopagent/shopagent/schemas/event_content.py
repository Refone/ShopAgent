from datetime import datetime

from pydantic import BaseModel


class NewMessageEventContent(BaseModel):
    conversation_uuid: str
    message_id: str
    sender_id: str
    content: str
    created_at: datetime
