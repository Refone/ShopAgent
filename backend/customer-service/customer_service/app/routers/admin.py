from typing import Annotated

from fastapi import APIRouter, Depends

from customer_service.app.dependencies import DBSessionDep
from customer_service.app.services.admin import AdminService
from shopagent.infra.auth import CurrentUser, require_roles
from shopagent.schemas.enums import UserRole

router = APIRouter(prefix="/api/v1", tags=["管理员路由接口"])


@router.get("/admin/metrics", description="获取指标")
async def get_metrics_endpoint(
    db_session: DBSessionDep,
    _: Annotated[CurrentUser, Depends(require_roles(UserRole.ADMIN))],
):
    admin_service = AdminService(db_session)
    return await admin_service.get_metrics()
