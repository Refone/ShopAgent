from functools import lru_cache

import redis.asyncio as redis

from customer_service.common.settings import get_settings


@lru_cache
def get_redis_client() -> redis.Redis:
    settings = get_settings()
    return redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        decode_responses=True,  # False: 原始字节串; True: 自动解码为字符串
    )


REDIS_CLIENT = get_redis_client()

if __name__ == "__main__":
    import asyncio

    async def test_redis():
        pong = await REDIS_CLIENT.ping()
        print(f"Redis ping response: {pong}")

    asyncio.run(test_redis())
