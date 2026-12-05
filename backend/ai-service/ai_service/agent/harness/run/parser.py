import json

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage

from ai_service.agent.harness.rules.page_action import PAGE_ACTION_MENU, PageAction
from ai_service.agent.harness.run.structured_output import (
    AgentStructuredOutput,
    PageActionData,
)
from shopagent.common.settings import get_settings
from shopagent.schemas.api.ai_service import AgentRunRequest, AgentRunResponse
from shopagent.schemas.domain.message import MessageData
from shopagent.schemas.enums import MessageRole, ReplyType
from shopagent.schemas.view.user_page import LinkCard
from shopagent.template.chat_template import (
    AGENT_FALLBACK_HANDOFF_REQUESTED,
    TURN_WORKER_FALLBACK,
)


def _build_history_messages(history: list[MessageData]) -> list[MessageData]:
    """
    构建历史消息

    裁剪策略：
    1。筛选最近N条历史消息(settings.history_message_limit)
    2. 从新往旧遍历，总长度超过 L 则舍弃更早的消息 (settings.history_character_budget)
    """

    settings = get_settings()

    # 1. 最新的历史消息裁剪
    candidate_history_messages = history[-settings.history_message_limit :]

    usage_total = 0

    # 2. 控制消息的字符长度
    messages = []
    # 从后往前遍历，触碰长度阈值，裁剪的是更老的消息
    for history_message in reversed(candidate_history_messages):
        message_content = _format_message(history_message)

        if len(message_content) + usage_total > settings.history_character_budget:
            break
        messages.append(history_message)
        usage_total = usage_total + len(message_content)

    # 3. 收集的历史消息反转
    messages.reverse()

    # 4. 获取用户角色的消息
    user_role_message_index = next(
        (
            index
            for index, message in enumerate(messages)
            if message.role == MessageRole.USER
        ),
        None,
    )

    return (
        messages[user_role_message_index:]
        if user_role_message_index is not None
        else messages
    )


def _build_current_messages(messages: list[MessageData]) -> str:
    """
    职责：将当前轮次的消息都拼接成一个"大"字符串
    :param messages:
    :return:
    """

    # 1. 获取当前轮次消息内容列表
    message_contents = [_format_message(message) for message in messages]

    # 2. 当前轮次消息长度(单条)
    if len(message_contents) == 1:
        return message_contents[0]

    # 3. 当前轮次消息长度(多条)#
    items = "\n".join(
        f"{index}. {content}" for index, content in enumerate(message_contents, start=1)
    )
    return "用户当前发送了多条消息，请您作为一个整体来理解:\n" + items


def _format_message(message: MessageData) -> str:
    """
    职责：格式化消息,返回消息内容
    :param message:
    :return:
    """

    # 1. 获取文本消息内容
    if message.type == "text":  # {"text":""}
        return message.content.get("text")

    # 2. 获取对象消息内容
    message_content = message.content

    return "消息是一个对象，结构是:\n" + json.dumps(
        message_content, ensure_ascii=False, indent=2
    )


def build_messages(payload: AgentRunRequest) -> list[BaseMessage]:
    """
    根据 AgentRunRequest 构建 LangChain 标准消息对象
    """

    # 1. 获取历史消息
    history_messages: list[MessageData] = _build_history_messages(payload.history)

    # 2. 标准化消息对象
    messages: list[BaseMessage] = [
        HumanMessage(content=_format_message(history_message))
        if history_message.role == MessageRole.USER
        else AIMessage(content=_format_message(history_message))
        for history_message in history_messages
    ]

    # 3. 当前轮次消息
    current_messages = _build_current_messages(payload.messages)

    messages.append(HumanMessage(content=current_messages))

    return messages


def _build_linkcard(page_action_data: PageActionData | None) -> LinkCard | None:
    """
    构建 LinkCard 类型的页面动作
    """
    if not page_action_data:
        return None

    page_action: PageAction | None = PAGE_ACTION_MENU.get_definition(
        page_action_data.action_code
    )
    if not page_action:
        return None

    return page_action.build_page(page_action_data.resource_id)


def build_result(
    revision: int,
    agent_result: AgentStructuredOutput,
) -> AgentRunResponse:
    return AgentRunResponse(
        **agent_result.model_dump(exclude={"page_action"}),
        revision=revision,
        page_action=_build_linkcard(agent_result.page_action),
    )


def fallback_handoff_result(revision: int) -> AgentRunResponse:
    return AgentRunResponse(
        revision=revision,
        reply_type=ReplyType.REQUEST_HANDOFF,
        reply_text=AGENT_FALLBACK_HANDOFF_REQUESTED,
        handoff_summary=TURN_WORKER_FALLBACK,
    )
