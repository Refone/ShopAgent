# ShopAgent Python 服务镜像（customer-service / ai-service / turn-worker / event-worker）
#
# 构建上下文必须是仓库根目录，通过 --build-arg MEMBER= 选择要打包的 uv workspace 成员：
#   docker build -f docker/shopagent.Dockerfile --build-arg MEMBER=customer-service .
# 常用构建入口见 compose.app.yml 与 deploy.py。
#
# 与 ecommerce-service/Dockerfile 相同的镜像源约定：
# 不要写完全限定的第三方 registry（例如 docker.1ms.run/...）；腾讯云由 compose 传
# PIP_MIRROR_HOST 覆盖为 mirrors.tencentyun.com（内网）。
ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE} AS base
ARG PIP_MIRROR_HOST=mirrors.aliyun.com
WORKDIR /app

# 安装 uv
RUN pip install --no-cache-dir uv -i "https://${PIP_MIRROR_HOST}/pypi/simple/"

# 先复制 workspace 声明、唯一锁文件与全部成员的 pyproject，利用分层缓存。
# customer-service 的 pyproject 引用 readme，构建 editable 包时需要它。
COPY pyproject.toml uv.lock ./
COPY packages/shopagent/pyproject.toml packages/shopagent/
COPY customer-service/pyproject.toml customer-service/README.md customer-service/
COPY ai-service/pyproject.toml ai-service/
COPY workers/pyproject.toml workers/

FROM base AS app
ARG MEMBER
ARG PIP_MIRROR_HOST=mirrors.aliyun.com

# 按成员导出第三方依赖闭包（锁文件全局唯一，闭包按项目计算），
# 再用 uv pip install --index-url 安装：下载走镜像源，无需改写 uv.lock。
# --mount 缓存 uv 的下载与构建目录，四个镜像共享 wheel 缓存。
RUN --mount=type=cache,target=/root/.cache/uv \
    uv export --project "$MEMBER" --frozen --no-dev --no-emit-workspace \
      --format requirements-txt --output-file /tmp/requirements.txt \
 && uv venv /app/.venv \
 && UV_INDEX_URL="https://${PIP_MIRROR_HOST}/pypi/simple/" \
    uv pip install --python /app/.venv/bin/python -r /tmp/requirements.txt

# 复制源码，按 MEMBER 只 editable 安装本镜像需要的本地包。
# 依赖已在上一阶段装齐，--no-deps 避免重复解析。
COPY packages/shopagent packages/shopagent
COPY customer-service/customer_service customer-service/customer_service
COPY ai-service/ai_service ai-service/ai_service
COPY workers workers
RUN --mount=type=cache,target=/root/.cache/uv \
    UV_INDEX_URL="https://${PIP_MIRROR_HOST}/pypi/simple/" \
    sh -c 'case "$MEMBER" in \
      customer-service) uv pip install --no-deps --python /app/.venv/bin/python -e packages/shopagent -e customer-service ;; \
      ai-service)       uv pip install --no-deps --python /app/.venv/bin/python -e packages/shopagent -e ai-service ;; \
      workers)          uv pip install --no-deps --python /app/.venv/bin/python -e packages/shopagent -e customer-service -e workers ;; \
      *) echo "unknown MEMBER: $MEMBER" >&2; exit 1 ;; \
    esac'

# 直接用镜像内已装好的虚拟环境，启动命令由 compose 提供
ENV PATH="/app/.venv/bin:$PATH"
