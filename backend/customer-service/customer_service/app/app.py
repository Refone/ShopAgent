import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from customer_service.app.routers import chat, handoff, realtime
from customer_service.workers.event_worker import EventWorker
from customer_service.workers.turn_worker import TurnWorker
from shopagent.common.settings import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    # 后台 worker 与 web 进程同生共死：随 lifespan 启动，进程退出或 uvicorn
    # 热重载时被取消并回收。仅支持单进程部署，多 uvicorn worker 会重复启动。
    tasks = [
        asyncio.create_task(
            EventWorker().run(settings.event_worker_pull_interval_ms),
            name="event-worker",
        ),
        asyncio.create_task(
            TurnWorker().run(settings.turn_worker_pull_interval_ms),
            name="turn-worker",
        ),
    ]
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(realtime.router)
app.include_router(handoff.router)
