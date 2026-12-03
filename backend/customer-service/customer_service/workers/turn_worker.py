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
    TurnStatus,
)
from shopagent.schemas.orm.customer_service import (
    Conversation,
    ConversationTurn,
    Message,
)


class NoTurnAvailable(Exception):
    """暂时没有需要处理的轮次"""


class CorruptDataError(Exception):
    """数据异常, 如本该靠 id 能查到东西的, 没查到"""


class AIServiceCallException(Exception):
    """AI Service 调用失败, 包括网络不通以及返回结果异常"""


class OutOfDateError(Exception):
    """数据过期
    1. 基于领取的会话轮次，用户进行了补充插话，则此次 AI 处理结果已过时无效。
    """


HISTORY_TRACE_LIMIT: int = 20
"""Maximum number of historical messages to look back."""


def _is_retryable(exc: BaseException) -> bool:
    """为保证 AI 服务内部健康，只有连接类错误值得重试。"""
    return isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout))


def _on_retry_exhausted(retry_state) -> None:
    """重试耗尽后，把最后的底层异常翻译成业务异常。"""
    exc = retry_state.outcome.exception()
    raise AIServiceCallException(f"AI 服务请求失败(已重试): {exc}") from exc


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
                self._check_revision(ai_result, turn)

                # 构建 AI 回复消息，并保存到数据库。
                new_message = await self._save_ai_message(
                    session,
                    conversation,
                    turn,
                    ai_result,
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

                # Commit the turn status change.
                turn.status = TurnStatus.COMPLETED
                await session.commit()

                return True

            except NoTurnAvailable:
                # 正常无可处理的轮次, 不算错误, 直接返回 False
                await session.rollback()
                return False

            except (CorruptDataError, AIServiceCallException) as e:
                # 数据库数据损坏，无法继续处理
                LOG.exception(f"Failed to process turn {turn.id}: {e}")
                turn.status = TurnStatus.FAILED
                await session.commit()
                return False

            except OutOfDateError:
                # 轮次已过期，AI 返回结果的 revision 与最新轮次不一致
                LOG.warning("Turn revision updated, AI result Out of Date")
                turn.status = TurnStatus.COLLECTING
                await session.commit()
                return False

            except Exception as e:  # noqa
                # 其他未预料的异常
                LOG.exception(f"Unknown error: {e}")
                turn.status = TurnStatus.FAILED
                await session.commit()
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
            raise NoTurnAvailable()

        # 不需要锁 Conversation,
        # request AI 前无写操作
        conversation = await session.get(
            Conversation,
            turn.conversation_id,
        )
        if conversation is None:
            raise CorruptDataError(f"Conversation not found for turn: {turn.id}")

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
            raise CorruptDataError(f"Turn {turn.id} has no messages")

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

        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise  # 原样抛给 tenacity 判断是否重试

        except httpx.HTTPStatusError as e:
            if _is_retryable(e):
                raise  # 5xx / 429 原样抛，交给 tenacity
            raise AIServiceCallException("AI 服务请求失败: " + str(e)) from e

        except httpx.TimeoutException:
            raise AIServiceCallException("AI 服务请求超时")

        except httpx.HTTPError as e:
            raise AIServiceCallException("AI 服务请求失败: " + str(e)) from e

        except httpx.InvalidURL as e:
            raise AIServiceCallException(f"ai_service_url 非法: {e}") from e

        except (ValidationError, JSONDecodeError, ValueError) as e:
            raise AIServiceCallException(
                "AI 返回结果不能通过结构化校验: " + str(e)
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
            raise CorruptDataError(f"Conversation {conversation_id} not found")

        if not now_turn:
            raise CorruptDataError(f"Turn {turn_id} not found")

        return now_turn, now_conv

    def _check_revision(
        self, ai_result: AgentRunResponse, now_turn: ConversationTurn
    ) -> None:
        """
        检查 AI 返回结果的修订版本是否与当前轮次一致。
        如果不一致, 标记轮次回到 COLLECTING, 放回候选池, 并抛出 OutOfDateError。
        """

        if ai_result.revision != now_turn.revision:
            raise OutOfDateError(
                f"Turn {now_turn.id} revision {ai_result.revision} -> {now_turn.revision}"
            )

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
