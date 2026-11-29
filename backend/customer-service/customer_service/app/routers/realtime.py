from fastapi import APIRouter, WebSocket, WebSocketDisconnect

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

    try:
        async for message in r.listen():
            if message["type"] == "message":
                message_data = message["data"]
                await ws.send_text(message_data)
    except WebSocketDisconnect:
        await r.unsubscribe(*redis_channels)
