from fastapi import APIRouter, Request

from ai_service.agent.harness.run.agent_executor import AgentExecutor
from ai_service.app.dependencies import DBSessionDep
from shopagent.infra.logger import LOG
from shopagent.schemas.api.ai_service import AgentRunRequest, AgentRunResponse
from shopagent.schemas.enums import ReplyType

router = APIRouter(tags=["Ai Service 运行路由"])


@router.post(
    "/internal/v1/agent/runs",
    response_model=AgentRunResponse,
)
async def start_run_endpoint(
    request: Request,
    db_session: DBSessionDep,
    payload: AgentRunRequest,
) -> AgentRunResponse:
    LOG.info(
        f"Agent run request: conversation_id={payload.conversation_id} "
        f"turn_id={payload.turn_id} revision={payload.turn_revision}"
    )

    agent_executor = AgentExecutor(db_session=db_session, agent=request.app.state.agent)

    agent_result = await agent_executor.start_run(payload=payload)

    return AgentRunResponse(
        status="success",
        revision=payload.turn_revision,
        reply_type=ReplyType.ANSWER,
        reply_text=agent_result["messages"][-1]["content"],
    )
