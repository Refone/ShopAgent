from fastapi import FastAPI

from ai_service.agent.agent import create_ai_agent
from ai_service.app.routers import health, run


def lifespan(app: FastAPI):
    app.state.agent = create_ai_agent()
    yield


app = FastAPI(title="AI Service", version="0.1.0", lifespan=lifespan)

app.include_router(health.router)
app.include_router(run.router)
