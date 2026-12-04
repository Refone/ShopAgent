import argparse
import asyncio

from sqlalchemy import MetaData, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from shopagent.common.settings import get_settings
from shopagent.infra.pgsql import CS_DB_ENGINE
from shopagent.schemas.orm.customer_service import CSOrmBase


async def ensure_databases() -> None:
    """Create the service databases when they do not exist yet.

    Database creation must run outside a transaction, so connect to the
    maintenance ``postgres`` database with AUTOCOMMIT and create only the
    missing databases.
    """

    settings = get_settings()
    database_names = (
        settings.customer_service_db,
        settings.ai_service_db,
        settings.ecommerce_service_db,
    )

    admin_url = make_url(settings.customer_database_url).set(database="postgres")
    engine = create_async_engine(
        admin_url,
        isolation_level="AUTOCOMMIT",
        poolclass=NullPool,
    )
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT datname FROM pg_database"))
            existing = set(result.scalars())
            for name in database_names:
                if name in existing:
                    continue
                quoted_name = name.replace('"', '""')
                print(f"正在创建数据库 {name}...")
                await conn.execute(text(f'CREATE DATABASE "{quoted_name}"'))
    finally:
        await engine.dispose()


async def recreate_database(database_url: str) -> None:
    """Drop one database and create it again, deleting every object inside.

    ``DROP DATABASE`` must run on the maintenance ``postgres`` database outside
    a transaction; ``WITH (FORCE)`` terminates the remaining sessions so
    leftover workers cannot block the reset.
    """

    url = make_url(database_url)
    database_name = url.database
    if not database_name:
        raise RuntimeError(f"数据库 URL 缺少数据库名：{url}")

    engine = create_async_engine(
        url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
        poolclass=NullPool,
    )
    quoted_name = database_name.replace('"', '""')
    try:
        async with engine.connect() as conn:
            print(f"正在删除数据库 {database_name}...")
            await conn.execute(
                text(f'DROP DATABASE IF EXISTS "{quoted_name}" WITH (FORCE)')
            )
            print(f"正在创建数据库 {database_name}...")
            await conn.execute(text(f'CREATE DATABASE "{quoted_name}"'))
    finally:
        await engine.dispose()


async def create_tables(engine: AsyncEngine, metadata: MetaData) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)


async def recreate_schema(engine: AsyncEngine, database_name: str) -> None:
    """Drop and recreate the public schema of one database.

    Lightweight reset: the database itself and its other schemas are kept.
    """

    async with engine.begin() as conn:
        print(f"正在清空 {database_name} 的 public schema...")
        # 直接重建 public schema，避免旧表遗留的外键依赖导致 drop_all 删除顺序出错
        await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
        await conn.execute(text("CREATE SCHEMA public"))


async def reset_cs_database(schema_only: bool = False) -> None:
    if schema_only:
        await recreate_schema(CS_DB_ENGINE, "customer_service")
    else:
        await recreate_database(get_settings().customer_database_url)
    print("正在创建 customer_service 数据库表...")
    await create_tables(CS_DB_ENGINE, CSOrmBase.metadata)


async def reset_ai_database(schema_only: bool = False) -> None:
    from shopagent.infra.pgsql import AI_DB_ENGINE
    from shopagent.schemas.orm.ai_service import AIOrmBase

    if schema_only:
        await recreate_schema(AI_DB_ENGINE, "ai_service")
    else:
        await recreate_database(get_settings().ai_database_url)
    # 知识库检索依赖 pgvector；DROP SCHEMA 会级联删除扩展，需重新创建
    async with AI_DB_ENGINE.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    print("正在创建 ai_service 数据库表...")
    await create_tables(AI_DB_ENGINE, AIOrmBase.metadata)


async def reset_ecommerce_database(schema_only: bool = False) -> None:
    from shopagent.infra.pgsql import ECOMMERCE_DB_ENGINE
    from shopagent.schemas.orm.ecommerce_service import ECOrmBase

    if schema_only:
        await recreate_schema(ECOMMERCE_DB_ENGINE, "ecommerce")
    else:
        await recreate_database(get_settings().ecommerce_database_url)
    print("正在创建 ecommerce 数据库表...")
    await create_tables(ECOMMERCE_DB_ENGINE, ECOrmBase.metadata)


async def create_only_schema() -> None:
    """Create missing databases and tables without deleting any data."""

    await ensure_databases()
    print("正在创建 customer_service 数据库表...")
    await create_tables(CS_DB_ENGINE, CSOrmBase.metadata)

    from shopagent.infra.pgsql import AI_DB_ENGINE
    from shopagent.schemas.orm.ai_service import AIOrmBase

    async with AI_DB_ENGINE.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    print("正在创建 ai_service 数据库表...")
    await create_tables(AI_DB_ENGINE, AIOrmBase.metadata)

    from shopagent.infra.pgsql import ECOMMERCE_DB_ENGINE
    from shopagent.schemas.orm.ecommerce_service import ECOrmBase

    print("正在创建 ecommerce 数据库表...")
    await create_tables(ECOMMERCE_DB_ENGINE, ECOrmBase.metadata)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重置项目中所有数据库")
    parser.add_argument("-y", "--yes", action="store_true", help="跳过确认提示")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--create-only",
        action="store_true",
        help="只创建/更新数据表，不清空现有数据（部署时使用）",
    )
    group.add_argument(
        "--schema-only",
        action="store_true",
        help="只重建 public schema，保留数据库本身与其它 schema",
    )
    args = parser.parse_args()

    if args.create_only:
        asyncio.run(create_only_schema())
        print("数据库表创建/更新完成")
    elif not args.yes and input("确认重置数据库吗？(y/N): ").strip().lower() not in {
        "y",
        "yes",
    }:
        print("已取消数据库重置")
    else:
        asyncio.run(reset_cs_database(schema_only=args.schema_only))
        print("customer_service 数据库重置完成")
        asyncio.run(reset_ai_database(schema_only=args.schema_only))
        print("ai_service 数据库重置完成")
        asyncio.run(reset_ecommerce_database(schema_only=args.schema_only))
        print("ecommerce 数据库重置完成")
