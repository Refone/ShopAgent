from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from ai_service.agent.agent import create_ai_agent
from ai_service.app.routers import admin, health, run
from shopagent.common.settings import get_settings

_settings = get_settings()


def lifespan(app: FastAPI):
    app.state.agent = create_ai_agent()
    yield


app = FastAPI(title="AI Service", version="0.1.0", lifespan=lifespan)

app.include_router(health.router)
app.include_router(run.router)
app.include_router(admin.router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
