"""AI Service 本地开发入口。

生产部署由 Docker（docker/ai-service.Dockerfile +
docker/compose.app.yml）承担，见 deploy.py。
手动运行时先 `uv sync --dev` 再 `python -m ai_service.main`。
"""

if __name__ == "__main__":
    import os

    os.environ.setdefault("APP_NAME", "ai-service")

    import uvicorn

    from shopagent.common.settings import get_settings

    settings = get_settings()
    uvicorn.run(
        app="ai_service.app.app:app",
        host=settings.ai_service_host,
        port=settings.ai_service_port,
        reload=True,
    )
