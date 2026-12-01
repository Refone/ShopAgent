from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.schemas.orm.customer_service import (
    Conversation,
    ConversationMode,
    Handoff,
)


class AdminService:
    def __init__(self, db_session: AsyncSession):
        self._db = db_session

    async def _get_count(self, column, *condition) -> int:
        return await self._db.scalar(select(func.count(column)).where(*condition))

    async def get_metrics(self):
        """
        获取指标信息 (Customer 业务指标)
        """
        return {
            "conversations": await self._get_count(Conversation.id),
            "handoffs": await self._get_count(Handoff.id),
            "queued": await self._get_count(
                Conversation.id, Conversation.mode == ConversationMode.QUEUED
            ),
            "human": await self._get_count(
                Conversation.id, Conversation.mode == ConversationMode.HUMAN
            ),
        }
