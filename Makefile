# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# CI runs `make check`. Stubs are generated into gen/ from proto/.

PROTOS := proto/extension.proto proto/supervisor_middleware.proto

.PHONY: check lint test protos clean

check: lint test

lint:
	uv run --locked ruff check .
	uv run --locked ruff format --check .

test: gen/.stamp
	uv run --locked python -m unittest discover -s tests

protos: gen/.stamp

gen/.stamp: $(PROTOS)
	rm -rf gen && mkdir -p gen
	uv run --locked python -m grpc_tools.protoc -Iproto --python_out=gen --grpc_python_out=gen --pyi_out=gen $(PROTOS)
	touch $@

clean:
	rm -rf gen
