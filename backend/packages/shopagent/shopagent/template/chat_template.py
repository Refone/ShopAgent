"""
System message templates for chat interactions
"""

HANDOFF_RESOLVED = "人工客服已经结束, 稍后由 AI 继续为你服务。"

AGENT_FALLBACK_HANDOFF_REQUESTED = (
    "抱歉, 您的问题超出了我的能力, 正在为您转接人工服务..."
)

TURN_WORKER_FALLBACK = "AI 貌似开小差了, 正在为您转接人工服务..."


def HANDOFF_CONNECTED(staff_id: str) -> str:
    return f"人工客服{staff_id}已接入"
