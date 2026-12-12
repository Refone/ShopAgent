# ShopAgent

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
├── docker                  # 镜像与基础设施编排
├── test                    # 端到端测试
├── compose.app.yml         # 应用侧服务编排
└── deploy.py               # 一键部署脚本
```

- User Frontend：面向普通用户，提供商城、订单和客服功能；端口：`18100`

- Admin Frontend：面向人工客服和管理员，提供人工工作台、知识管理和 AI 观测；端口：`18101`

- Customer Service：管理会话、消息、AI 调度、人工工单和实时通知；端口：`18000`

- Ecommerce Service：管理商品、订单、物流和售后业务数据；端口：`18001`

- AI Service：负责问题理解、业务查询、知识库读取、回复生成和可靠性检查；端口：`18002`

## 架构总览

```mermaid
flowchart TB
    subgraph actors [系统参与者]
        Customer[普通用户]
        Agent[人工客服]
        Admin[系统管理员]
    end

    subgraph frontend [前端应用]
        UserFrontend["User Frontend"]
        AdminFrontend["Admin Frontend"]
    end

    subgraph backend [后端服务]
        CustomerService["Customer Service"]
        EcommerceService["Ecommerce Service"]
        AiService["AI Service"]
    end

    subgraph workers [Customer Service 进程内后台 worker]
        TurnWorker[Turn Worker]
        EventWorker[Event Worker]
    end

    subgraph infrastructure [基础设施]
        CustomerDb[(Customer PostgreSQL)]
        EcommerceDb[(Ecommerce PostgreSQL)]
        AiDb[("AI PostgreSQL")]
        Redis[(Redis Pub/Sub)]
        LlmApi[LLM API]
    end

    Customer --> UserFrontend
    Agent --> AdminFrontend
    Admin --> AdminFrontend

    UserFrontend --> CustomerService
    UserFrontend --> EcommerceService

    AdminFrontend --> CustomerService
    AdminFrontend --> EcommerceService
    AdminFrontend --> AiService

    AiService -->|"只读 REST + 用户 JWT"| EcommerceService

    CustomerService --> CustomerDb
    CustomerService -->|"订阅"| Redis
    EcommerceService --> EcommerceDb
    AiService --> AiDb
    AiService --> LlmApi

    TurnWorker -.->|"轮询 / 写回"| CustomerDb
    TurnWorker --> AiService
    EventWorker -.->|"轮询 / 写回"| CustomerDb
    EventWorker -->|"发布事件"| Redis
```

Turn Worker 与 Event Worker 是 customer-service 进程内的后台任务（由 FastAPI lifespan 启动），独立轮询且不直接接收前端请求。Turn Worker 直接调用 AI Service，Event Worker 向 Redis 发布事件；对 Ecommerce 的访问由 AI Service 完成。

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

## 一键部署

需要本机已安装 Docker（含 Compose v2）、uv、Node.js 18+ 和 npm。

```shell
python deploy.py          # 交互式菜单
python deploy.py deploy   # 构建并启动全部服务
python deploy.py status   # 查看服务状态
python deploy.py undeploy # 停止服务，保留数据卷
```

重置数据库使用 `python deploy.py reset-db`。
