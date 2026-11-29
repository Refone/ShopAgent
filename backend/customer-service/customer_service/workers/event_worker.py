"""Event Worker 独立进程：轮询 RealtimeEvent 并分发实时通知。"""

# 必须在导入 shopagent.infra.logger 之前设置 APP_NAME。

import asyncio
import os

os.environ.setdefault("APP_NAME", "event-worker")

from customer_service.workers.base import BaseWorker


class EventWorker(BaseWorker):
    """Auto scan RealtimeEvent and dispatch notifications.

    TODO: 事件处理逻辑尚未实现，当前仅保持进程骨架可运行。
    """

    async def tick(self) -> bool:
        # 尚无事件处理逻辑：空转一个轮询周期
        return False


def main() -> None:
    """Worker process entry point."""
    asyncio.run(EventWorker().run(2000))


if __name__ == "__main__":
    main()
