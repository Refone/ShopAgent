from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from shopagent.infra.pgsql import get_ai_db_session

DBSessionDep = Annotated[AsyncSession, Depends(get_ai_db_session)]
