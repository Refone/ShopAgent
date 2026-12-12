"""Customer Service 本地开发入口。

生产部署由 Docker（docker/customer-service.Dockerfile +
docker/compose.app.yml）承担，见 deploy.py。
手动运行时先 `uv sync --dev` 再 `python -m customer_service.main`。
"""

if __name__ == "__main__":
    import os

    os.environ.setdefault("APP_NAME", "customer-service")

    import uvicorn

    from shopagent.common.settings import get_settings

    settings = get_settings()
    uvicorn.run(
        app="customer_service.app.app:app",
        host=settings.customer_service_host,
        port=settings.customer_service_port,
        reload=True,
    )
