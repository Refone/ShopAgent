import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain_core.runnables import RunnableBranch, RunnableLambda
from langchain_deepseek import ChatDeepSeek
from openai import OpenAI
from pydantic import BaseModel, Field
from rich import print as rprint

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

jev_client = OpenAI(
    api_key=os.environ["JEVMODEL_API_KEY"],
    base_url="https://jevmodel.org/v1",
)


# 定义升级简报的输出结构：severity 只能是 high/critical，另外两项是文本。
# 下游模型使用这个 Pydantic 模型约束输出，便于程序按字段读取，而不是解析自由文本。
class EscalationBrief(BaseModel):
    severity: Literal["high", "critical"]
    owner_team: str = Field(description="目标 On-call 团队")
    next_action: str = Field(description="具体的缓解步骤")


# 准备负责“升级后写简报”的聊天模型。结构化输出与上面的模型绑定；
# 它只在下面的 Jev 判断命中升级分支时才会被调用。
chat_llm = ChatDeepSeek(
    model="deepseek-flash",
    api_key=os.environ["DEEPSEEK_API_KEY"],
    base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    temperature=0,
).with_structured_output(EscalationBrief)


def classify_with_jev(payload: dict) -> dict:
    # Jev 请求由 model、待判断的 state，以及一组命名问题组成。
    # NOTE:
    #   - 更推荐使用英文作为 Key 和枚举值(如 "route"、"risk"、"self_serve"、"escalate")
    #   - 描述内容可使用中文(如 instructions、criteria 的描述)，用什么语言问就用什么语言描述。
    res = jev_client.post(
        "/systemone",
        cast_to=dict,
        body={
            "model": "jev-latest",
            "state": payload["state"],
            "questions": {
                "route": {  # route 是一个 Choice 问题，用于判断处理路径
                    "type": "choice",  # Choice 问题
                    "instructions": "请选择该客户工单的处理路径。",
                    "criteria": {
                        "self_serve": "通过文档或状态检查即可回答的标准问题。",
                        "escalate": "存在退款威胁、安全风险或实时故障。",
                    },
                },
                "risk": {  # risk 是一个 Noul 问题，用于判断即时风险
                    "type": "noul",  # Noul 问题
                    "instructions": "是否存在即时的客户流失或财务风险？",
                },
            },
        },
    )
    # 保留输入中的其他上下文，并把 Jev 的 answers 放到 payload["jev"]，
    # 让后续 RunnableBranch 可以读取 route 和 risk 的判断结果。
    return {**payload, "jev": res["answers"]}


# LangChain 管道：先运行 Jev 分类，再根据 Jev 的结果选择后续动作。
chain = RunnableLambda(classify_with_jev) | RunnableBranch(
    (
        # if condition:
        lambda x: (
            x["jev"]["route"]["choice"] == "escalate"
            or x["jev"]["risk"]["noul"] >= 0.75
        ),
        # if branch
        RunnableLambda(lambda x: chat_llm.invoke(f"为以下情况起草简报: {x['state']}")),
    ),
    # else branch。
    RunnableLambda(
        lambda x: {"action": "auto_close", "route": x["jev"]["route"]["choice"]}
    ),
)

# 传入初始工单状态并运行整条管道；示例中的重复扣款与银行争议应关注风险升级路径。
# rprint(chain.invoke({"state": "一笔 $490 的重复扣款 — 正在与银行争议中。"}))
"""
EscalationBrief(
    severity='high',
    owner_team='支付/账务运营 (Payments Operations)',
    next_action='1) 在支付网关/账本中核查两笔 $490
的授权与结算记录，确认是否为同一订单的重复扣款（比对订单号、时间戳、卡号后四位、网关交易 ID）；2)
立即在争议工作流中登记该案，标记银行争议截止日（chargeback 响应窗口通常为 7–20 天），并指派专人跟进；3)
若确认为重复扣款，先行主动退款第二笔 $490，并准备退回凭证/账本截图作为争议举证材料提交银行；4)
同步客户一封书面说明（时间线、已退款金额、银行侧后续流程），避免客户重复发起争议或投诉升级；5)
在账单系统中对该客户/该订单加重复扣款防护标记，排查同批次是否还有其他订单受影响。'
)

Token 消耗: 401
"""

rprint(chain.invoke({"state": "你好。"}))
"""
{'action': 'auto_close', 'route': 'self_serve'}

Token 消耗: 379
"""

"""
整个例子(两个问题)跑下来 Token 消耗: 780 (非常稳定，正好等于分开跑之和)
"""
