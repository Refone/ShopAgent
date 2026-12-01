from fastapi import APIRouter

from ai_service.app.dependencies import AdminDep, AdminServiceDep

router = APIRouter(prefix="/api/v1", tags=["AI 指标路由"])


@router.get("/admin/metrics")
async def get_admin_metrics(
    admin_service: AdminServiceDep,
    _: AdminDep,
) -> dict:
    """返回管理员观测面板使用的 AI Run 汇总指标。"""
    return await admin_service.get_metrics()


@router.get("/runs")
async def list_runs(
    admin_service: AdminServiceDep,
    _: AdminDep,
    limit: int = 50,
) -> list[dict]:
    """返回最近的 AI Run"""
    return await admin_service.list_runs(limit)


@router.get("/runs/{run_id}")
async def get_run(
    run_id: str,
    admin_service: AdminServiceDep,
    _: AdminDep,
) -> dict:
    """返回一个 AI Run 及其工具调用记录"""
    return await admin_service.get_run(run_id)
