from pydantic import Field

from shopagent.schemas.base import APIContractModel
from shopagent.schemas.domain.message import Choice, MessageData
from shopagent.schemas.enums import ReplyType
from shopagent.schemas.view.user_page import LinkCard


class AgentRunRequest(APIContractModel):
    """
    AI Service 请求的请求结构

    Attributes:
        user_id: 当前处理会话轮次, 对应的发起用户的 ID。
        conversation_id: 当前轮次所处会话 ID。
        turn_id: 当前会话轮次 ID。
        turn_revision: 当前轮次的修订号, 请求与回复中此字段值相等。
        history: 历史消息列表。
        messages: 当前轮次的用户消息列表。
    """

    user_id: str
    conversation_id: int
    turn_id: int
    turn_revision: int
    history: list[MessageData]
    messages: list[MessageData] = Field(
        min_length=1, description="User messages to process in this turn."
    )


class AgentRunResponse(APIContractModel):
    """
    AI Service 请求返回结构

    Attributes:
        revision: Turn.revision, 请求调用方通过这个字段检查 AI 答复是否过期。
        reply_type: 回复类型，参考 ReplyType 枚举。
        reply_text: 可以展示给用户的回复文本。
        handoff_summary: 仅在 REQUEST_HANDOFF 回复中设置的交接摘要。
        page_action: 链接卡片 (LinkCard) 视图数据模型。
        choices: 仅在 CLARIFY 回复中设置的澄清选项。
    """

    revision: int = Field(
        description="Turn.revision, 请求调用方通过这个字段检查 AI 答复是否过期"
    )
    reply_type: ReplyType = Field(description="回复类型，参考 ReplyType 枚举。")
    reply_text: str = Field(description="可以展示给用户的回复文本。")

    handoff_summary: str | None = Field(
        default=None,
        description="仅在 REQUEST_HANDOFF 回复中设置的交接摘要。",
    )
    page_action: LinkCard | None = Field(
        default=None,
        description="链接卡片 (LinkCard) 视图数据模型。",
    )
    choices: list[Choice] | None = Field(
        default=None,
        description="仅在 CLARIFY 回复中设置的澄清选项。",
    )
