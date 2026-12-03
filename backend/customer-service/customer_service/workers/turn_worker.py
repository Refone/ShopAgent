"""Turn Worker：认领 COLLECTING 轮次并派发给 AI Service，随 web 进程运行。"""

from json import JSONDecodeError

import httpx
from pydantic import ValidationError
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


class TurnDataCorrupted(Exception):
    """数据异常, 如本该靠 id 能查到东西的, 没查到"""

    def __init__(self, turn: ConversationTurn):
        self.turn = turn


class AIServiceCallError(Exception):
    """AI Service 调用失败, 包括网络不通以及返回结果异常"""

    def __init__(self, conversation_id: str, turn_id: str, msg: str):
        self.conversation_id = conversation_id
        self.turn_id = turn_id
        self.msg = msg


class OutOfDateError(Exception):
    """数据过期
    1. 基于领取的会话轮次，用户进行了补充插话，则此次 AI 处理结果已过时无效。
    """

    def __init__(self, turn: ConversationTurn):
        self.turn = turn


HISTORY_TRACE_LIMIT: int = 20
"""Maximum number of historical messages to look back."""


def _is_retryable(exc: BaseException) -> bool:
    """为保证 AI 服务内部健康，只有连接类错误值得重试。"""
    return isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout))


def _on_retry_exhausted(retry_state) -> None:
    """重试耗尽后，把最后的底层异常翻译成业务异常。"""
    payload: AgentRunRequest = retry_state.kwargs.get("payload") or retry_state.args[-1]
    exc = retry_state.outcome.exception()
    raise AIServiceCallError(
        payload.conversation_id,
        payload.turn_id,
        f"AI 服务请求失败(已重试): {exc}",
    ) from exc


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
        """

        async with self._session_factory() as session:
            turn = None
            conversation = None
            try:
                # 领取一个处于 COLLECTING 状态的轮次
                turn, conversation = await self._claim_turn_and_conv(session)

                turn.status = TurnStatus.RUNNING

                # 构建 AI 请求负载
                # revision 会放进请求体, AI 服务会原样返回该值, 用于后续校验。
                payload = await self._build_ai_request_payload(
                    session,
                    turn,
                    conversation,
                )

                # 释放 Turn 的行锁，在等待 AI Service 处理时不阻塞其他事务。
                # 如果出现插话等情况，由 _handle_ai_result 处理
                await session.commit()

                # 请求 AI Service 获取答案, AI Service 内部已完成护栏校验。
                ai_result: AgentRunResponse = await self._send_to_ai_service(payload)

                # 获取最新的轮次和会话数据。
                turn, conversation = await self._get_latest_turn_and_conv(
                    session,
                    turn.id,
                    conversation.id,
                )

                # 校验 AI 返回结果的 revision 是否与最新轮次一致。
                # 如果不一致，改 Turn 状态 + 抛出 OutOfDateError。
                await self._check_revision(ai_result, turn)

                # 构建 AI 回复消息，并保存到数据库。
                new_message = await self._save_ai_message(
                    session,
                    conversation,
                    turn,
                    ai_result,
                )

                # AI 结果指示需要人工接手
                if ai_result.reply_type == ReplyType.REQUEST_HANDOFF:
                    await HandoffService(session).request_handoff(conversation)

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

            except OutOfDateError as e:
                # 轮次已过期，AI 返回结果的 revision 与最新轮次不一致
                # 这种重试不消耗重试次数
                LOG.warning("Turn revision updated, AI result Out of Date: %s", e)
                e.turn.status = TurnStatus.COLLECTING
                await session.commit()
                return False

            except AIServiceCallError as e:
                LOG.exception(f"Failed to process turn {e.turn_id}: {e.msg}")
                # 先回退, 然后重试或转人工处理
                await session.rollback()
                await self._retry_or_fallback(session, e.conversation_id, e.turn_id)
                await session.commit()
                return False

            except TurnDataCorrupted as e:
                LOG.exception(f"Turn data corrupted for turn {e.turn.id}")
                # Turn 的数据库数据可能已损坏，标记为 FAILED
                await session.rollback()
                if e.turn:
                    e.turn.status = TurnStatus.FAILED
                    await session.commit()
                return False

            except Exception:
                await session.rollback()
                raise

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

        # 不需要锁 Conversation,
        # request AI 前无写操作
        conversation = await session.get(
            Conversation,
            turn.conversation_id,
        )
        if conversation is None:
            raise TurnDataCorrupted(turn)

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
            raise TurnDataCorrupted(turn)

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
        retry_error_callback=_on_retry_exhausted,
    )
    async def _send_to_ai_service(self, payload: AgentRunRequest) -> AgentRunResponse:
        """将打包好的会话信息(payload)发送给 AI 服务，并返回其响应。"""
        try:
            timeout = httpx.Timeout(self._settings.ai_timeout_seconds, connect=5)
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                response = await client.post(
                    f"{self._settings.ai_service_url}/internal/v1/agent/runs",
                    json=payload.model_dump(mode="json"),
                )
                response.raise_for_status()
                return AgentRunResponse.model_validate(response.json())

        except httpx.TimeoutException:
            raise AIServiceCallError(
                payload.conversation_id, payload.turn_id, "AI 服务请求超时"
            )

        except httpx.HTTPError as e:
            raise AIServiceCallError(
                payload.conversation_id, payload.turn_id, "AI 服务请求失败: " + str(e)
            ) from e

        except httpx.InvalidURL as e:
            raise AIServiceCallError(
                payload.conversation_id, payload.turn_id, f"ai_service_url 非法: {e}"
            ) from e

        except (ValidationError, JSONDecodeError, ValueError) as e:
            raise AIServiceCallError(
                payload.conversation_id,
                payload.turn_id,
                "AI 返回结果不能通过结构化校验: " + str(e),
            ) from e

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
            raise ValueError(f"Conversation {conversation_id} not found")

        if not now_turn:
            raise ValueError(f"Turn {turn_id} not found")

        return now_turn, now_conv

    async def _check_revision(
        self,
        ai_result: AgentRunResponse,
        now_turn: ConversationTurn,
    ) -> None:
        """
        检查 AI 返回结果的修订版本是否与当前轮次一致。
        如果不一致, 标记轮次回到 COLLECTING, 放回候选池, 并抛出 OutOfDateError。
        """

        if ai_result.revision != now_turn.revision:
            raise OutOfDateError(now_turn)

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
            content=message_content.model_dump(mode="json"),
            created_at=now,
        )

        session.add(new_message)
        await session.flush()  # 有 id 生成，提前 flush 一遍

        turn.status = TurnStatus.COMPLETED
        conversation.update_last_active(now)

        return new_message

    async def _retry_or_fallback(
        self,
        session: AsyncSession,
        conversation_id: str,
        turn_id: str,
    ) -> None:
        """
        回退轮次或触发人工干预。
        """
        conversation = await session.get(
            Conversation,
            conversation_id,
            with_for_update=True,
            populate_existing=True,
        )
        turn = await session.get(
            ConversationTurn,
            turn_id,
            with_for_update=True,
            populate_existing=True,
        )

        if turn.retry < self._settings.max_retry_for_one_turn:
            # 把轮次重置为 COLLECTING 状态，准备重试。
            turn.retry += 1
            turn.status = TurnStatus.COLLECTING
        else:
            turn.status = TurnStatus.FAILED
            await HandoffService(session).request_handoff(conversation)
            await ChatService(session).insert_system_message(
                conversation,
                TURN_WORKER_FALLBACK,
                notify_user=True,
            )
