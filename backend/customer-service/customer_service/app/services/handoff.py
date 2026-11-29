from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.common.utils import get_utcnow
from shopagent.schemas.entities import Conversation, Handoff, RealtimeEvent
from shopagent.schemas.enums import (
    ConversationMode,
    HandoffStatus,
    RealtimeEventType,
    UserRole,
)


class HandoffService:
    def __init__(self, db_session: AsyncSession):
        self._db = db_session

    async def request_handoff(self, conversation: Conversation) -> None:
        now = get_utcnow()

        conversation.mode = ConversationMode.QUEUED

        # 同一会话已有未完成工单时直接复用，避免重复创建触发唯一索引冲突。
        db_result = await self._db.execute(
            select(Handoff)
            .where(
                Handoff.conversation_id == conversation.id,
                Handoff.status.in_([HandoffStatus.WAITING, HandoffStatus.ACTIVE]),
            )
            .with_for_update()
        )
        if db_result.scalar_one_or_none():
            return

        # 创建工单记录
        handoff = Handoff(
            conversation_id=conversation.id,
            user_id=conversation.user_id,
            status=HandoffStatus.WAITING,
            staff_id=None,
            created_at=now,
        )
        self._db.add(handoff)

        # 创建新工单客服端通知事件
        handoff_event = RealtimeEvent(
            target=UserRole.STAFF,
            data=None,  # 发送给客服端的只是一个信号
            event_type=RealtimeEventType.HANDOFF_REQUEST,
            created_at=now,
            published_at=None,
        )
        self._db.add(handoff_event)
        await self._db.flush()
