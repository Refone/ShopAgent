"""Deterministic AI service stub for the e2e realtime chain test."""

from fastapi import FastAPI

from shopagent.schemas.api.ai_service import AgentRunRequest, AgentRunResponse
from shopagent.schemas.enums import ReplyType

app = FastAPI(title="Stub AI Service")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/internal/v1/agent/runs", response_model=AgentRunResponse)
async def start_run(payload: AgentRunRequest) -> AgentRunResponse:
    text = payload.messages[-1].content.get("text", "")
    return AgentRunResponse(
        revision=payload.turn_revision,
        reply_type=ReplyType.ANSWER,
        reply_text=f"Get your question: {text}",
    )
