from pydantic import Field, model_validator

from ai_service.agent.harness.rules.page_action import ActionCode
from shopagent.schemas.base import LLMStructuredOutputModel
from shopagent.schemas.domain.message import Choice
from shopagent.schemas.enums import ReplyType


class PageActionData(LLMStructuredOutputModel):
    """定义 Agent 建议用户前往页面完成的操作。
    Attributes:
        action_code (ActionCode): 服务端允许的页面动作编码
        resource_id (str | None): 页面动作关联的业务资源编号，仅具体订单操作或订单详情页面需要提供。必须来自工具成功确认的业务资源，不允许模型自行生成。订单列表页不提供。
    """

    action_code: ActionCode = Field(description="服务端允许的页面动作编码")

    resource_id: str | None = Field(
        default=None,
        description=(
            "页面动作关联的业务资源编号。"
            "仅具体订单操作或订单详情页面需要提供。"
            "必须来自工具成功确认的业务资源，不允许模型自行生成。"
            "订单列表页不提供。"
        ),
    )


class AgentStructuredOutput(LLMStructuredOutputModel):
    """Agent 面向用户的最终结构化业务响应。"""

    reply_type: ReplyType = Field(description="本轮客服回复的业务类型")

    reply_text: str = Field(
        min_length=1, description="可以直接展示给用户的完整回复内容"
    )

    handoff_summary: str | None = Field(
        default=None,
        description=(
            "仅当 reply_type 为 REQUEST_HANDOFF 时提供。"
            "总结用户诉求、已确认信息、已完成操作及转人工原因。"
        ),
    )

    page_action: PageActionData | None = Field(
        default=None,
        description=(
            "仅当业务流程明确要求引导用户进入指定页面时提供。"
            "仅查询信息、解释规则或尚未满足操作条件时不提供。"
        ),
    )

    choices: list[Choice] | None = Field(
        default=None,
        description=(
            "仅当 reply_type 为 CLARIFY 时提供。用于向用户展示可供选择的澄清选项。"
        ),
    )

    @model_validator(mode="after")
    def validate_business_rules(self):
        if self.reply_type == ReplyType.REQUEST_HANDOFF:
            if not self.handoff_summary:
                raise ValueError("REQUEST_HANDOFF 必须提供 handoff_summary")
        elif self.handoff_summary is not None:
            raise ValueError("非 REQUEST_HANDOFF 不允许提供 handoff_summary")

        return self
