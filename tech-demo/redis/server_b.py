"""消费者：订阅红/蓝两个通道，分别计数后推给 B 页。"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

import redis.asyncio as redis
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

BASE_DIR = Path(__file__).resolve().parent
# 红、蓝两个通道，必须与 server_a.py 一致
CHANNELS = {"red": "demo:like:red", "blue": "demo:like:blue"}
COLOR_BY_CHANNEL = {channel: color for color, channel in CHANNELS.items()}  # 通道 -> 颜色
REDIS_URL = "redis://127.0.0.1:6379/0"

counts = {"red": 0, "blue": 0}  # 两个通道各自计数，只存在 B 端内存，刷新页面即清零
clients: set[WebSocket] = set()  # 当前连着的 B 页面

r = redis.from_url(REDIS_URL, decode_responses=True)


async def broadcast_counts() -> None:
    """Push the latest counts to every connected B page."""
    for websocket in list(clients):
        try:
            await websocket.send_json(counts)
        except WebSocketDisconnect:
            clients.discard(websocket)  # 页面已断开，清理连接


async def consume_loop() -> None:
    """Subscribe to both channels; each like increments its own color."""
    # pubsub 使用独立连接；忽略 subscribe 确认消息，否则会被当成一次点赞
    pubsub = r.pubsub(ignore_subscribe_messages=True)
    await pubsub.subscribe(*CHANNELS.values())  # 同时订阅红、蓝两个通道
    # 消费：消息从哪个通道来就计入哪种颜色；没有消息时阻塞等待，不空转耗 CPU
    async for message in pubsub.listen():
        counts[COLOR_BY_CHANNEL[message["channel"]]] += 1
        await broadcast_counts()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    """Bind the Redis consumer to the server lifecycle."""
    # 启动：把 Redis 监听挂成后台任务，与 WebSocket 共用同一个事件循环
    task = asyncio.create_task(consume_loop())
    yield
    # 停机：uvicorn 关闭时执行到这里，取消监听任务 —— WebSocket 服务与 Redis 监听同生共死
    task.cancel()


app = FastAPI(title="Redis Queue Demo · B (consumer)", lifespan=lifespan)


@app.get("/")
async def index() -> FileResponse:
    """Serve page B."""
    return FileResponse(BASE_DIR / "B.html")


@app.websocket("/ws")
async def ws_view(websocket: WebSocket) -> None:
    """Keep a B page connected and push counts to it."""
    # 页面断开只结束这一条 WS 连接；Redis 监听是全局任务，只随服务停机而结束（见 lifespan）
    await websocket.accept()
    counts["red"] = counts["blue"] = 0  # B 页面（重新）连上就清零，实现“刷新清零”
    await websocket.send_json(counts)
    clients.add(websocket)
    try:
        while True:
            await websocket.receive_text()  # 仅为保持连接，B 页不发送数据
    except WebSocketDisconnect:
        clients.discard(websocket)
