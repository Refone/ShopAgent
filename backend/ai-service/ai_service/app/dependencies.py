from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from ai_service.app.services.admin import AdminService
from shopagent.infra.auth import CurrentUser, require_roles
from shopagent.infra.pgsql import get_ai_db_session
from shopagent.schemas.enums import UserRole

DBSessionDep = Annotated[AsyncSession, Depends(get_ai_db_session)]


def get_admin_service(session: DBSessionDep):
    return AdminService(session)


AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]

AdminDep = Annotated[CurrentUser, Depends(require_roles(UserRole.ADMIN))]
