from typing import Annotated, Any

import httpx
from langchain.tools import ToolRuntime
from langchain_core.tools import tool

from ai_service.agent.harness.run.context import AgentRunContext
from ai_service.agent.harness.tools.tool_executor import tool_executor
from shopagent.common.settings import get_settings


def normalized_resource_id(resource_id: str) -> str:
    """
     规范业务资源的ID编号（清洗空格、转大写、替换_）
    :param resource_id:
    :return:
    """
    # 商品ID(PRODUCT-001)  订单ID ORDER_001
    return resource_id.strip().upper().replace("-", "_")


class EcommerceClient:
    """使用当前客户身份访问 Ecommerce Service 接口。"""

    def __init__(self, access_token: str):
        self.access_token = access_token
        self.settings = get_settings()

    async def get_json(
        self, resource_path: str, query_params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """发送只读请求并返回 JSON 响应数据"""

        # 1. 构建请求接口地址
        request_url = f"{self.settings.ecommerce_service_url}/api/v1{resource_path}"

        # 2. 构建请求头
        request_headers = {
            "Authorization": f"Bearer {self.access_token}",
        }

        # 3. 构建客户端
        async with httpx.AsyncClient(
            timeout=self.settings.ecommerce_timeout_seconds, trust_env=False
        ) as http_client:
            # 3.1 发送请求获取数据
            response = await http_client.get(
                request_url, headers=request_headers, params=query_params
            )
            response.raise_for_status()

            # 3.2 返回接口数据（字典对象）
            return response.json()


@tool
async def search_products(
    query: Annotated[
        str,
        "商品名称、类别、规格或用户描述的购买需求；多个关键词用空格分隔，服务端按 OR 匹配",
    ],
    runtime: ToolRuntime[AgentRunContext],
) -> str:
    """
    根据用户需求搜索当前在售商品。
    用户询问某类商品、商品名称，但没有明确商品编号时调用。
    多个关键词（如“蓝牙 降噪 耳机”）请一次传入并用空格分隔，不要逐个关键词多次调用。
    返回匹配商品的名称、类别、价格、库存、状态、描述和规格。
    """

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    # 2. 构建请求参数
    tool_arguments = {"query": query.strip()}

    # 3. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "search_products",
        tool_arguments,
        operator=lambda: ecommerce_client.get_json(
            "/products", query_params=tool_arguments
        ),
    )


@tool
async def get_product(
    product_id: Annotated[
        str, "用户明确提供商品编号或商品搜索结果返回的商品编号，例如 PRODUCT_001"
    ],
    runtime: ToolRuntime[AgentRunContext],
) -> str:
    """
    查询一个商品的名称、价格、实时库存、销售状态、描述和规格。
    用户已经明确商品编号，并询问该商品的详情或库存信息时调用。
    """

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    normalized_product_id = normalized_resource_id(product_id)

    # 2. 构建请求参数
    tool_arguments = {"product_id": normalized_product_id}

    # 3. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "get_product",
        tool_arguments,
        operator=lambda: ecommerce_client.get_json(
            f"/products/{normalized_product_id}"
        ),
    )


@tool
async def list_orders(runtime: ToolRuntime[AgentRunContext]) -> str:
    """
    查询当前用户的订单列表。
    需要了解用户的订单信息时调用。
    需要确认某笔订单最新状态但上下文订单号不明确时也可调用。
    """

    #  ecommerce_client.get_json("/orders")

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    # 2. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "list_orders",
        {},
        operator=lambda: ecommerce_client.get_json("/orders"),
    )


@tool
async def get_order(
    order_id: Annotated[str, "订单编号，例如 ORDER_001"],
    runtime: ToolRuntime[AgentRunContext],
) -> str:
    """
    查询当前用户的一条订单详情。
    需要了解用户某个订单的状态、金额、下单时间或商品信息时调用；订单编号可来自当前消息或上下文。
    """

    # ecommerce_client.get_json(f"/orders/{normalized_order_id}")

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    normalized_order_id = normalized_resource_id(order_id)

    # 2. 构建请求参数
    tool_arguments = {"order_id": normalized_order_id}

    # 3. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "get_order",
        tool_arguments,
        operator=lambda: ecommerce_client.get_json(f"/orders/{normalized_order_id}"),
    )


@tool
async def get_logistics(
    order_id: Annotated[
        str, "用户明确提供订单编号或订单列表返回的订单编号，例如 ORDER_001"
    ],
    runtime: ToolRuntime[AgentRunContext],
) -> str:
    """
    查询一个订单的物流公司、运单号、状态和物流轨迹。
    用户已经明确订单编号，并询问该订单的配送进度或物流信息时调用。
    订单基础信息应使用 get_order 查询
    """
    # ecommerce_client.get_json(f"/orders/{normalized_order_id}/logistics")

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    normalized_order_id = normalized_resource_id(order_id)

    # 2. 构建请求参数
    tool_arguments = {"order_id": normalized_order_id}

    # 3. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "get_logistics",
        tool_arguments,
        operator=lambda: ecommerce_client.get_json(
            f"/orders/{normalized_order_id}/logistics"
        ),
    )


@tool
async def list_after_sales(
    runtime: ToolRuntime[AgentRunContext],
    order_id: Annotated[
        str | None, "可选的订单编号；提供后只查询该订单的售后记录"
    ] = None,
) -> str:
    """
    查询当前用户的售后申请记录。
    用户询问退款、退货或换货申请的处理进度时调用。
    已经明确订单编号时按订单查询，否则返回当前用户的全部售后记录。
    """
    # ecommerce_client.get_json("/after-sales", query_params=query_params)

    # 1. 构建电商服务客户端
    ecommerce_client = EcommerceClient(runtime.context.access_token)

    normalized_order_id = (
        normalized_resource_id(order_id) if order_id is not None else None
    )

    # 2. 构建请求参数
    query_params = (
        {"order_id": normalized_order_id} if normalized_order_id is not None else None
    )

    # 3. 调用工具执行器，返回结果
    return await tool_executor.execute_tool(
        runtime,
        "list_after_sales",
        query_params or {},
        operator=lambda: ecommerce_client.get_json(
            "/after-sales", query_params=query_params
        ),
    )


@tool
async def list_products(
    runtime: ToolRuntime[AgentRunContext],
    category: Annotated[
        str | None, "可选商品类目，例如 数码音频；不确定就留空，返回全部"
    ] = None,
) -> str:
    """
    浏览在售商品目录。
    用户问“还有别的吗 / 有哪些商品 / 推荐一下”，或需要确认某类目的全部商品时调用。
    调一次就能拿到该类目全部商品，不要再用 search_products 逐个关键词试探。
    """
    ecommerce = EcommerceClient(runtime.context.access_token)
    params = {"query": category} if category else None
    return await tool_executor.execute_tool(
        runtime,
        "list_products",
        {"category": category},
        operator=lambda: ecommerce.get_json("/products", query_params=params),
    )
