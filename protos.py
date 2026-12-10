# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Python stubs generated from proto/ into gen/ by `make protos`."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "gen"))

import extension_pb2  # noqa: E402
import supervisor_middleware_pb2 as middleware_pb2  # noqa: E402
import supervisor_middleware_pb2_grpc as middleware_grpc  # noqa: E402

__all__ = ["extension_pb2", "middleware_grpc", "middleware_pb2"]
