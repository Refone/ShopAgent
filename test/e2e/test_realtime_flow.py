"""e2e 看护实时链路：

发消息 -> 创建会话/轮次 -> turn worker 领取 -> 请求 ai-service ->
AI 回复落库 + 通知记录写入 -> event worker 领取 -> 发布 Redis ->
/api/v1/realtime 的 ws 订阅 -> 实时推送回客户端。
"""

from __future__ import annotations

import json
import time
import uuid

import httpx
from sqlalchemy import text
from sqlalchemy.engine import Engine
from websockets.sync.client import connect

CHAT_TEXT = "我的订单什么时候发货？"

# 轮询链路最长等待：turn worker 2s + ai-service + event worker 2s + 余量
EVENT_TIMEOUT_SECONDS = 45.0


def _wait_published(db_engine: Engine, user_id: str, timeout: float = 10.0) -> None:
    """等待 event worker 将本用户的通知记录标记为已发布（published_at）。"""
    deadline = time.monotonic() + timeout
    while True:
        with db_engine.connect() as connection:
            published = connection.execute(
                text(
                    "SELECT count(*) FROM realtime_events "
                    "WHERE target = :user_id AND published_at IS NOT NULL"
                ),
                {"user_id": user_id},
            ).scalar_one()
            total = connection.execute(
                text("SELECT count(*) FROM realtime_events WHERE target = :user_id"),
                {"user_id": user_id},
            ).scalar_one()
        if total and published == total:
            return
        if time.monotonic() > deadline:
            raise AssertionError(f"通知记录未发布: {published}/{total}")
        time.sleep(0.5)


def test_realtime_push_chain(
    api_client: httpx.Client,
    customer_headers: dict[str, str],
    customer_token: str,
    db_engine: Engine,
    chat_user: str,
    ws_url: str,
) -> None:
    message_uuid = f"msg_test_{uuid.uuid4().hex}"

    # 1. 建立 ws 连接并鉴权，收到 connected 后通道可用
    with connect(ws_url, open_timeout=10.0) as ws:
        ws.send(json.dumps({"type": "authenticate", "token": customer_token}))
        first_frame = json.loads(ws.recv(timeout=10.0))
        assert first_frame["event_type"] == "connected"

        # 2. 发送消息
        send_response = api_client.post(
            "/api/v1/chat/messages",
            headers=customer_headers,
            json={
                "message_uuid": message_uuid,
                "type": "text",
                "content": {"text": CHAT_TEXT},
            },
        )
        assert send_response.status_code == 200, send_response.text

        # 3. 经 turn worker / ai-service / event worker / Redis 收到 AI 回复推送
        event = json.loads(ws.recv(timeout=EVENT_TIMEOUT_SECONDS))

    assert event["role"] == "AI"
    assert event["uuid"] != message_uuid
    assert event["content"]["text"] == f"Get your question: {CHAT_TEXT}"

    # 4. 落库断言：轮次完成、消息成对、通知记录已发布
    with db_engine.connect() as connection:
        conversation_ids = (
            connection.execute(
                text("SELECT id FROM conversations WHERE user_id = :user_id"),
                {"user_id": chat_user},
            )
            .scalars()
            .all()
        )
        assert len(conversation_ids) == 1

        turns = (
            connection.execute(
                text(
                    "SELECT status FROM conversation_turns WHERE conversation_id = :cid"
                ),
                {"cid": conversation_ids[0]},
            )
            .scalars()
            .all()
        )
        assert turns == ["COMPLETED"], turns

        roles = (
            connection.execute(
                text(
                    "SELECT role FROM messages WHERE conversation_id = :cid ORDER BY id"
                ),
                {"cid": conversation_ids[0]},
            )
            .scalars()
            .all()
        )
        assert roles == ["USER", "AI"], roles

    _wait_published(db_engine, chat_user)
