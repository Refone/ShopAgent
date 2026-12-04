from langchain_core.messages import AIMessage, BaseMessage
from typesafe_sdk import Noul

from ai_service.agent.llm.jev import create_jev_client
from shopagent.infra.logger import LOG

# Noul probability >= HIT_THRESHOLD: intent hit; < MISS_THRESHOLD: intent miss
HIT_THRESHOLD = 0.5
MISS_THRESHOLD = 0.3

# Intent -> (Noul question for Jev, candidate tool names)
INTENTS: dict[str, tuple[str, frozenset[str]]] = {
    "order": (
        "用户当前诉求是否涉及查询订单列表、订单详情、订单状态，或修改/取消订单？",
        frozenset({"list_orders", "get_order"}),
    ),
    "logistics": (
        "用户当前诉求是否涉及发货、快递、物流进度或配送时间？",
        frozenset({"list_orders", "get_order", "get_logistics"}),
    ),
    "after_sales": (
        "用户当前诉求是否涉及退款、退货、换货等售后申请？",
        frozenset({"list_orders", "get_order", "list_after_sales"}),
    ),
    "product": (
        "用户当前诉求是否涉及商品信息、价格、库存，或寻找、推荐商品？",
        frozenset({"search_products", "get_product", "list_products"}),
    ),
}

# Tools always exposed regardless of intent
BASE_TOOLS = frozenset({"search_knowledge", "expand_tools"})


async def select_candidate_tools(messages: list[BaseMessage]) -> frozenset[str] | None:
    """
    Detect the user's intents with Jev and return the union of their candidate tools.

    :param messages: full conversation messages of this run
    :return: candidate tool names, or None meaning "expose all tools"
    """
    try:
        async with create_jev_client() as client:
            # 一个意图一个 Noul 问题，一次请求即可识别"一句话多个意图"
            response = await client.system_one(
                state={"dialogue": _recent_dialogue(messages)},
                questions={
                    name: Noul(instructions=question)
                    for name, (question, _) in INTENTS.items()
                },
            )
    except Exception as e:  # noqa
        # Jev 只是辅助决策，出错时降级为全部工具，不影响主流程
        LOG.warning(f"Jev intent routing failed, fallback to all tools: {e}")
        return None

    # 示例值: probabilities = {"order": 0.1, "logistics": 0.95, "after_sales": 0.9, "product": 0.0}
    probabilities = {name: answer.noul for name, answer in response.nouls.items()}
    LOG.info(f"Jev intent probabilities: {probabilities}")

    # 任一意图处于模糊区间，说明 Jev 拿不准，直接暴露全部工具
    if any(MISS_THRESHOLD <= p < HIT_THRESHOLD for p in probabilities.values()):
        return None

    # 合并所有命中意图的工具；一个都没命中（寒暄、规则咨询）时只保留基础工具
    hit_tools = [
        INTENTS[name][1] for name, p in probabilities.items() if p >= HIT_THRESHOLD
    ]
    return BASE_TOOLS.union(*hit_tools)


def _recent_dialogue(messages: list[BaseMessage]) -> list[str]:
    """
    Messages from the last AI reply to the end, formatted as "role: content".
    If there is no AI reply, all messages are kept.
    """
    # 只看最后一句会丢失上下文，如 AI: "要不要给你推荐类似商品？" 用户: "好啊"
    last_ai_index = max(
        (i for i, message in enumerate(messages) if isinstance(message, AIMessage)),
        default=0,
    )
    return [
        f"{'assistant' if isinstance(message, AIMessage) else 'user'}: {message.content}"
        for message in messages[last_ai_index:]
    ]
