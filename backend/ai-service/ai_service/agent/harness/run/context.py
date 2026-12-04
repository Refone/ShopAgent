from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AgentRunContext:
    """
    上下文： 关注点在外部数据不会修改(静态只读)
    """

    access_token: str  # 工具执行的时候要用（调用电商服务，要求提供认证信息）
    trace_id: str  # 工具执行的时候用(工具结果要保存到agent_too_call表中需要)
    # Candidate tool names selected by Jev; None means expose all tools
    candidate_tools: frozenset[str] | None = None
