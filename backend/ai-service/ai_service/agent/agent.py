from langchain.agents import create_agent
from langchain.agents.middleware import ToolCallLimitMiddleware
from langchain.agents.structured_output import ToolStrategy

from ai_service.agent.harness.middleware.tool_disclosure import (
    ToolDisclosureMiddleware,
)
from ai_service.agent.harness.prompt.system_prompt import build_system_prompt
from ai_service.agent.harness.run.structured_output import AgentStructuredOutput
from ai_service.agent.harness.tools.menu import TOOL_MENU
from ai_service.agent.llm.deepseek import get_deepseek


def create_ai_agent():
    return create_agent(  # type:ignore
        model=get_deepseek(),
        system_prompt=build_system_prompt(),
        tools=TOOL_MENU.get_agent_tools(),
        # response_format=ProviderStrategy(
        #     AgentStructuredOutput
        # ),  # 显式通过模型能力结构化输出，而非降级为结构化工具调用, Deepseek 大概率第一次格式错误
        response_format=ToolStrategy(AgentStructuredOutput),
        middleware=[
            # 渐进式披露：只把 Jev 圈定的候选工具交给模型
            ToolDisclosureMiddleware(),
            # 两个工具调用(同类商品搜索和浏览商品列表)次数限制
            # 防止 Agent 逛街停不下来
            ToolCallLimitMiddleware(
                tool_name="search_products",
                run_limit=3,
                exit_behavior="continue",
            ),
            ToolCallLimitMiddleware(
                tool_name="list_products",
                run_limit=2,
                exit_behavior="continue",
            ),
        ],
    )


if __name__ == "__main__":
    agent = create_ai_agent()

    test = agent.invoke(
        {"messages": [{"role": "user", "content": "你好, 可以介绍一下你自己吗？"}]}
    )

    print(test)
