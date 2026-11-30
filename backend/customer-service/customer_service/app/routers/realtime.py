import asyncio

from fastapi import APIRouter, WebSocket

from shopagent.infra.auth import authorized_websocket_user
from shopagent.infra.redis_client import REDIS_CLIENT
from shopagent.schemas.enums import RealtimeEventType, UserRole

router = APIRouter(tags=["实时事件推送的路由"])


@router.websocket("/api/v1/realtime")
async def realtime_connection(ws: WebSocket):

    # 建立 WebSocket 连接, 把普通 HTTP 请求升级为 WebSocket 连接
    await ws.accept()

    # 浏览器的 WebSocket 握手无法携带 Authorization 头，因此前端在连接建立后
    # 发送首帧 {"type": "authenticate", "token": ...}，服务端据此解析出 CurrentUser。
    # 用户端和客服端都需要实时事件，admin 端不建立 WebSocket 连接。
    current_user = await authorized_websocket_user(ws)

    # 鉴权通过后回复 connected，前端收到该事件后才认为通道可用。
    await ws.send_json({"event_type": "connected"})

    if current_user.role == UserRole.USER:
        redis_channels = [f"{RealtimeEventType.NEW_MESSAGE}:{current_user.user_id}"]
    elif current_user.role == UserRole.STAFF:
        # 客服端同时订阅新消息与转人工请求两个频道。
        redis_channels = [
            f"{RealtimeEventType.NEW_MESSAGE}:staff",
            f"{RealtimeEventType.HANDOFF_REQUEST}:staff",
        ]
    else:
        redis_channels = []

    r = REDIS_CLIENT.pubsub()
    if redis_channels:
        await r.subscribe(*redis_channels)

    # try:
    #     async for message in r.listen():
    #         if message["type"] == "message":
    #             message_data = message["data"]
    #             await ws.send_text(message_data)
    # except WebSocketDisconnect:
    #     await r.unsubscribe(*redis_channels)

    # NOTE: 上面的写法, WS 感知不到后台已经收工了，还在那里等集结号，
    # 而 uvicorn 的优雅结束方式，是等待所有 ASGI 任务完成后再退出。
    # 这就陷入了死等，从而在 uvicorn --reload 场景下出现:
    # "Waiting for background tasks to complete. (CTRL+C to force quit)"，
    # 无法体面退出。
    # 因此，需要 WS 和 Redis 绑定“共死”机制。

    async def forward_events() -> None:
        async for message in r.listen():
            if message["type"] == "message":
                await ws.send_text(message["data"])

    async def watch_disconnect() -> None:
        while True:
            message = await ws.receive()
            if message["type"] == "websocket.disconnect":
                return

    # 结束条件:
    #   1. r.listen() 正常结束
    #   2. WebSocket 断开连接, ws.send_text() 会抛出异常。
    forward_task = asyncio.create_task(forward_events())

    # 结束条件:
    #   1. ws.receive() 收到 disconnect 消息, 正常结束（浏览器关闭、刷新、uvicorn 优雅退出)
    disconnect_task = asyncio.create_task(watch_disconnect())

    try:
        done, pending = await asyncio.wait(
            [forward_task, disconnect_task],
            return_when=asyncio.FIRST_COMPLETED,
        )

        # 谁先结束，谁是 done, 另外一个是 pending。
        for task in pending:
            task.cancel()

        # task 的 cancel 需要等待，这个 await 就是一个优雅的等待
        await asyncio.gather(*done, *pending, return_exceptions=True)
    finally:
        await r.unsubscribe(*redis_channels)
        await r.aclose()
