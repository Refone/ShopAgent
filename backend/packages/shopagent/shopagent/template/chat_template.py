"""
System message templates for chat interactions
"""

TEMPLATE_HUMAN_HANDOFF_REQUESTED = "正在为您转接人工服务, 请稍候..."

HANDOFF_RESOLVED = "人工客服已经结束, 稍后由 AI 继续为你服务。"


def HANDOFF_CONNECTED(staff_id: str) -> str:
    return f"人工客服{staff_id}已接入"
