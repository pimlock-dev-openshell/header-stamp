# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""gRPC service for an OpenShell supervisor middleware that uses HTTP hooks.

The service advertises one binding, HTTP requests before credentials, with a
zero payload limit. OpenShell then offers it no request body, so it can only
continue or deny at preflight, and may change headers. middleware.py decides
what happens to each request.
"""

import argparse
import os
from concurrent import futures

import grpc
from google.protobuf import json_format

import middleware
from protos import extension_pb2, middleware_grpc
from protos import middleware_pb2 as pb

PROTOCOL_MAJOR = 1
PROTOCOL_MINOR = 0
# Every supervisor middleware supports the contract. Requiring HTTP hooks makes
# gateways and supervisors that predate them refuse this service at Describe.
CONTRACT = "openshell.supervisor-middleware.contract"
HTTP_HOOKS = "openshell.supervisor-middleware.http-hooks"
VERSION = os.environ.get("EXTENSION_VERSION", "0.0.0-dev")


def metadata() -> extension_pb2.PeerMetadata:
    return extension_pb2.PeerMetadata(
        protocol_version=extension_pb2.ProtocolVersion(major=PROTOCOL_MAJOR, minor=PROTOCOL_MINOR),
        implementation_name=middleware.NAME,
        implementation_version=VERSION,
        supported_capabilities=[CONTRACT, HTTP_HOOKS],
        required_capabilities=[CONTRACT, HTTP_HOOKS],
    )


def check_gateway(
    service: extension_pb2.PeerMetadata, gateway: extension_pb2.PeerMetadata | None
) -> str | None:
    """Return why the gateway is incompatible, or None.

    Protocol majors must match, and each peer must support every capability
    the other requires.
    """
    if gateway is None:
        return "gateway did not provide protocol metadata; upgrade the gateway"
    if not gateway.HasField("protocol_version"):
        return "gateway did not provide a protocol version"
    version = gateway.protocol_version
    if version.major != PROTOCOL_MAJOR:
        return (
            f"gateway uses protocol {version.major}.{version.minor}; "
            f"this service supports {PROTOCOL_MAJOR}.{PROTOCOL_MINOR}"
        )
    missing = [c for c in gateway.required_capabilities if c not in service.supported_capabilities]
    if missing:
        return f"gateway requires capabilities this service does not support: {', '.join(missing)}"
    missing = [c for c in service.required_capabilities if c not in gateway.supported_capabilities]
    if missing:
        return f"gateway is missing capabilities this service requires: {', '.join(missing)}"
    return None


def config_dict(config) -> dict:
    return json_format.MessageToDict(config) if config is not None else {}


class Service(middleware_grpc.SupervisorMiddlewareServicer, middleware_grpc.HttpHooksServicer):
    def Describe(self, request, context):
        service = metadata()
        gateway = request.gateway if request.HasField("gateway") else None
        problem = check_gateway(service, gateway)
        if problem:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION, problem)
        return pb.MiddlewareManifest(
            name=middleware.NAME,
            service_version=VERSION,
            bindings=[
                pb.MiddlewareBinding(
                    operation=pb.SUPERVISOR_MIDDLEWARE_OPERATION_HTTP_REQUEST,
                    phase=pb.SUPERVISOR_MIDDLEWARE_PHASE_PRE_CREDENTIALS,
                    max_payload_bytes=0,
                )
            ],
            extension=service,
        )

    def ValidateConfig(self, request, context):
        reason = middleware.validate_config(config_dict(request.config))
        return pb.ValidateConfigResponse(valid=reason is None, reason=reason or "")

    def EvaluateHttpRequestHook(self, request_iterator, context):
        event = next(request_iterator, None)
        if event is None or event.WhichOneof("event") != "preflight":
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "the first event must be a preflight")
        preflight = event.preflight
        mutations = middleware.request_headers(preflight, config_dict(preflight.config))
        # Continuing without the body ends this stage's part in the exchange.
        yield pb.HttpRequestHookResult(
            preflight_result=pb.HttpPreflightResult(
                continue_without_body=pb.HttpContinue(),
                header_mutations=mutations,
            )
        )


def serve(bind: str) -> None:
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=16))
    service = Service()
    middleware_grpc.add_SupervisorMiddlewareServicer_to_server(service, server)
    middleware_grpc.add_HttpHooksServicer_to_server(service, server)
    server.add_insecure_port(bind)
    server.start()
    print(f"serving {middleware.NAME} {VERSION} on {bind}", flush=True)
    server.wait_for_termination()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=f"Run the {middleware.NAME} middleware service")
    parser.add_argument("--bind", default="127.0.0.1:50051", help="address to serve plaintext gRPC on")
    serve(parser.parse_args().bind)
