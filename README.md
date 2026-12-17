# ShopAgent

<p align="center">
  <b>前端</b><br>
  <img alt="Vue 3" src="https://img.shields.io/badge/Vue_3-4FC08D?style=for-the-badge&amp;logo=vuedotjs&amp;logoColor=white">
  <img alt="Vite" src="https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&amp;logo=vite&amp;logoColor=white">
  <img alt="JavaScript" src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&amp;logo=javascript&amp;logoColor=black">
</p>

<p align="center">
  <b>后端</b><br>
  <img alt="Python 3.12" src="https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&amp;logo=python&amp;logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&amp;logo=fastapi&amp;logoColor=white">
  <img alt="Uvicorn" src="https://img.shields.io/badge/Uvicorn-2C2C2C?style=for-the-badge">
  <img alt="SQLAlchemy" src="https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge&amp;logo=sqlalchemy&amp;logoColor=white">
  <img alt="Pydantic" src="https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&amp;logo=pydantic&amp;logoColor=white">
  <img alt="PyJWT" src="https://img.shields.io/badge/PyJWT-000000?style=for-the-badge&amp;logo=jsonwebtokens&amp;logoColor=white">
</p>

<p align="center">
  <b>AI</b><br>
  <img alt="LangChain" src="https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&amp;logo=langchain&amp;logoColor=white">
  <img alt="DeepSeek" src="https://img.shields.io/badge/DeepSeek-4D6BFE?style=for-the-badge&amp;logo=deepseek&amp;logoColor=white">
  <img alt="Jev" src="https://img.shields.io/badge/Jev-7C3AED?style=for-the-badge">
  <img alt="TypeSafe SDK" src="https://img.shields.io/badge/TypeSafe_SDK-0F172A?style=for-the-badge">
</p>

<p align="center">
  <b>数据与存储</b><br>
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&amp;logo=postgresql&amp;logoColor=white">
  <img alt="pgvector" src="https://img.shields.io/badge/pgvector-336791?style=for-the-badge">
  <img alt="Redis" src="https://img.shields.io/badge/Redis-FF4438?style=for-the-badge&amp;logo=redis&amp;logoColor=white">
</p>

<p align="center">
  <b>工程与部署</b><br>
  <img alt="Docker" src="https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&amp;logo=docker&amp;logoColor=white">
  <img alt="uv" src="https://img.shields.io/badge/uv-DE5FE9?style=for-the-badge&amp;logo=uv&amp;logoColor=white">
  <img alt="Node.js" src="https://img.shields.io/badge/Node.js-5FA04E?style=for-the-badge&amp;logo=nodedotjs&amp;logoColor=white">
  <img alt="npm" src="https://img.shields.io/badge/npm-CB3837?style=for-the-badge&amp;logo=npm&amp;logoColor=white">
  <img alt="Ruff" src="https://img.shields.io/badge/Ruff-D7FF64?style=for-the-badge&amp;logo=ruff&amp;logoColor=black">
  <img alt="Prettier" src="https://img.shields.io/badge/Prettier-F7B93E?style=for-the-badge&amp;logo=prettier&amp;logoColor=black">
  <img alt="pytest" src="https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&amp;logo=pytest&amp;logoColor=white">
  <img alt="GitHub Actions" src="https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&amp;logo=githubactions&amp;logoColor=white">
</p>

能够调用工具，真实访问业务数据，回答与解决用户问题的电商会话智能助手。

1. 🧠 **电商智能体**。

   > 电商私聊会话中引入智能体，通过工具调用查询真实业务数据。基于真实系统数据，回答或处理用户问题。

2. ⚡️ **快思考 / 慢思考**。

   > 引入 Jev 模型，用于意图识别、渐进式披露、校验 AI 输出正确性。高效给出选择题、判断题答案。

3. 📒 **审计系统**。

   > 数据库记录 LLM 调用中的关键信息，管理员页面可方便查看 Token 消耗及调用细节。

4. 👤 **Human In the Loop**。

   > Agent 仅有只读权限，若遇修改请求，则会在回答中插入链接卡片，跳转对应页面让人类亲自点击确认按钮。

## 应用截图

|                                                     商城                                                      |                                                     AI 客服：澄清订单                                                     |                                                     AI 客服：转人工                                                     |                                                       历史会话                                                       |
| :-----------------------------------------------------------------------------------------------------------: | :-----------------------------------------------------------------------------------------------------------------------: | :---------------------------------------------------------------------------------------------------------------------: | :------------------------------------------------------------------------------------------------------------------: |
| <img src="https://refone.github.io/shopagent-github-page/images/readme/user_shop.png" width="200" alt="商城"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/user_ask_1.png" width="200" alt="AI 客服澄清订单"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/user_ask_2.png" width="200" alt="AI 客服转人工"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/user_history.png" width="200" alt="历史会话"> |

|                                                     我的订单                                                      |                                                       订单详情                                                       |                                                       人工工作台                                                        |                                                   监控指标                                                    |
| :---------------------------------------------------------------------------------------------------------------: | :------------------------------------------------------------------------------------------------------------------: | :---------------------------------------------------------------------------------------------------------------------: | :-----------------------------------------------------------------------------------------------------------: |
| <img src="https://refone.github.io/shopagent-github-page/images/readme/user_mine.png" width="200" alt="我的订单"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/order_detail.png" width="200" alt="订单详情"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/staff_handoff.png" width="200" alt="人工工作台"> | <img src="https://refone.github.io/shopagent-github-page/images/readme/admin.png" width="200" alt="监控指标"> |

## 架构总览

<div align="center">

<a href="https://refone.github.io/shopagent-github-page/">
  <img src="https://img.shields.io/badge/🔍_查看数据流动展示-→-blue?style=for-the-badge" alt="查看数据流动展示">
</a>

<img src="assets/archify/shopagent-architecture.svg" alt="架构总览" width="100%">

<br>

</div>

> 📌 Turn Worker 与 Event Worker 是 customer-service 进程内的后台任务（由 FastAPI lifespan 启动），独立轮询数据库，且不直接接收前端请求。

> 📌 Turn Worker 直接调用 AI Service，Event Worker 向 Redis 发布事件；对 Ecommerce 的访问由 AI Service 完成。

## 项目结构

```text
ShopAgent
├── backend
│   ├── ai-service          # AI 相关服务
│   ├── customer-service    # 客户相关服务
│   ├── ecommerce-service   # 电商中台服务
│   └── packages
│       └── shopagent       # 后端共享库
├── frontend
│   ├── user-frontend       # 用户前端
│   └── admin-frontend      # 管理员前端
├── assets                  # 应用截图
├── docker                  # 镜像与编排文件
│   ├── compose.app.yml     # 应用侧服务编排
│   ├── compose.infra.yml   # 基础设施编排
│   └── *.Dockerfile        # 组件镜像
├── test                    # 端到端测试
└── deploy.py               # 一键部署脚本
```

- User Frontend：面向普通用户，提供商城、订单和客服功能；端口：`18100`

- Admin Frontend：面向人工客服和管理员，提供人工工作台、知识管理和 AI 观测；端口：`18101`

- Customer Service：管理会话、消息、AI 调度、人工工单和实时通知；端口：`18000`

- Ecommerce Service：管理商品、订单、物流和售后业务数据；端口：`18001`

- AI Service：负责问题理解、业务查询、知识库读取、回复生成和可靠性检查；端口：`18002`

## 配置与端口

所有服务的地址和端口统一来自仓库根目录的 `.env`。首次使用先从模板创建：

```shell
cp .env.example .env
```

各端口的默认值与用途如下（修改 `.env` 后需要重启对应服务）：

| 服务              | 配置项                                              | 默认值                |
| ----------------- | --------------------------------------------------- | --------------------- |
| User Frontend     | `USER_FRONTEND_HOST` / `USER_FRONTEND_PORT`         | `127.0.0.1` / `18100` |
| Admin Frontend    | `ADMIN_FRONTEND_HOST` / `ADMIN_FRONTEND_PORT`       | `127.0.0.1` / `18101` |
| Customer Service  | `CUSTOMER_SERVICE_HOST` / `CUSTOMER_SERVICE_PORT`   | `127.0.0.1` / `18000` |
| Ecommerce Service | `ECOMMERCE_SERVICE_HOST` / `ECOMMERCE_SERVICE_PORT` | `127.0.0.1` / `18001` |
| AI Service        | `AI_SERVICE_HOST` / `AI_SERVICE_PORT`               | `127.0.0.1` / `18002` |
| PostgreSQL        | `POSTGRES_HOST` / `POSTGRES_PORT`                   | `127.0.0.1` / `18200` |
| Redis             | `REDIS_PORT`（宿主机映射端口）                      | `18201`               |

前端 Vite 的开发服务器和预览服务器都读取 `USER_FRONTEND_*` / `ADMIN_FRONTEND_*`；后端 CORS 白名单由这两组前端地址自动派生，不再单独配置 `CORS_ORIGINS`。修改 `.env` 后需要重启对应服务；后端地址变化后前端需要重新构建，因为服务 URL 会在构建时写入产物。当前端 HOST 绑定 `0.0.0.0` 时，CORS 默认仍放行 `127.0.0.1` 和 `localhost` 的本机访问。

开发服务器和部署预览共用同一个端口，执行部署前需要先停止对应的 `npm run dev`。

## 接口文档

三个 FastAPI 服务经 nginx 反代到同一地址的不同子路径，Swagger UI 地址如下（`<服务器地址>` 替换为实际部署域名或 IP；使用 HTTPS 时同步替换协议）：

| 服务              | Swagger UI                                         |
| ----------------- | -------------------------------------------------- |
| Customer Service  | `http://<服务器地址>/shopagent/api/customer/docs`  |
| Ecommerce Service | `http://<服务器地址>/shopagent/api/ecommerce/docs` |
| AI Service        | `http://<服务器地址>/shopagent/api/ai/docs`        |

服务启动时通过 uvicorn `--root-path` 注入子路径前缀，Swagger 会从对应的 `/shopagent/api/<service>/openapi.json` 加载接口定义，`Try it out` 请求也会带上前缀。

## 一键部署

部署前请确保 `.env` 已正确配置，尤其是各服务的主机和端口。

前置环境要求：

- Docker（含 Compose v2）。
- uv
- Node.js 18+ 和 npm。

### TUI 交互式部署

```shell
python deploy.py          # 交互式菜单
```

<img src="https://github.com/Refone/ShopAgent/releases/download/static-assets/deploy-tui-showcase.gif" alt="TUI 交互式部署示意图" />

### CLI 命令行式部署

```shell
python deploy.py deploy   # 构建并启动全部服务
python deploy.py status   # 查看服务状态
python deploy.py undeploy # 停止服务，保留数据卷

python deploy.py reset-db # 重置数据库
```

## 开发部署

### 1. 数据库连接

```shell
docker compose --env-file .env -f docker/compose.infra.yml up -d postgres redis
```

三个业务库位于同一个 PostgreSQL 实例，默认宿主机映射端口是 `18200`（来自 `.env` 的 `POSTGRES_PORT`）。

| 参数     | 值                                          |
| -------- | ------------------------------------------- |
| Host     | `127.0.0.1`（`POSTGRES_HOST`）              |
| Port     | `18200`（`POSTGRES_PORT`）                  |
| User     | `customer_service`（`POSTGRES_USER`）       |
| Password | `.env` 中的 `POSTGRES_PASSWORD`             |
| Database | `customer_service / ecommerce / ai_service` |

| 数据库             | 归属服务          | 主要数据                           |
| ------------------ | ----------------- | ---------------------------------- |
| `customer_service` | customer-service  | 会话、消息、轮次、实时事件、转人工 |
| `ecommerce`        | ecommerce-service | 用户、商品、订单、物流、售后       |
| `ai_service`       | ai-service        | 知识库切片、Agent 调用审计         |

```text
postgresql://customer_service:<password>@127.0.0.1:18200/customer_service
postgresql://customer_service:<password>@127.0.0.1:18200/ecommerce
postgresql://customer_service:<password>@127.0.0.1:18200/ai_service
```

### 2. Backends

三个后端服务：

```shell
cd backend
uv run python -m ecommerce_service.main   # 18001
```

```shell
cd backend
uv run python -m ai_service.main          # 18002
```

```shell
cd backend
uv run python -m customer_service.main    # 18000
# 随 FastAPI lifespan 自动拉起 TurnWorker 和 EventWorker
```

### 3. Frontends

两个前端应用：

```shell
cd frontend/user-frontend
npm install
npm run dev
```

```shell
cd frontend/admin-frontend
npm install
npm run dev
```

### 4. 本地访问地址

| 组件              | 地址                                      |
| ----------------- | ----------------------------------------- |
| User Frontend     | `http://127.0.0.1:18100`                  |
| Admin Frontend    | `http://127.0.0.1:18101`                  |
| Customer Service  | `http://127.0.0.1:18000`，Swagger `/docs` |
| Ecommerce Service | `http://127.0.0.1:18001`，Swagger `/docs` |
| AI Service        | `http://127.0.0.1:18002`，Swagger `/docs` |
