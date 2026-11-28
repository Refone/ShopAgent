# Redis 消息队列最小演示

## 运行

依赖：Docker、Python ≥3.12、[uv](https://docs.astral.sh/uv/)。

```bash
cd tech-demo/redis

# 1. 启动 Redis
docker compose up -d

# 2. 安装依赖
uv sync

# 3. 同时拉起两个后端：8001 生产者、8002 消费者；Ctrl+C 一起退出
uv run python main.py
```

- A 页 <http://127.0.0.1:8001>，B 页 <http://127.0.0.1:8002>
- 点 A 的红/蓝 👍，B 的红/蓝计数各自加一；刷新 B 页归零
- 结束：`docker compose down`

## 关键代码

### 1. 前端（A.html）

```js
// 建立到 serverA 的 WebSocket 长连接：页面由 serverA 托管，直接复用当前 host
const ws = new WebSocket(`ws://${location.host}/ws`);

// 连接建立后才能点赞
ws.onopen = () => buttons.forEach((button) => (button.disabled = false));

// 点击 = 生产一条点赞事件：color 取 "red" / "blue"，决定事件走哪个通道。
// 只发送、不计数、不知道消费结果 —— 纯事件生产者
buttons.forEach((button) => {
  button.onclick = () => {
    if (ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ color: button.dataset.color }));
    }
  };
});
```

### 2. Server A（server_a.py）

```python
# 通道表：一种颜色一条通道（通道即主题），必须与 server_b.py 一致
CHANNELS = {"red": "demo:like:red", "blue": "demo:like:blue"}


@app.websocket("/ws")
async def ws_like(websocket: WebSocket) -> None:
    await websocket.accept()  # 握手：建立 WebSocket 连接
    try:
        while True:  # 一条连接反复收消息，直到页面关闭
            data = await websocket.receive_json()  # 阻塞读一条 JSON
            color = data["color"]  # "red" 或 "blue"
            # publish(通道, 消息)："like" 是消息内容（事件数据），demo 里只表示
            # “一次点赞”；消费者按通道计数，不读内容
            await r.publish(CHANNELS[color], "like")
            # 不回执、不计数：纯生产者，+1 与总数都在 B 侧
    except WebSocketDisconnect:
        pass  # 页面关闭，正常结束这条连接
```

### 3. B 前端（B.html）

```js
// 建立到 serverB 的 WebSocket 长连接
const ws = new WebSocket(`ws://${location.host}/ws`);

// 收到服务端推来的最新计数，直接渲染：前端不做任何 +1
ws.onmessage = (event) => {
  const counts = JSON.parse(event.data); // 形如 {"red": 2, "blue": 1}
  red.textContent = counts.red;
  blue.textContent = counts.blue;
};
```

### 4. Server B（server_b.py）

```python
# pubsub()：创建订阅器，内部独占一条连接（PUB/SUB 连接不能复用普通命令连接）。
# 常见可选参数：
#   ignore_subscribe_messages=True —— 过滤订阅/退订确认，否则会被当成一次点赞
#   push_handler_func=回调           —— 每条消息交给回调处理（demo 用 async for 自己取）
pubsub = r.pubsub(ignore_subscribe_messages=True)

# subscribe(通道, ...)：订阅一个或多个通道，返回订阅确认（被上面的参数过滤）
await pubsub.subscribe(*CHANNELS.values())

# listen()：阻塞等待；有消息立即唤醒、没有就挂起，不空转耗 CPU。
# 需要超时/非阻塞时改用 get_message(timeout=秒)，timeout=None 表示无限等待
async for message in pubsub.listen():
```

```python
counts = {"red": 0, "blue": 0}  # 点赞总数只存在 B 端内存，A 的前后端都不知道


async def consume_loop() -> None:
    pubsub = r.pubsub(ignore_subscribe_messages=True)
    await pubsub.subscribe(*CHANNELS.values())  # 同时订阅红、蓝两个通道
    async for message in pubsub.listen():  # 没有消息就在这里阻塞等待
        # message["channel"] 是消息来自哪个通道，据此计入对应颜色
        counts[COLOR_BY_CHANNEL[message["channel"]]] += 1  # 唯一的 +1 在这里
        await broadcast_counts()  # 把新总数推给所有已连接的 B 页


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    task = asyncio.create_task(consume_loop())  # 启动：监听挂成后台任务
    yield
    task.cancel()  # 停机：取消监听 —— WS 服务与 Redis 监听同生共死
```

```python
@app.websocket("/ws")
async def ws_view(websocket: WebSocket) -> None:
    await websocket.accept()
    counts["red"] = counts["blue"] = 0  # 页面（重新）连上就清零 → 刷新即清零
    await websocket.send_json(counts)  # 先把当前计数推给这个页面
    clients.add(websocket)  # 登记这个页面，此后每次消费都向它广播
```

### 5. 启动器（main.py）

```python
# 一个进程、一个事件循环里同时跑两个 uvicorn Server
await asyncio.gather(
    uvicorn.Server(uvicorn.Config(app_a, host="127.0.0.1", port=8001)).serve(),  # 生产者
    uvicorn.Server(uvicorn.Config(app_b, host="127.0.0.1", port=8002)).serve(),  # 消费者
)
# Ctrl+C 时 asyncio.run 取消 gather，两个 server 一起走停机流程。
# 注意层级：单条 WS 连接断开只结束该连接，Redis 监听仍在消费；
# 同生共死发生在“服务进程”这一级（两个后端、WS 服务、Redis 监听一起停）
```
