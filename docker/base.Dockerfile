# ShopAgent 工具基础镜像：仅 Python + uv，不装任何项目依赖。
# 各组件镜像（docker/<component>.Dockerfile）以它为 FROM 基础，
# 按自身依赖闭包（uv export --package）在各自镜像内安装依赖。
#
# 构建上下文必须是仓库根目录：
#   docker build -f docker/base.Dockerfile -t shopagent/backend-base:latest .
#
# 镜像源约定：不要写完全限定的第三方 registry（例如 docker.1ms.run/...）；
# 腾讯云构建时由 deploy.py 传 PIP_MIRROR_HOST=mirrors.tencentyun.com（内网）。
ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}
ARG PIP_MIRROR_HOST=mirrors.aliyun.com
WORKDIR /app

# 安装 uv
RUN pip install --no-cache-dir uv -i "https://${PIP_MIRROR_HOST}/pypi/simple/"
