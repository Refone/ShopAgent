# customer-service 组件镜像：web 应用 + 外挂 workers（turn / event）共用一个镜像，
# turn-worker / event-worker 容器由 compose 以 command 覆盖方式从本镜像启动。
# 只安装本组件依赖闭包，只含本组件与共享库 shopagent 的源码。
#
# 构建上下文必须是仓库根目录：
#   docker build -f docker/customer-service.Dockerfile \
#     -t shopagent/customer-service:latest .
ARG BASE_IMAGE=shopagent/backend-base:latest
FROM ${BASE_IMAGE}
ARG PIP_MIRROR_HOST=mirrors.aliyun.com

# 复制 workspace 全部元数据（根 + 各成员 pyproject 与锁文件），
# --package 限定只导出本组件的依赖闭包
COPY backend/pyproject.toml ./
COPY backend/uv.lock ./
COPY backend/packages/shopagent/pyproject.toml packages/shopagent/
COPY backend/customer-service/pyproject.toml customer-service/
COPY backend/ai-service/pyproject.toml ai-service/
COPY backend/ecommerce-service/pyproject.toml ecommerce-service/

RUN --mount=type=cache,target=/root/.cache/uv \
    uv export --frozen --no-dev --no-emit-local --package customer-service \
      --format requirements-txt --output-file /tmp/requirements.txt \
 && uv venv /app/.venv \
 && UV_INDEX_URL="https://${PIP_MIRROR_HOST}/pypi/simple/" \
    uv pip install --python /app/.venv/bin/python -r /tmp/requirements.txt

# 只复制本组件源码与所依赖 workspace 成员的源码，editable 安装
COPY backend/packages/shopagent/shopagent packages/shopagent/shopagent
COPY backend/customer-service/customer_service customer-service/customer_service
RUN --mount=type=cache,target=/root/.cache/uv \
    UV_INDEX_URL="https://${PIP_MIRROR_HOST}/pypi/simple/" \
    uv pip install --no-deps --python /app/.venv/bin/python \
      -e packages/shopagent -e customer-service

ENV PATH="/app/.venv/bin:$PATH"

# 启动命令由 compose 的 command 覆盖（web / turn-worker / event-worker）；
# 此处仅作独立运行时的默认值
CMD ["uvicorn", "customer_service.app.app:app", "--host", "0.0.0.0", "--port", "8000"]
