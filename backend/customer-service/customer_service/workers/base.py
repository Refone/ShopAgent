"""Background worker 进程骨架。

每个 worker 文件都是可独立运行的进程：
- 生产：Docker 容器 CMD `python -m customer_service.workers.xxx`
- 本地：`uv run python -m customer_service.workers.xxx`

骨架提供统一的事件循环与 SIGTERM/SIGINT 优雅退出，业务 worker 只需实现 tick()。
"""

import asyncio
import signal
from abc import ABC, abstractmethod

from shopagent.infra.logger import LOG


class BaseWorker(ABC):
    """Polling worker skeleton with graceful shutdown on SIGTERM/SIGINT."""

    def __init__(self) -> None:
        self._stopping = False

    @property
    def name(self) -> str:
        """Worker display name for logs."""
        return type(self).__name__

    def request_stop(self) -> None:
        """Request the polling loop to stop (signal-safe)."""
        self._stopping = True

    @abstractmethod
    async def tick(self) -> bool:
        """Process one unit of work.

        Returns:
            True when work was done; False makes the loop sleep one poll interval.
        """
        raise NotImplementedError

    async def run(self, interval_ms: int) -> None:
        """Run the polling loop until a stop signal arrives."""
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGTERM, signal.SIGINT):
            try:
                loop.add_signal_handler(sig, self.request_stop)
            except NotImplementedError:  # Windows 无 add_signal_handler
                signal.signal(sig, lambda *_: self.request_stop())

        LOG.info(f"{self.name} started, poll interval {interval_ms}ms")
        while not self._stopping:
            try:
                worked = await self.tick()
            except asyncio.CancelledError:
                raise
            # 兜底所有异常，保证轮询任务不会因单次失败而退出
            except Exception as exc:  # noqa: BLE001
                LOG.exception(f"{self.name} tick failed: {exc}")
                worked = False

            if not worked and not self._stopping:
                await asyncio.sleep(interval_ms / 1000)

        LOG.info(f"{self.name} stopped")
