from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from customer_service.app.services.chat import ChatService
from shopagent.common.utils import get_utcnow
from shopagent.schemas.enums import (
    ConversationMode,
    HandoffStatus,
    RealtimeEventType,
)
from shopagent.schemas.orm.customer_service import (
    Conversation,
    Handoff,
    Message,
    RealtimeEvent,
)
from shopagent.template.chat_template import HANDOFF_CONNECTED


async def _acquire_handoff_and_conversation(
    db_session: AsyncSession,
    handoff_id: str,
) -> tuple[Handoff, Conversation]:

    # 先查询 handoff，获取 conversation_id（暂不加锁, 避免 ABBA）
    conversation_id = await db_session.scalar(
        select(Handoff.conversation_id).where(Handoff.id == handoff_id)
    )

    # 先锁定 Conversation
    conversation = await db_session.scalar(
        select(Conversation)
        .where(Conversation.id == conversation_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    # 再锁定 Handoff
    handoff = await db_session.scalar(
        select(Handoff)
        .where(
            Handoff.id == handoff_id,
            Handoff.conversation_id == conversation.id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return handoff, conversation


class HandoffService:
    def __init__(self, db_session: AsyncSession):
        self._db = db_session
        self._chat_service = ChatService(db_session)

    async def acquire_conversation(self, handoff_id: str) -> Conversation:
        conversation = await self._db.scalar(
            select(Conversation)
            .join(Handoff, Handoff.conversation_id == Conversation.id)
            .where(Handoff.id == handoff_id)
            .with_for_update(of=Conversation)
            .execution_options(populate_existing=True)
        )
        return conversation

    async def get_handoffs(self) -> list[Handoff]:
        db_result = await self._db.execute(
            select(Handoff)
            .where(Handoff.status.in_([HandoffStatus.WAITING, HandoffStatus.ACTIVE]))
            .order_by(Handoff.created_at)
        )

        return db_result.scalars().all()

    async def get_handoff_messages(self, handoff_id: str) -> dict[str, Any]:

        db_result = await self._db.execute(
            select(Message)
            .join(Handoff, Handoff.conversation_id == Message.conversation_id)
            .where(Handoff.id == handoff_id)
            .order_by(Message.created_at)
        )

        messages = db_result.scalars().all()

        return {"messages": messages}

    async def accept_handoff(self, handoff_id: str, staff_id: str) -> None:

        handoff, conversation = await _acquire_handoff_and_conversation(
            self._db, handoff_id
        )

        # 防止并发抢单
        if handoff.status == HandoffStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="该工单已经被接入，请勿重试抢单",
            )

        handoff.status = HandoffStatus.ACTIVE
        handoff.staff_id = staff_id
        conversation.mode = ConversationMode.HUMAN

        await self._chat_service.insert_system_message(
            conversation=conversation,
            message_text=HANDOFF_CONNECTED(staff_id),
            notify_user=True,
            notify_staff=True,
        )

    async def resolve_handoff(self, handoff_id: str) -> Conversation:
        handoff, conversation = await _acquire_handoff_and_conversation(
            self._db, handoff_id
        )

        handoff.status = HandoffStatus.RESOLVED
        conversation.mode = ConversationMode.AI

        return conversation

    async def request_handoff(
        self,
        conversation: Conversation,
        summary: str,
    ) -> None:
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
            .execution_options(populate_existing=True)
        )
        if db_result.scalar_one_or_none():
            return

        # 创建工单记录
        handoff = Handoff(
            conversation_id=conversation.id,
            user_id=conversation.user_id,
            summary=summary,
            status=HandoffStatus.WAITING,
            staff_id=None,
            created_at=now,
        )
        self._db.add(handoff)
        await self._db.flush()

        # 创建新工单客服端通知事件
        handoff_event = RealtimeEvent(
            target="staff",  # 硬编码, 与 UserRole 同值不同概念
            data=None,  # 发送给客服端的只是一个信号
            event_type=RealtimeEventType.HANDOFF_REQUEST,
            created_at=now,
            published_at=None,
        )
        self._db.add(handoff_event)
        await self._db.flush()
