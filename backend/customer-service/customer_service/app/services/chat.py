from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from customer_service.app.services.notification import (
    post_notification,
)
from shopagent.common.settings import get_settings
from shopagent.common.utils import UUIDPrefix, get_uid, get_utcnow
from shopagent.infra.logger import LOG
from shopagent.schemas.domain.message import TextContent
from shopagent.schemas.enums import (
    ConversationMode,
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


class ChatService:
    def __init__(self, db_session: AsyncSession):
        self._settings = get_settings()
        self._db = db_session

    async def insert_system_message(
        self,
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

        self._db.add(system_message)
        await self._db.flush()

        await post_notification(
            db_session=self._db,
            conversation=conversation,
            message=system_message,
            notification_type=RealtimeEventType.NEW_MESSAGE,
            notify_user=notify_user,
            notify_staff=notify_staff,
        )

    async def human_reply_to_user(
        self,
        conversation: Conversation,
        message_text: str,
    ) -> None:
        """
        人工客服在会话 conversation 中，回复用户 message_text 内容, 并发送通知给用户
        """

        now = get_utcnow()

        reply_message = Message(
            uuid=get_uid(UUIDPrefix.MESSAGE),
            conversation_id=conversation.id,
            role=MessageRole.HUMAN,
            message_type=MessageType.TEXT,
            content=TextContent(text=message_text).model_dump(),
            created_at=now,
        )

        self._db.add(reply_message)
        await self._db.flush()

        conversation.update_last_active(now)

        await post_notification(
            db_session=self._db,
            conversation=conversation,
            message=reply_message,
            notification_type=RealtimeEventType.NEW_MESSAGE,
            notify_user=True,
        )

    async def accept_user_message(
        self,
        user_id: str,
        message_uuid: str,
        message_type: str,
        message_content: dict[str, Any],
    ) -> str:
        """
        Accept and process a message sent by the frontend.

        1. Get or create the conversation.
        2. Create the message entity.
        3. Route message processing by conversation mode.
        4. Commit the database session.
        """
        LOG.info(
            f"Accepting message from user_id={user_id} with message_uuid={message_uuid} message_type={message_type} message_content={message_content}"
        )

        # Guard against duplicate submissions.
        db_result = await self._db.execute(
            select(Message).where(Message.uuid == message_uuid)
        )
        existing_message = db_result.scalar_one_or_none()
        if existing_message:
            LOG.warning(f"Message already exists: {existing_message.uuid}")
            return "failed"

        # Ensure the conversation exists.
        conversation = await self._ensure_conversation(user_id)
        LOG.info(f"Ensured conversation {conversation.uuid}")

        # Create the message entity.
        new_message = Message(
            uuid=message_uuid,
            conversation_id=conversation.id,
            role=MessageRole.USER,
            message_type=message_type,
            content=message_content,
        )

        self._db.add(new_message)
        await self._db.flush()  # 因为需要用到 new_message 的 id

        conversation.update_last_active()

        # Route processing by conversation mode.
        match conversation.mode:
            case ConversationMode.AI:
                # AI mode.
                # 如果捕获【人工服务】关键词，触发人工服务请求。
                # if (
                #     message_type == MessageType.TEXT
                #     and "人工服务" in message_content.get("text")
                # ):
                #     await self._handoff_service.request_handoff(conversation)
                #     await self.insert_system_message(
                #         conversation=conversation,
                #         message_text=TEMPLATE_HUMAN_HANDOFF_REQUESTED,
                #         notify_user=True,
                #     )
                #     return "handoff"

                # Get a conversation turn:
                #   1. no active turn -> create a new turn
                #   2. a RUNNING turn exists -> the AI is replying; the user interjected
                #   3. a COLLECTING turn exists -> inside the debounce window
                turn = await self._ensure_turn(conversation)
                LOG.debug(f"Ensured turn {turn}")

                self._append_message_to_turn(turn, new_message)

            case ConversationMode.QUEUED | ConversationMode.HUMAN:
                # Human mode.
                await post_notification(
                    db_session=self._db,
                    conversation=conversation,
                    message=new_message,
                    notification_type=RealtimeEventType.NEW_MESSAGE,
                    notify_staff=True,
                )
            case _:
                # Other modes.
                pass

        LOG.info(f"Committed message {new_message} to the database")

        return "success"

    # FIXME: 感觉确认会话的逻辑应该放到前端，并且调用接口前就该搞清楚 conversation id
    async def _ensure_conversation(self, user_id: str) -> Conversation:
        """Ensure the conversation exists, creating one if needed."""

        db_result = await self._db.execute(
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.mode.in_(
                    [
                        ConversationMode.AI,
                        ConversationMode.QUEUED,
                        ConversationMode.HUMAN,
                    ]
                ),
            )
            .with_for_update(of=Conversation)  # 锁定会话行，防止并发创建重复会话
        )

        conversation = db_result.scalar_one_or_none()

        if conversation:
            # The user has an open conversation.
            if conversation.is_expired():
                LOG.info(
                    f"Conversation[{conversation.mode}] {conversation.id} is expired, closing it"
                )
                conversation.close()
                await self._db.flush()
            else:
                # Return the active conversation (HUMAN or non-expired AI mode).
                LOG.info(
                    f"Found active conversation[{conversation.mode}] {conversation.id} for user_id={user_id}"
                )
                return conversation

        LOG.info(
            f"No active conversation found for user_id={user_id}, creating a new one"
        )
        # Create a new conversation.
        conversation = Conversation(
            user_id=user_id,
            mode=ConversationMode.AI,
        )
        self._db.add(conversation)
        await self._db.flush()  # new conversation.id required

        return conversation

    async def _ensure_turn(self, conversation: Conversation) -> ConversationTurn | None:
        """Return the active turn for the conversation, creating one if needed.

        An active turn is in COLLECTING or RUNNING state.
        """

        db_result = await self._db.execute(
            select(ConversationTurn)
            .where(
                ConversationTurn.conversation_id == conversation.id,
                ConversationTurn.status.in_(
                    [
                        TurnStatus.COLLECTING,
                        TurnStatus.RUNNING,
                    ]
                ),
            )
            .with_for_update(of=ConversationTurn)
        )

        turn = db_result.scalar_one_or_none()

        return turn or await self._create_new_turn(conversation)

    async def _create_new_turn(
        self,
        conversation: Conversation,
    ) -> ConversationTurn:
        """Create a new conversation turn for the first message."""

        turn = ConversationTurn(
            conversation_id=conversation.id,
            status=TurnStatus.COLLECTING,
            revision=0,
        )

        self._db.add(turn)
        await self._db.flush()  # 因为需要用到 turn 的 id

        return turn

    def _append_message_to_turn(
        self,
        turn: ConversationTurn,
        message: Message,
    ) -> None:
        """Append a message to the conversation turn.

        Two cases exist:
        1. COLLECTING: a new turn is open, append the message directly.
        2. RUNNING: the AI is replying and the user interjected; append the
           message to the new turn.

        This method does not branch on the case; it only bumps the revision.
        TurnWorker decides how to handle it when the AI result returns.
        """
        turn.revision += 1
        message.turn_id = turn.id

    async def get_history(self, user_id: str) -> dict[str, Any]:
        """Return the user's message history, including active and closed conversations."""

        LOG.info(f"Get History from user_id={user_id}")

        # Query all messages of the user.
        db_result = await self._db.execute(
            select(
                Message.uuid,
                Conversation.uuid.label("conversation_uuid"),  # Public UUID.
                Message.role,
                Message.content,
                Message.created_at,
            )
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Conversation.user_id == user_id)
        )

        all_messages = [dict(row) for row in db_result.mappings().all()]

        conversation = await self._ensure_conversation(user_id)

        LOG.info(
            f"Fetched {len(all_messages)} messages, current conversation({conversation.mode}): {conversation.id}"
        )

        return {
            "conversation_uuid": conversation.uuid,  # Current conversation ID.
            "conversation_mode": conversation.mode,  # Mode label shown in the frontend.
            "messages": all_messages,
        }
