import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends

from shopagent.infra.auth import CurrentUser, get_current_user
from shopagent.infra.logger import LOG
from shopagent.infra.redis_client import REDIS_CLIENT
from shopagent.scripts.init_db import (
    reset_ai_database,
    reset_cs_database,
    reset_ecommerce_database,
)
from shopagent.scripts.seed_ecommerce import seed_ecommerce

router = APIRouter(prefix="/api/v1", tags=["系统维护接口"])

# 轻量重置期间串行执行，避免两个请求同时 DROP SCHEMA 互相干扰。
_reset_lock = asyncio.Lock()


@router.post("/system/reset", description="轻量重置演示数据")
async def reset_system(_: Annotated[CurrentUser, Depends(get_current_user)]):
    """重建三库 public schema、重灌 ecommerce 演示数据并清空 Redis。"""
    async with _reset_lock:
        LOG.info("demo reset started")
        # 保留数据库本身，仅重建 public schema（等价于 deploy.py reset-demo）。
        await reset_cs_database(schema_only=True)
        await reset_ai_database(schema_only=True)
        await reset_ecommerce_database(schema_only=True)
        # ecommerce 演示数据使用同步脚本，放入线程池避免阻塞事件循环。
        await asyncio.to_thread(seed_ecommerce)
        # 清空 Redis 里的实时事件与订阅状态。
        await REDIS_CLIENT.flushall()
        LOG.info("demo reset finished")
    return {"ok": True, "message": "系统已重置，演示数据已恢复"}
