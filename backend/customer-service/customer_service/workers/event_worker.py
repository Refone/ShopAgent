"""Event Worker：轮询 RealtimeEvent 并分发实时通知，随 web 进程运行。"""

import pydantic
import redis
import sqlalchemy
from sqlalchemy import select

from customer_service.workers.base import BaseWorker
from shopagent.common.utils import get_utcnow
from shopagent.infra.logger import LOG
from shopagent.infra.pgsql import AsyncSession, cs_db_session_factory
from shopagent.infra.redis_client import REDIS_CLIENT
from shopagent.schemas.domain.event import NewMessageEventData
from shopagent.schemas.enums import RealtimeEventType
from shopagent.schemas.orm.customer_service import RealtimeEvent


class UnknownEvent(Exception):
    """未知事件类型异常"""


class NoUnpublishedEvent(Exception):
    """没有未发布事件"""


def _mark_event_as_published(event: RealtimeEvent) -> None:
    event.published_at = get_utcnow()


async def _fetch_unpublish_event(session: AsyncSession) -> RealtimeEvent:
    db_result = await session.execute(
        select(RealtimeEvent)
        .where(RealtimeEvent.published_at.is_(None))
        .order_by(RealtimeEvent.id)
        .limit(1)
    )

    event = db_result.scalar_one_or_none()
    if event is None:
        raise NoUnpublishedEvent()

    return event


class EventWorker(BaseWorker):
    """自动扫描 RealtimeEvent 表, 并将实时事件发布到 Redis 对应频道"""

    def __init__(self):
        self._session_factory = cs_db_session_factory

    async def tick(self) -> bool:
        async with self._session_factory() as session:
            try:
                event: RealtimeEvent = await _fetch_unpublish_event(session)

                match event.event_type:
                    case RealtimeEventType.NEW_MESSAGE:
                        # 完整频道名（如 new_msg:<user_id>）
                        redis_channel = (
                            f"{RealtimeEventType.NEW_MESSAGE}:{event.target}"
                        )
                        event_data = NewMessageEventData.model_validate(
                            event.data
                        ).model_dump_json()
                    case RealtimeEventType.HANDOFF_REQUEST:
                        redis_channel = (
                            f"{RealtimeEventType.HANDOFF_REQUEST}:{event.target}"
                        )
                        event_data = "null"
                    case _:
                        # 未知事件类型也要推进队列，避免队头事件永久阻塞后续事件。
                        raise UnknownEvent()

                await REDIS_CLIENT.publish(
                    redis_channel,
                    event_data,
                )

                _mark_event_as_published(event)

                await session.commit()

                return True

            except NoUnpublishedEvent:
                return False

            except (UnknownEvent, pydantic.ValidationError):
                # 防止坏事件卡死 Worker，直接标记为已发布，跳过该事件。
                LOG.warning(
                    f"Unknown event type {event.event_type if hasattr(event, 'event_type') else 'N/A'}, skipping event {event.id if hasattr(event, 'id') else 'N/A'}"
                )
                _mark_event_as_published(event)
                await session.commit()
                return False

            except redis.RedisError as e:
                LOG.error(f"Failed to publish event {event.id}: {e}")
                await session.rollback()
                return False

            except sqlalchemy.exc.SQLAlchemyError as e:
                LOG.warning(
                    f"Database error while processing event {event.id if hasattr(event, 'id') else 'N/A'}: {e}"
                )
                await session.rollback()
                return False
