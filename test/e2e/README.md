# e2e 测试

守护实时链路：发消息 → 建会话/轮次 → turn worker → ai-service → 回复落库 +
通知记录 → event worker → Redis → `/api/v1/realtime` ws 推送。

## 手动运行

```bash
# 1. 启动整条链路（customer-service / ai-service / turn-worker / event-worker / Redis / PostgreSQL）
python3 deploy.py deploy

# 2. 安装依赖（backend 是 uv workspace）
cd backend && uv sync --dev

# 3. 运行（自动读取仓库根 .env 的服务端口）
.venv/bin/pytest ../test/e2e -v
```
