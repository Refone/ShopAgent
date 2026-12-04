from collections.abc import Awaitable, Callable
from typing import Annotated, NotRequired

from langchain.agents.middleware import (
    AgentMiddleware,
    AgentState,
    ModelRequest,
    ModelResponse,
)
from langchain.agents.middleware.types import PrivateStateAttr

from ai_service.agent.harness.run.context import AgentRunContext


class ToolDisclosureState(AgentState):
    # Set to True by the `expand_tools` tool; private, not part of agent input/output
    tools_expanded: NotRequired[Annotated[bool, PrivateStateAttr]]


class ToolDisclosureMiddleware(AgentMiddleware[ToolDisclosureState, AgentRunContext]):
    """
    Progressive tool disclosure.

    Before each model call, only expose `context.candidate_tools` to the model.
    Once the model has called `expand_tools`, all registered tools are exposed.
    """

    # 注册自定义 state 字段；Agent 未配置 checkpointer，每次调用 Agent 时 state 都是全新的，
    # 因此展开只在本次调用内有效，下次调用会重新经过 Jev 路由
    state_schema = ToolDisclosureState

    # wrap_model_call 的异步版本, 内置函数，每次模型调用前自动执行
    async def awrap_model_call(
        self,
        # Context 可自定义, 这里选择我们自定义的 AgentRunContext
        request: ModelRequest[AgentRunContext],
        # ModelRequest 和 ModelResponse 是固定写法，不可自定义
        handler: Callable[[ModelRequest], Awaitable[ModelResponse]],
    ) -> ModelResponse:
        candidate_tools = request.runtime.context.candidate_tools

        # 未圈定候选工具，或模型已申请扩展：暴露全部工具
        # 什么修改都不做的 handler(request), 就包含了定义 agent 时声明的全部工具
        if candidate_tools is None or request.state.get("tools_expanded", False):
            return await handler(request)

        tools = [tool for tool in request.tools if tool.name in candidate_tools]
        return await handler(request.override(tools=tools))
