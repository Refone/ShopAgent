"""Background worker 骨架。

worker 由 customer-service 的 FastAPI lifespan 启动，随 web 进程（包括
uvicorn 热重载）一起退出，不再作为独立进程运行。业务 worker 只需实现 tick()。
"""

import asyncio
from abc import ABC, abstractmethod

from shopagent.infra.logger import LOG


class BaseWorker(ABC):
    """Polling worker skeleton that stops when its asyncio task is cancelled."""

    @property
    def name(self) -> str:
        """Worker display name for logs."""
        return type(self).__name__

    @abstractmethod
    async def tick(self) -> bool:
        """Process one unit of work.

        Returns:
            True when work was done; False makes the loop sleep one poll interval.
        """
        raise NotImplementedError

    async def run(self, interval_ms: int) -> None:
        """Run the polling loop until the task is cancelled."""
        LOG.info(f"{self.name} started, poll interval {interval_ms}ms")
        try:
            while True:
                try:
                    worked = await self.tick()
                except asyncio.CancelledError:
                    raise
                # 兜底所有异常，保证轮询任务不会因单次失败而退出
                except Exception as exc:  # noqa: BLE001
                    LOG.exception(f"{self.name} tick failed: {exc}")
                    worked = False

                if not worked:
                    await asyncio.sleep(interval_ms / 1000)
        except asyncio.CancelledError:
            LOG.info(f"{self.name} stopped")
            raise
