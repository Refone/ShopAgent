"""一条命令同时拉起两个后端：uv run python main.py。"""

import asyncio

import uvicorn

from server_a import app as app_a
from server_b import app as app_b


async def main() -> None:
    """在同一个进程里同时启动 serverA(8001) 和 serverB(8002)。"""
    # 两个 server 共用同一进程和事件循环：任一退出或出错，asyncio.run 都会取消 gather，
    # 两个 uvicorn Server 一起走停机流程，两个后端的生命周期因此绑定在一起（同生共死）
    await asyncio.gather(
        uvicorn.Server(uvicorn.Config(app_a, host="127.0.0.1", port=8001)).serve(),
        uvicorn.Server(uvicorn.Config(app_b, host="127.0.0.1", port=8002)).serve(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass  # Ctrl+C 时两个 server 已优雅退出
