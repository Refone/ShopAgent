from typesafe_sdk import AsyncTypeSafeClient, RetryPolicy

from shopagent.common.settings import get_settings


def create_jev_client() -> AsyncTypeSafeClient:
    """Create an async Jev client. Use it with `async with` so the HTTP client is closed."""
    settings = get_settings()

    # SDK 会自行拼接 /v1/systemone，这里兼容 .env 中带 /v1 后缀的写法
    base_url = settings.jevmodel_base_url.rstrip("/").removesuffix("/v1")

    return AsyncTypeSafeClient(
        api_key=settings.jevmodel_api_key,
        base_url=base_url,
        model=settings.jev_model,
        timeout=settings.jev_timeout_seconds,
        # Jev 只是辅助判断，失败时由调用方降级，不在这里重试拖慢 Agent
        retry=RetryPolicy(max_retries=0),
    )


if __name__ == "__main__":
    import asyncio

    from typesafe_sdk import Noul

    async def main() -> None:
        async with create_jev_client() as client:
            response = await client.system_one(
                state="我的订单怎么还没发货？",
                questions={
                    "is_order": Noul(instructions="用户是否在询问订单相关问题？")
                },
            )
            print(response)

    asyncio.run(main())
