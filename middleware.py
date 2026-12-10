# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Header stamp: add configured headers, and optionally the sandbox name, to
every request the policy covers.

Policy configuration:

    headers:          # header name to value, written over existing values
      x-team: research
    sandbox_header: x-openshell-sandbox   # optional: header that carries the sandbox name
"""

import re

from protos import middleware_pb2 as pb

NAME = "header-stamp"
# Lowercase HTTP token characters.
HEADER_NAME = re.compile(r"^[a-z0-9!#$%&'*+.^_`|~-]+$")


def validate_config(config: dict) -> str | None:
    """Return why a policy's configuration is invalid, or None to accept it."""
    unknown = set(config) - {"headers", "sandbox_header"}
    if unknown:
        return f"unknown configuration keys: {', '.join(sorted(unknown))}"
    headers = config.get("headers", {})
    if not isinstance(headers, dict):
        return "headers must map header names to values"
    for name, value in headers.items():
        if not HEADER_NAME.match(name):
            return f"header name {name!r} must be a lowercase HTTP token"
        if not isinstance(value, str):
            return f"header {name} must have a string value"
    sandbox_header = config.get("sandbox_header")
    if sandbox_header is not None and (
        not isinstance(sandbox_header, str) or not HEADER_NAME.match(sandbox_header)
    ):
        return "sandbox_header must be a lowercase HTTP token"
    if not headers and sandbox_header is None:
        return "set headers, sandbox_header, or both"
    return None


def request_headers(preflight: pb.HttpRequestHookPreflight, config: dict) -> list[pb.HeaderMutation]:
    """Return the header changes for one request, before credentials are added."""
    mutations = [write_header(name, value) for name, value in config.get("headers", {}).items()]
    sandbox_header = config.get("sandbox_header")
    if sandbox_header and preflight.context.sandbox:
        mutations.append(write_header(sandbox_header, preflight.context.sandbox))
    return mutations


def write_header(name: str, value: str) -> pb.HeaderMutation:
    """Set a header, replacing any values it already has."""
    return pb.HeaderMutation(
        write=pb.WriteHeader(
            name=name,
            value=value,
            on_existing=pb.EXISTING_HEADER_ACTION_OVERWRITE,
        )
    )
