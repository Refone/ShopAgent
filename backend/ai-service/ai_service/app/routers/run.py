from fastapi import APIRouter, Request

from ai_service.agent.harness.run.agent_executor import AgentExecutor
from ai_service.agent.harness.run.parser import build_result, fallback_handoff_result
from ai_service.app.dependencies import DBSessionDep
from shopagent.infra.logger import LOG
from shopagent.schemas.api.ai_service import AgentRunRequest, AgentRunResponse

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
    LOG.info(f"Agent run request from User:{payload.user_id}")

    agent_executor = AgentExecutor(db_session=db_session, agent=request.app.state.agent)

    try:
        agent_result = await agent_executor.start_run(payload=payload)

        return build_result(
            revision=payload.turn_revision,
            agent_result=agent_result,
        )
    except Exception as e:  # noqa
        # 如果 Agent 执行失败，返回人工接手的结果
        LOG.error(f"Agent run failed: {e}")
        return fallback_handoff_result(revision=payload.turn_revision)
