"""生产者：收到 A 页点赞后发布到对应颜色通道；只发不收，不计数。"""

from pathlib import Path

import redis.asyncio as redis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

BASE_DIR = Path(__file__).resolve().parent
# 红、蓝两个通道，即两种点赞各自的消息通道，必须与 server_b.py 一致
CHANNELS = {"red": "demo:like:red", "blue": "demo:like:blue"}
REDIS_URL = "redis://127.0.0.1:6379/0"

app = FastAPI(title="Redis Queue Demo · A (producer)")
r = redis.from_url(REDIS_URL, decode_responses=True)


@app.get("/")
async def index() -> FileResponse:
    """Serve page A."""
    return FileResponse(BASE_DIR / "A.html")


@app.websocket("/ws")
async def ws_like(websocket: WebSocket) -> None:
    """Receive a like from page A and publish it to its color channel."""
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()  # 页面发来 {"color": "red"} 或 blue
            color = data["color"]  # "red" 或 "blue"
            # 生产：按颜色发布到对应通道；不等待回执、不计数，消费与总数都在 B 侧
            await r.publish(CHANNELS[color], "like")
    except WebSocketDisconnect:
        pass
