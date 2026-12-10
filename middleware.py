# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""What this extension does to each request. Change this file.

server.py handles the gRPC service, the Describe handshake, and the stream.
It calls validate_config when a policy attaches the extension, and
request_headers once for every request the policy covers.
"""

from protos import middleware_pb2 as pb

NAME = "extension-template"
HEADER = "x-extension-template"


def validate_config(config: dict) -> str | None:
    """Return why a policy's configuration is invalid, or None to accept it."""
    if config:
        return "extension-template takes no configuration"
    return None


def request_headers(preflight: pb.HttpRequestHookPreflight, config: dict) -> list[pb.HeaderMutation]:
    """Return the header changes for one request, before credentials are added."""
    return [write_header(HEADER, "hello")]


def write_header(name: str, value: str) -> pb.HeaderMutation:
    """Set a header, replacing any values it already has."""
    return pb.HeaderMutation(
        write=pb.WriteHeader(
            name=name,
            value=value,
            on_existing=pb.EXISTING_HEADER_ACTION_OVERWRITE,
        )
    )
