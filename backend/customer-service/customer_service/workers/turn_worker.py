"""Turn Worker：认领 COLLECTING 轮次并派发给 AI Service，随 web 进程运行。"""

import asyncio

import httpx
from sqlalchemy import select
from tenacity import (
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

from customer_service.app.services.chat import ChatService
from customer_service.app.services.handoff import HandoffService
from customer_service.app.services.notification import post_notification
from customer_service.workers.base import BaseWorker
from shopagent.common.settings import get_settings
from shopagent.common.utils import UUIDPrefix, get_uid, get_utcnow
from shopagent.infra.logger import LOG
from shopagent.infra.pgsql import AsyncSession, cs_db_session_factory
from shopagent.schemas.api.ai_service import (
    AgentRunRequest,
    AgentRunResponse,
)
from shopagent.schemas.domain.message import AiReplyContent, MessageData
from shopagent.schemas.enums import (
    MessageRole,
    MessageType,
    RealtimeEventType,
    ReplyType,
    TurnStatus,
)
from shopagent.schemas.orm.customer_service import (
    Conversation,
    ConversationTurn,
    Message,
)
from shopagent.template.chat_template import TURN_WORKER_FALLBACK


class NoTurnAvailable(Exception):
    """暂时没有需要处理的轮次"""


class OutOfDateError(Exception):
    """AI 结果已过时(用户插话), 轮次需放回候选池重新处理"""


HISTORY_TRACE_LIMIT: int = 20
"""Maximum number of historical messages to look back."""


def _is_retryable(exc: BaseException) -> bool:
    """连接/读写/超时/5xx/429 可重试, 其余统一交给兜底转人工。"""
    if isinstance(
        exc,
        (
            httpx.ConnectError,
            httpx.ReadError,
            httpx.WriteError,
            httpx.RemoteProtocolError,
        ),
    ):
        return True
    if isinstance(exc, httpx.TimeoutException):
        return True
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code >= 500 or exc.response.status_code == 429
    return False


class TurnWorker(BaseWorker):
    """从数据库认领 COLLECTING 状态的轮次并派发给 AI Service。"""

    def __init__(self):
        self._settings = get_settings()
        self._session_factory = cs_db_session_factory

    async def tick(self) -> bool:
        """
        轮询主函数
        1. 认领 COLLECTING 状态的轮次
        2. 构建 AI 请求负载
        3. 调用 AI Service
        4. 处理 AI 返回结果

        所有异常在私有函数（以 _ 开头的方法）中抛出，在 tick 大函数中统一处理。
        所有数据库事务也在 tick 大函数中统一提交。

        以发送 AI 请求为界, 前后有两次数据库行锁行为，
        发送之前，构建请求数据，锁住会话和轮次。
        请求阶段释放行锁, 不阻塞其他事务。
        发送之后为了校验最新数据，再次获取最新数据。

        处理原则:
        - AI 结果过期 -> 轮次放回 COLLECTING, 重新处理
        - 其余任何失败 -> 兜底转人工; 转人工失败只记日志, 绝不破坏数据库
        - 进程退出 -> RUNNING 轮次放回候选池, 避免重启后会话卡死
        """

        async with self._session_factory() as session:
            turn_id: int | None = None
            conversation_id: int | None = None
            try:
                # 领取一个处于 COLLECTING 状态的轮次
                turn, conversation = await self._claim_turn_and_conv(session)

                turn.status = TurnStatus.RUNNING
                turn_id = turn.id
                conversation_id = turn.conversation_id

                # 构建 AI 请求负载
                # revision 会放进请求体, AI 服务会原样返回该值, 用于后续校验。
                payload = await self._build_ai_request_payload(
                    session,
                    turn,
                    conversation,
                )

                # 释放 Turn 的行锁, RUNNING 状态随之落库
                # 在等待 AI Service 处理时不阻塞其他事务。
                await session.commit()

                # 请求 AI Service 获取答案, AI Service 内部已完成护栏校验。
                ai_result: AgentRunResponse = await self._send_to_ai_service(payload)

                # 获取最新的轮次和会话数据。
                turn, conversation = await self._get_latest_turn_and_conv(
                    session,
                    turn_id,
                    conversation_id,
                )

                # AI 返回结果的 revision 与最新轮次不一致 -> 用户插话, 结果作废
                if ai_result.revision != turn.revision:
                    raise OutOfDateError()

                # 构建 AI 回复消息，并保存到数据库。
                new_message = await self._save_ai_message(
                    session,
                    conversation,
                    turn,
                    ai_result,
                )

                # AI 结果指示需要人工接手
                if ai_result.reply_type == ReplyType.REQUEST_HANDOFF:
                    await HandoffService(session).request_handoff(
                        conversation, summary=ai_result.handoff_summary
                    )

                # 发送实时通知给用户，前端能实时显示 AI 回复。
                await post_notification(
                    db_session=session,
                    conversation=conversation,
                    message=new_message,
                    notification_type=RealtimeEventType.NEW_MESSAGE,
                    notify_user=True,
                    notify_staff=False,
                )

                # 一切尘埃落定，提交事务。
                turn.status = TurnStatus.COMPLETED
                await session.commit()

                return True

            except NoTurnAvailable:
                # 正常无可处理的轮次, 不算错误, 直接返回 False
                return False

            except OutOfDateError:
                # 轮次已过期: 放回候选池重新处理
                LOG.warning(f"Turn {turn_id} AI result out of date, back to COLLECTING")
                turn.status = TurnStatus.COLLECTING
                await session.commit()
                return False

            except asyncio.CancelledError:
                # 进程退出/热重载: 先释放行锁, 再把 RUNNING 轮次放回候选池
                try:
                    await session.rollback()
                except BaseException:  # noqa
                    pass
                await self._release_turn(session, turn_id)
                raise

            except Exception as e:  # noqa: BLE001
                # 其余任何失败(AI 调用失败、数据异常、未知错误): 统一兜底转人工
                LOG.warning(f"Turn {turn_id} failed: {e}")
                try:
                    await session.rollback()
                except BaseException:  # noqa
                    pass
                await self._fallback_to_human(session, turn_id, conversation_id)
                return False

    async def _claim_turn_and_conv(
        self, session: AsyncSession
    ) -> tuple[ConversationTurn, Conversation]:
        """
        领取一个处于 COLLECTING 状态的轮次, 以及对应的 conversation。
        """

        db_result = await session.execute(
            select(ConversationTurn)
            .where(ConversationTurn.status.in_([TurnStatus.COLLECTING]))
            .order_by(ConversationTurn.id)  # Process oldest first.
            .limit(1)
            .with_for_update(of=ConversationTurn, skip_locked=True)
        )
        turn = db_result.scalar_one_or_none()
        if turn is None:
            await session.rollback()
            raise NoTurnAvailable()

        conversation = await session.get(
            Conversation,
            turn.conversation_id,
        )
        if conversation is None:
            raise RuntimeError(f"Conversation {turn.conversation_id} not found")

        return turn, conversation

    async def _build_ai_request_payload(
        self,
        session: AsyncSession,
        turn: ConversationTurn,
        conversation: Conversation,
    ) -> AgentRunRequest:
        """Build the AI service request payload from a turn."""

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
            raise RuntimeError(f"Turn {turn.id} has no messages")

        first_message_id = current_turn_messages[0].id

        # Fetch the latest N messages in reverse order, then restore chronological
        # order so the AI can understand the conversation context.
        result = await session.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation.id,
                Message.id < first_message_id,
            )
            .order_by(Message.id.desc())
            .limit(HISTORY_TRACE_LIMIT)
        )
        history_messages = list(reversed(result.scalars().all()))

        return AgentRunRequest(
            user_id=conversation.user_id,
            conversation_id=conversation.id,
            turn_id=turn.id,
            turn_revision=turn.revision,  # AI 服务处理完会原样返回该值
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

    @retry(
        retry=retry_if_exception(_is_retryable),
        stop=stop_after_attempt(3),
        wait=wait_exponential_jitter(initial=0.5, max=5),
    )
    async def _send_to_ai_service(self, payload: AgentRunRequest) -> AgentRunResponse:
        """将打包好的会话信息(payload)发送给 AI 服务，并返回其响应。"""
        timeout = httpx.Timeout(self._settings.ai_timeout_seconds, connect=5)
        async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
            response = await client.post(
                f"{self._settings.ai_service_url}/internal/v1/agent/runs",
                json=payload.model_dump(mode="json"),
            )
            response.raise_for_status()
            return AgentRunResponse.model_validate(response.json())

    async def _get_latest_turn_and_conv(
        self,
        session: AsyncSession,
        turn_id: int,
        conversation_id: int,
    ) -> tuple[ConversationTurn, Conversation]:
        """
        获取最新的轮次和会话信息，并加锁。
        """
        now_conv = await session.get(
            Conversation,
            conversation_id,
            with_for_update=True,
            populate_existing=True,
        )

        now_turn = await session.get(
            ConversationTurn,
            turn_id,
            with_for_update=True,
            populate_existing=True,
        )

        if not now_conv:
            raise RuntimeError(f"Conversation {conversation_id} not found")

        if not now_turn:
            raise RuntimeError(f"Turn {turn_id} not found")

        return now_turn, now_conv

    async def _save_ai_message(
        self,
        session: AsyncSession,
        conversation: Conversation,
        turn: ConversationTurn,
        ai_result: AgentRunResponse,
    ) -> Message:
        """
        保存 AI 回复消息到数据库，并更新会话和轮次状态。
        """

        now = get_utcnow()

        message_content = AiReplyContent(
            reply_type=ai_result.reply_type,
            text=ai_result.reply_text,
            summary=ai_result.handoff_summary,
            page_action=ai_result.page_action,
            choices=ai_result.choices,
        )

        new_message = Message(
            uuid=get_uid(UUIDPrefix.MESSAGE),
            conversation_id=conversation.id,
            turn_id=turn.id,
            role=MessageRole.AI,
            message_type=MessageType.TEXT,
            content=message_content.model_dump(),
            created_at=now,
        )

        session.add(new_message)
        await session.flush()  # 有 id 生成，提前 flush 一遍

        turn.status = TurnStatus.COMPLETED
        conversation.update_last_active(now)

        return new_message

    async def _fallback_to_human(
        self,
        session: AsyncSession,
        turn_id: int | None,
        conversation_id: int | None,
    ) -> None:
        """
        兜底转人工: 标记轮次 FAILED + 转人工 + 兜底消息, 一个事务提交。

        失败只记日志, 绝不再向上抛; 转人工失败就失败, 保证不破坏数据库即可。
        """
        if turn_id is None or conversation_id is None:
            return
        try:
            turn = await session.get(
                ConversationTurn,
                turn_id,
                populate_existing=True,
            )
            if turn is None:
                return
            turn.status = TurnStatus.FAILED

            conversation = await session.get(
                Conversation,
                conversation_id,
                populate_existing=True,
            )
            if conversation is None:
                # 会话都没了, 只把轮次标记失败即可
                await session.commit()
                return

            await HandoffService(session).request_handoff(
                conversation, summary="AI 出现异常，降级为人工服务"
            )
            await ChatService(session).insert_system_message(
                conversation,
                TURN_WORKER_FALLBACK,
                notify_user=True,
            )
            await session.commit()
        except Exception:  # noqa: BLE001
            LOG.exception(f"Fallback to human failed for turn {turn_id}")

    async def _release_turn(self, session: AsyncSession, turn_id: int | None) -> None:
        """进程退出时, 把 RUNNING 轮次放回候选池, 避免重启后会话卡死。"""
        if turn_id is None:
            return
        try:
            turn = await session.get(
                ConversationTurn,
                turn_id,
                with_for_update=True,
                populate_existing=True,
            )
            if turn is not None and turn.status == TurnStatus.RUNNING:
                turn.status = TurnStatus.COLLECTING
                await session.commit()
        except Exception:  # noqa: BLE001
            LOG.exception(f"Failed to release turn {turn_id} from RUNNING")
