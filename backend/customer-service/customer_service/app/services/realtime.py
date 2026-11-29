"""Realtime 事件服务：向会话写入实时通知事件。"""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.schemas.entities import Conversation, Message, RealtimeEvent
from shopagent.schemas.enums import RealtimeEventType


class RealtimeService:
    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def _add_event(
        self,
        notify_staff: bool,
        notify_user: str | None,
        event_type: RealtimeEventType,
        data: dict[str, Any],
    ):
        """
        Add a RealtimeEvent to the database for staff and/or user notifications.

        NOTE: no commit is performed within this method; it only adds events to the session.

        Args:
            notify_staff (bool): Whether to notify staff.
            notify_user (str | None): User ID to notify, if any.
            event_type (RealtimeEventType): Type of the event.
            data (dict[str, Any]): Event payload data.
        """

        if notify_staff:
            event = RealtimeEvent(
                event_type=event_type,
                target="staff",
                data=data,
            )
            self.db_session.add(event)

        if notify_user:
            event = RealtimeEvent(
                event_type=event_type,
                target=f"{notify_user}",
                data=data,
            )
            self.db_session.add(event)

    async def notify_save_ai_reply(
        self,
        conversation: Conversation,
        message: Message,
    ) -> None:
        """
        Handle an AI reply event for a conversation.

        Args:
            conversation (Conversation): The conversation object.
            message (Message): The AI-generated message.
        """
        await self._add_event(
            notify_staff=True,
            notify_user=conversation.user_id,
            event_type=RealtimeEventType.NEW_MESSAGE,
            data={
                "uuid": message.uuid,
                "conversation_id": conversation.uuid,
                "role": message.role,
                "message_type": message.message_type,
                "content": message.content,
                "created_at": message.created_at.isoformat(),
            },
        )
