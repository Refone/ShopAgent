import argparse
import asyncio

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine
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


async def reset_cs_database(create_only: bool = False) -> None:
    async with CS_DB_ENGINE.begin() as conn:
        if not create_only:
            print("正在清空数据库...")
            # 直接重建 public schema，避免旧表遗留的外键依赖导致 drop_all 删除顺序出错
            await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
        print("正在创建数据库表...")
        await conn.run_sync(CSOrmBase.metadata.create_all)


async def reset_ai_database(create_only: bool = False) -> None:
    from shopagent.infra.pgsql import AI_DB_ENGINE
    from shopagent.schemas.orm.ai_service import AIOrmBase

    async with AI_DB_ENGINE.begin() as conn:
        if not create_only:
            print("正在清空 AI 数据库...")
            await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
        # 知识库检索依赖 pgvector；DROP SCHEMA 会级联删除扩展，需重新创建
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        print("正在创建 AI 数据库表...")
        await conn.run_sync(AIOrmBase.metadata.create_all)


async def reset_ecommerce_database(create_only: bool = False) -> None:
    from shopagent.infra.pgsql import ECOMMERCE_DB_ENGINE
    from shopagent.schemas.orm.ecommerce_service import ECOrmBase

    async with ECOMMERCE_DB_ENGINE.begin() as conn:
        if not create_only:
            print("正在清空 ecommerce 数据库...")
            await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
        print("正在创建 ecommerce 数据库表...")
        await conn.run_sync(ECOrmBase.metadata.create_all)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="重置项目中所有数据库")
    parser.add_argument("-y", "--yes", action="store_true", help="跳过确认提示")
    parser.add_argument(
        "--create-only",
        action="store_true",
        help="只创建/更新数据表，不清空现有数据（部署时使用）",
    )
    args = parser.parse_args()

    if args.create_only:
        asyncio.run(ensure_databases())
        asyncio.run(reset_cs_database(create_only=True))
        asyncio.run(reset_ai_database(create_only=True))
        asyncio.run(reset_ecommerce_database(create_only=True))
        print("数据库表创建/更新完成")
    elif not args.yes and input("确认重置数据库吗？(y/N): ").strip().lower() not in {
        "y",
        "yes",
    }:
        print("已取消数据库重置")
    else:
        asyncio.run(ensure_databases())
        asyncio.run(reset_cs_database())
        print("customer_service 数据库重置完成")
        asyncio.run(reset_ai_database())
        print("ai_service 数据库重置完成")
        asyncio.run(reset_ecommerce_database())
        print("ecommerce 数据库重置完成")
