import json
from typing import Any

from langchain_core.messages import BaseMessage


def build_result(run_result: dict[str, Any]) -> dict[str, Any]:
    """
    构建最终的 Agent 执行结果

    Agent 状态中的 messages 是 LangChain 消息对象，不能直接 JSON 序列化，
    需要先转换为普通字典；其余字段再统一做一次 JSON 往返，保证可写入 JSONB。
    """

    state: dict[str, Any] = run_result or {}
    messages: list[Any] = state.get("messages") or []

    serialized_messages = [
        message.model_dump(mode="json") if isinstance(message, BaseMessage) else message
        for message in messages
    ]

    return json.loads(
        json.dumps(
            {**state, "messages": serialized_messages},
            ensure_ascii=False,
            default=str,
        )
    )
