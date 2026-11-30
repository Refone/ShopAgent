from collections.abc import AsyncGenerator, Generator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import Session, sessionmaker

from shopagent.common.settings import get_settings

CS_DB_ENGINE: AsyncEngine = create_async_engine(
    get_settings().customer_database_url,
    echo=False,
)

cs_db_session_factory = async_sessionmaker(
    CS_DB_ENGINE,
    expire_on_commit=False,
)

AI_DB_ENGINE: AsyncEngine = create_async_engine(
    get_settings().ai_database_url,
    echo=False,
)

ai_db_session_factory = async_sessionmaker(
    AI_DB_ENGINE,
    expire_on_commit=False,
)

ECOMMERCE_DB_ENGINE: AsyncEngine = create_async_engine(
    get_settings().ecommerce_database_url,
    echo=False,
)

ecommerce_db_session_factory = async_sessionmaker(
    ECOMMERCE_DB_ENGINE,
    expire_on_commit=False,
)

# ecommerce-service 是同步服务，仍使用同步 engine / session。
ECOMMERCE_SYNC_DB_ENGINE = create_engine(
    get_settings().ecommerce_database_url,
    pool_pre_ping=True,
)

ecommerce_sync_db_session_factory = sessionmaker(
    ECOMMERCE_SYNC_DB_ENGINE,
    expire_on_commit=False,
)


async def get_cs_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with cs_db_session_factory() as session:
        yield session


async def get_ai_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with ai_db_session_factory() as session:
        yield session


async def get_ecommerce_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with ecommerce_db_session_factory() as session:
        yield session


def get_ecommerce_sync_db_session() -> Generator[Session, None, None]:
    with ecommerce_sync_db_session_factory() as session:
        yield session
