"""Event Worker 独立进程：轮询 RealtimeEvent 并分发实时通知。"""

import asyncio
import json
import os

import sqlalchemy

# 必须在导入 shopagent.infra.logger 之前设置 APP_NAME。
os.environ.setdefault("APP_NAME", "event-worker")

import redis
from sqlalchemy import select

from customer_service.workers.base import BaseWorker
from shopagent.common.settings import get_settings
from shopagent.common.utils import get_utcnow
from shopagent.infra.logger import LOG
from shopagent.infra.pgsql import AsyncSession, cs_db_session_factory
from shopagent.infra.redis_client import REDIS_CLIENT
from shopagent.schemas.enums import RealtimeEventType
from shopagent.schemas.orm.customer_service import RealtimeEvent


async def _fetch_unpublish_event(session: AsyncSession) -> RealtimeEvent | None:
    db_result = await session.execute(
        select(RealtimeEvent)
        .where(RealtimeEvent.published_at.is_(None))
        .order_by(RealtimeEvent.id)
        .limit(1)
    )

    return db_result.scalar_one_or_none()


def _mark_event_as_published(session: AsyncSession, event: RealtimeEvent) -> None:
    event.published_at = get_utcnow()
    session.add(event)


class EventWorker(BaseWorker):
    """自动扫描 RealtimeEvent 并分发实时通知。"""

    def __init__(self):
        super().__init__()
        self._settings = get_settings()
        self._session_factory = cs_db_session_factory
        self._interval_ms = self._settings.turn_worker_pull_interval_ms

    async def tick(self) -> bool:
        # 每次处理一条未发布事件并推送到 Redis。
        async with self._session_factory() as session:
            event: RealtimeEvent | None = await _fetch_unpublish_event(session)

            if event is None:
                return False

            # Publish the event to Redis
            try:
                match event.event_type:
                    case RealtimeEventType.NEW_MESSAGE:
                        # 完整频道名（如 new_msg:<user_id>）
                        redis_channel = (
                            f"{RealtimeEventType.NEW_MESSAGE}:{event.target}"
                        )
                    case RealtimeEventType.HANDOFF_REQUEST:
                        redis_channel = (
                            f"{RealtimeEventType.HANDOFF_REQUEST}:{event.target}"
                        )
                    case _:
                        # 未知事件类型也要推进队列，避免队头事件永久阻塞后续事件。
                        LOG.warning(
                            f"Unknown event type {event.event_type}, skipping event {event.id}"
                        )
                        _mark_event_as_published(session, event)
                        await session.commit()
                        return True

                await REDIS_CLIENT.publish(
                    redis_channel,
                    json.dumps(event.data, ensure_ascii=False),
                )

                _mark_event_as_published(session, event)

                await session.commit()

                return True
            except redis.RedisError as e:
                LOG.error(f"Failed to publish event {event.id}: {e}")
            except sqlalchemy.SQLAlchemyError as e:
                LOG.error(f"Failed to commit event {event.id}: {e}")
                await session.rollback()

            return False


def main() -> None:
    """Worker process entry point."""
    asyncio.run(EventWorker().run(2000))


if __name__ == "__main__":
    main()
