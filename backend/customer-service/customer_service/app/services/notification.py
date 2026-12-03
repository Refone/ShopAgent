from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.common.utils import get_utcnow
from shopagent.schemas.domain.event import NewMessageEventData
from shopagent.schemas.enums import (
    RealtimeEventType,
)
from shopagent.schemas.orm.customer_service import Conversation, Message, RealtimeEvent


async def post_notification(
    db_session: AsyncSession,
    conversation: Conversation,
    message: Message,
    notification_type: RealtimeEventType,
    notify_user: bool = False,
    notify_staff: bool = False,
) -> None:
    now = get_utcnow()

    event_data = NewMessageEventData(
        conversation_mode=conversation.mode,  # 这个字段可以改变会话状态显示
        uuid=message.uuid,
        conversation_uuid=conversation.uuid,
        role=message.role,
        message_type=message.message_type,
        content=message.content,
        created_at=message.created_at.isoformat(),
    )

    if notify_user:
        event_to_user = RealtimeEvent(
            target=conversation.user_id,
            event_type=notification_type,
            created_at=now,
            published_at=None,
            data=event_data.model_dump(mode="json"),
        )
        db_session.add(event_to_user)
        await db_session.flush()

    if notify_staff:
        event_to_staff = RealtimeEvent(
            target="staff",  # 硬编码，前端约定的 staff 目标
            event_type=notification_type,
            created_at=now,
            published_at=None,
            data=event_data.model_dump(mode="json"),
        )
        db_session.add(event_to_staff)
        await db_session.flush()
