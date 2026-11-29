from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(tags=["实时事件推送的路由"])


@router.websocket("/api/v1/realtime")
async def realtime_connection(ws: WebSocket):

    # 建立 WebSocket 连接, 把普通 HTTP 请求升级为 WebSocket 连接
    await ws.accept()

    try:
        while True:
            data = await ws.receive_json()

            if data.get("type") == "authenticate":
                await ws.send_json({"event_type": "connected"})

            await ws.send_json(
                {
                    "role": "AI",
                    "content": {"text": "WebSocket Auto Response"},
                    "conversation": "AI",
                }
            )
    except WebSocketDisconnect:
        pass
