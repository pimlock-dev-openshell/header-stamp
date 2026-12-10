# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

FROM ghcr.io/astral-sh/uv:0.10.4 AS uv

FROM docker.io/library/python:3.13-slim-bookworm AS build
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-install-project
COPY proto proto
RUN mkdir gen && uv run --locked python -m grpc_tools.protoc -Iproto \
    --python_out=gen --grpc_python_out=gen proto/extension.proto proto/supervisor_middleware.proto
# Drop the code generator and linters from the runtime environment.
RUN uv sync --locked --no-install-project --no-dev
COPY *.py ./

FROM docker.io/library/python:3.13-slim-bookworm
WORKDIR /app
COPY --from=build /app/.venv .venv
COPY --from=build /app/gen gen
COPY --from=build /app/*.py ./
ARG VERSION=0.0.0-dev
ENV EXTENSION_VERSION=${VERSION} PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1
USER 65532
EXPOSE 50051
ENTRYPOINT ["python", "server.py"]
CMD ["--bind", "0.0.0.0:50051"]
