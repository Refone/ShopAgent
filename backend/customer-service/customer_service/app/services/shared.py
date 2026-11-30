"""
架构不良引入的公共模块
TODO: 引入 repo 层，让 service 互不依赖，而非引入 shared 模块
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.common.utils import UUIDPrefix, get_uid, get_utcnow
from shopagent.schemas.domain.message import TextContent
from shopagent.schemas.enums import (
    MessageRole,
    MessageType,
    RealtimeEventType,
)
from shopagent.schemas.orm.customer_service import Conversation, Message, RealtimeEvent


async def insert_system_message(
    db_session: AsyncSession,
    conversation: Conversation,
    message_text: str,
    notify_user: bool = False,
    notify_staff: bool = False,
) -> None:
    now = get_utcnow()

    system_message = Message(
        uuid=get_uid(UUIDPrefix.MESSAGE),
        conversation_id=conversation.id,
        role=MessageRole.SYSTEM,
        message_type=MessageType.TEXT,
        content=TextContent(text=message_text).model_dump(),
        created_at=now,
    )

    db_session.add(system_message)
    await db_session.flush()

    await post_notification(
        db_session=db_session,
        conversation=conversation,
        message=system_message,
        notification_type=RealtimeEventType.NEW_MESSAGE,
        notify_user=notify_user,
        notify_staff=notify_staff,
    )


async def post_notification(
    db_session: AsyncSession,
    conversation: Conversation,
    message: Message,
    notification_type: RealtimeEventType,
    notify_user: bool = False,
    notify_staff: bool = False,
) -> None:
    now = get_utcnow()

    # Message -> Event 的映射
    # 不要乱动这些 key，key 名称和前端约定好了 (前端不知道是谁写的 shit)
    # FIXME: 解决前端对 Message 和 Event 的耦合，还耦合的不一样，所以存在这个映射
    event_data = {
        "conversation_mode": conversation.mode,  # 这个字段可以改变会话状态显示
        "uuid": message.uuid,
        "conversation_uuid": conversation.uuid,
        "role": message.role,
        "message_type": message.message_type,
        "content": message.content,
        "created_at": message.created_at.isoformat(),
    }

    if notify_user:
        event_to_user = RealtimeEvent(
            target=conversation.user_id,
            event_type=notification_type,
            created_at=now,
            published_at=None,
            data=event_data,
        )
        db_session.add(event_to_user)
        await db_session.flush()

    if notify_staff:
        event_to_staff = RealtimeEvent(
            target="staff",  # 硬编码，前端约定的 staff 目标
            event_type=notification_type,
            created_at=now,
            published_at=None,
            data=event_data,
        )
        db_session.add(event_to_staff)
        await db_session.flush()
