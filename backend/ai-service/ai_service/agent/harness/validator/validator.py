from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_service.agent.harness.run.structured_output import AgentStructuredOutput
from ai_service.agent.harness.validator.grounding import is_reply_grounded
from shopagent.schemas.domain.message import Choice, MessageObjectType
from shopagent.schemas.enums import ReplyType
from shopagent.schemas.orm.ai_service import AgentToolCall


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
    ) -> AgentStructuredOutput:
        """
        验证 Agent 的输出是否合理。

        :param trace_id: AgentTrace 的 ID
        :param agent_output: Agent 的结构化输出
        :raises InvalidAgentOutputError: 如果输出不合理
        """

        # 1. 获取回复类型
        reply_type = agent_output.reply_type

        # 2. 查询工具调用记录
        result = await self._db.execute(
            select(AgentToolCall)
            .where(AgentToolCall.trace_id == trace_id)
            .order_by(AgentToolCall.created_at)
        )

        all_tool_calls = result.scalars().all()

        if ReplyType.ANSWER == reply_type:
            """有可能是用户读【写】任务，处理后的结果"""
            # 3.1 Jev 事实校验：回复中的业务事实必须来自工具结果
            if not await is_reply_grounded(agent_output.reply_text, all_tool_calls):
                raise InvalidAgentOutputError(
                    "回复中包含工具结果无法支撑的业务事实，"
                    "请先调用工具核实，或只基于已有工具结果作答。"
                )

        # 3.2 校验回复类型是转人工请求（REQUEST_HANDOFF）
        if ReplyType.REQUEST_HANDOFF == reply_type:
            _handoff_summary_is_required(agent_output)

        # 3.3 校验回复类型意图澄清（CLARIFY）
        if ReplyType.CLARIFY == reply_type:
            # a) 构建澄清选项卡
            agent_output.choices = _build_clarify_choices(all_tool_calls)

        # 4. 校验回复类型是明确拒绝（DECLINE）
        return agent_output


def _build_clarify_choices(tool_calls: list[AgentToolCall]) -> list[Choice]:
    for tool_call in tool_calls:
        # 如果调用过 list_orders 工具且调用成功，
        # /api/v1/orders 接口会返回列表，列表不唯一时，就会 CLARIFY,
        # 然后进入这个函数构建 choice 结构体
        if tool_call.tool_name == "list_orders" and tool_call.success == True:
            return [
                Choice(
                    object_type=MessageObjectType.ORDER,
                    object_id=order["id"],
                    label=f"{order['id']} · {'、'.join(item['product_name'] for item in order['items'])}",
                    description=f"¥{order['total_amount']} · {order['status_label']}",
                )
                for order in tool_call.result["data"][:5]  # 最多展示五个订单选项
            ]

    return []


def _handoff_summary_is_required(agent_output: AgentStructuredOutput) -> None:
    if not agent_output.handoff_summary:
        raise InvalidAgentOutputError("请求转人工必须提供 handoff_summary")
