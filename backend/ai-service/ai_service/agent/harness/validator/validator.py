from sqlalchemy.ext.asyncio import AsyncSession

from ai_service.agent.harness.run.structured_output import AgentStructuredOutput


class InvalidAgentOutputError(Exception):
    """
    Agent 推理在合理范围内的不正确，如"询问订单没有给订单号"
    """


class Validator:
    def __init__(self, db_session: AsyncSession):
        self._db = db_session

    async def validate_agent_output(
        self,
        trace_id: str,
        agent_output: AgentStructuredOutput,
    ):
        """
        验证 Agent 的输出是否合理。

        :param trace_id: AgentTrace 的 ID
        :param agent_output: Agent 的结构化输出
        :raises InvalidAgentOutputError: 如果输出不合理
        """
