"""Turn Worker 独立进程：认领 COLLECTING 轮次并派发给 AI Service。"""

# 必须在导入 shopagent.infra.logger 之前设置 APP_NAME，
# logger 在 import 时即按 app_name 初始化（见 common/settings.py）。

import asyncio
import os

from shopagent.schemas.domain.message import AiReplyContent, MessageData

os.environ.setdefault("APP_NAME", "turn-worker")

import httpx
from sqlalchemy import select

from customer_service.app.services.realtime import RealtimeService
from customer_service.workers.base import BaseWorker
from shopagent.common.settings import get_settings
from shopagent.common.utils import UUIDPrefix, get_uid, get_utcnow
from shopagent.infra.logger import LOG
from shopagent.infra.pgsql import AsyncSession, cs_db_session_factory
from shopagent.schemas.api.ai_service import (
    AgentRunRequest,
    AgentRunResponse,
)
from shopagent.schemas.enums import (
    MessageRole,
    MessageType,
    TurnStatus,
)
from shopagent.schemas.orm.customer_service import (
    Conversation,
    ConversationTurn,
    Message,
)


class TurnWorker(BaseWorker):
    """Claim conversation turns and dispatch them to the AI service."""

    HISTORY_TRACE_LIMIT: int = 20
    """Maximum number of historical messages to look back."""

    def __init__(self):
        super().__init__()
        self._settings = get_settings()
        self._session_factory = cs_db_session_factory
        self._interval_ms = self._settings.turn_worker_pull_interval_ms

    @property
    def interval_ms(self) -> int:
        """Poll interval between empty ticks."""
        return self._interval_ms

    async def tick(self) -> bool:
        """Claim and process one conversation turn.

        Returns:
            Whether a turn was claimed. The caller sleeps when no turn was claimed.
        """

        async with self._session_factory() as session:
            # Try to claim a pending conversation turn.
            turn = await self._claim_turn(session)

            if turn is None:
                return False

            LOG.info(f"Claimed turn: {turn}")

            # Build the payload required by the AI service.
            payload = await self._build_ai_request_payload(session, turn)

            # Mark the turn RUNNING to prevent duplicate claims by other workers.
            turn.status = TurnStatus.RUNNING

            # 释放 Turn 的行锁，在等待 AI Service 处理时不阻塞其他事务,
            # 如果出现插话等情况，由 _handle_ai_result 处理
            await session.commit()

            # Call the AI service and let it decide how to handle the user request.
            ai_result = await self._send_to_ai_service(payload)

            # Handle the AI response; the turn is passed in to detect interjections.
            await self._handle_ai_result(session, turn, ai_result)

            # Commit the turn status change.
            await session.commit()

            return True

    async def _claim_turn(self, session: AsyncSession) -> ConversationTurn | None:
        """Claim one turn in COLLECTING state.

        This avoids processing a turn that is already running.
        """

        # Select pending COLLECTING turns in creation order, oldest first.
        db_result = await session.execute(
            select(ConversationTurn)
            .where(ConversationTurn.status.in_([TurnStatus.COLLECTING]))
            .order_by(ConversationTurn.id)  # Process oldest first.
            .limit(1)
            .with_for_update(of=ConversationTurn, skip_locked=True)
        )

        return db_result.scalar_one_or_none()

    async def _build_ai_request_payload(
        self, session: AsyncSession, turn: ConversationTurn
    ) -> AgentRunRequest:
        """Build the AI service request payload from a turn."""

        conversation_id = turn.conversation_id

        result = await session.execute(
            select(Message)
            .where(
                Message.turn_id == turn.id,
            )
            .order_by(Message.id)
        )
        current_turn_messages = result.scalars().all()

        # 理论不该有这种情况，轮次创建流程中，Message.turn_id 被正确设置后才会入库
        if not current_turn_messages or len(current_turn_messages) == 0:
            raise ValueError(f"Turn {turn.id} has no messages")

        first_message_id = current_turn_messages[0].id

        # Fetch the latest N messages in reverse order, then restore chronological
        # order so the AI can understand the conversation context.
        result = await session.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.id < first_message_id,
            )
            .order_by(Message.id.desc())
            .limit(self.HISTORY_TRACE_LIMIT)
        )
        history_messages = list(reversed(result.scalars().all()))

        return AgentRunRequest(
            conversation_id=conversation_id,
            turn_id=turn.id,
            turn_revision=turn.revision,
            messages=[
                MessageData(
                    role=message.role,
                    type=message.message_type,
                    content=message.content,
                )
                for message in current_turn_messages
            ],
            history=[
                MessageData(
                    role=history.role,
                    type=history.message_type,
                    content=history.content,
                )
                for history in history_messages
            ],
        )

    async def _send_to_ai_service(
        self, payload: AgentRunRequest
    ) -> AgentRunResponse | None:
        """Send a claimed turn to the AI service and return its response.

        Returns:
            Parsed AgentRunResponse on success, or None when the call itself
            failed (network error, non-2xx status, or unparseable body).
        """
        LOG.info(f"Send AI Service request with payload: {payload}")

        try:
            timeout = httpx.Timeout(self._settings.ai_timeout_seconds, connect=5)
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                response = await client.post(
                    f"{self._settings.ai_service_url}/internal/v1/agent/runs",
                    # headers=headers,
                    json=payload.model_dump(mode="json"),
                )

                response.raise_for_status()

                # 成功: 把 AI Service 返回的 JSON 解析为强类型对象,
                # 与 _handle_ai_result 方法的参数类型保持一致
                return AgentRunResponse.model_validate(response.json())

        except (httpx.HTTPError, TypeError, ValueError) as exc:
            LOG.exception(
                f"Conversation {payload.conversation_id} "
                f"failed to call AI service: {exc}"
            )
            # AI Service 调用失败, 返回 None 表示没有有效结果
            return None

    async def _handle_ai_result(
        self,
        session: AsyncSession,
        turn: ConversationTurn,
        ai_result: AgentRunResponse,
    ) -> None:
        """Handle the AI service response.

        Relock the turn to check whether the result is still valid. A user
        interjection increments the revision, in which case the turn is moved
        back to COLLECTING and processed again with the new messages.

        AI Message reply persistence and Event notification happen concurrently.

        db commit not in this method, it should be handled by the caller.
        """
        LOG.info(f"AI service returned result: {ai_result}")

        # 锁定轮次行，避免处理结果期间用户继续追加消息
        result = await session.execute(
            select(Conversation, ConversationTurn)
            .where(
                ConversationTurn.id == turn.id,
                Conversation.id == turn.conversation_id,
            )
            .with_for_update(of=[ConversationTurn, Conversation])
        )
        row = result.one_or_none()

        if row is None:
            LOG.warning(
                f"Conversation {turn.conversation_id} Turn {turn.id} no longer exists, discard AI result"
            )
            await session.rollback()
            return

        now_conv, now_turn = row

        if ai_result is None:
            # [转人工] AI Service 调用失败时标记 FAILED，并转人工
            now_turn.status = TurnStatus.FAILED
            LOG.warning(f"Turn {turn.id} AI service failed")
            # FIXME: 人工客服兜底
            return

        # [丢弃] 用户插话，revision 发生变化，当前结果已过期，退回 COLLECTING 重新处理
        if ai_result.revision != now_turn.revision:
            LOG.info(
                f"Turn {turn.id} revision changed "
                f"{ai_result.revision} -> {now_turn.revision}, requeue"
            )
            now_turn.status = TurnStatus.COLLECTING
            return

        # [写入 AI 回复] AI Service 调用成功
        now_turn.status = TurnStatus.COMPLETED

        await self._save_and_notify(session, now_conv, now_turn, ai_result)

    async def _save_and_notify(
        self,
        session: AsyncSession,
        conversation: Conversation,
        turn: ConversationTurn,
        ai_result: AgentRunResponse,
    ) -> None:
        """Save the AI message to the database."""

        now = get_utcnow()

        message_content = AiReplyContent(
            reply_type=ai_result.reply_type,
            text=ai_result.reply_text,
            summary=ai_result.handoff_summary,
            page_action=ai_result.page_action,
        )

        ai_message = Message(
            uuid=get_uid(UUIDPrefix.MESSAGE),
            conversation_id=conversation.id,
            turn_id=turn.id,
            role=MessageRole.AI,
            message_type=MessageType.TEXT,
            content=message_content.model_dump(),
            created_at=now,
        )

        session.add(ai_message)
        await session.flush()  # 有 id 生成，提前 flush 一遍

        conversation.update_last_active(now)

        realtime_service = RealtimeService(session)
        await realtime_service.notify_save_ai_reply(conversation, ai_message)


def main() -> None:
    """Worker process entry point."""
    worker = TurnWorker()
    asyncio.run(worker.run(worker.interval_ms))


if __name__ == "__main__":
    main()
