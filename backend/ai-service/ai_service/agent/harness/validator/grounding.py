import json
from collections.abc import Sequence

from typesafe_sdk import Noul

from ai_service.agent.harness.tools.menu import TOOL_MENU, ToolCategory
from ai_service.agent.llm.jev import create_jev_client
from shopagent.infra.logger import LOG
from shopagent.schemas.orm.ai_service import AgentToolCall

# 回复中存在"无依据业务事实"的概率达到该值，视为编造
# 拿 P(有伪造成分) 与 UNGROUNDED_THRESHOLD 比较，小于即判定为有依据
# 越大越严格，意味着模型更容易判定回复为编造
UNGROUNDED_THRESHOLD = 0.7


async def is_reply_grounded(
    reply_text: str, tool_calls: Sequence[AgentToolCall]
) -> bool:
    """
    Ask Jev whether the reply contains business facts unsupported by tool results.

    :return: False if Jev judges the reply as ungrounded; True otherwise (including Jev failure)
    """
    # 过滤掉 GUIDANCE 类型的工具调用结果，只保留其他类型的工具调用结果
    tool_results = [
        {"tool": call.tool_name, "arguments": call.arguments, "result": call.result}
        for call in tool_calls
        if TOOL_MENU.get_tool_category(call.tool_name) is not ToolCategory.GUIDANCE
    ]
    # tool_results 示例数据:
    # [
    #     {"tool": "query_order", "arguments": {"order_id": "123"}, "result": {"status": "shipped"}},
    #     {"tool": "query_inventory", "arguments": {"sku": "456"}, "result": {"stock": 10}},
    # ]

    try:
        async with create_jev_client() as client:
            response = await client.system_one(
                state={
                    "reply": reply_text,
                    "tool_results": json.dumps(tool_results, ensure_ascii=False),
                },
                questions={
                    "ungrounded": Noul(
                        instructions=(
                            "客服回复(reply)中是否包含无法从工具结果(tool_results)中找到依据的业务事实，"
                            "如订单号、金额、订单状态、物流进度、库存、商品参数、平台规则？"
                            "寒暄、引导语和澄清提问不算业务事实。"
                        )
                    )
                },
            )
    except Exception as e:  # noqa
        # Jev 只是辅助校验，出错时放行，不影响主流程
        LOG.warning(f"Jev grounding check failed, skip: {e}")
        return True

    probability = response.nouls["ungrounded"].noul
    LOG.info(f"Jev ungrounded probability: {probability}")

    return probability < UNGROUNDED_THRESHOLD


if __name__ == "__main__":
    import asyncio

    async def main():
        reply_text = "您的订单 ORDER 1123413145 已发货"
        tool_calls = [
            AgentToolCall(
                tool_name="query_order",
                arguments={"order_id": "ORDER 2123413145"},
                result={"status": "shipped"},
            )
        ]
        grounded = await is_reply_grounded(reply_text, tool_calls)
        print(f"是否有依据: {grounded}")

    asyncio.run(main())
