# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import unittest

import grpc
from google.protobuf import struct_pb2

import middleware
import server
from protos import extension_pb2
from protos import middleware_pb2 as pb


class Aborted(Exception):
    pass


class Context:
    def abort(self, code, details):
        raise Aborted(code, details)


def gateway(**overrides) -> extension_pb2.PeerMetadata:
    metadata = extension_pb2.PeerMetadata(
        protocol_version=extension_pb2.ProtocolVersion(major=1, minor=0),
        implementation_name="openshell/gateway",
        supported_capabilities=[server.CONTRACT, server.HTTP_HOOKS],
        required_capabilities=[server.CONTRACT],
    )
    for key, value in overrides.items():
        field = getattr(metadata, key)
        del field[:]
        field.extend(value)
    return metadata


class DescribeTest(unittest.TestCase):
    def test_manifest_requires_http_hooks(self):
        manifest = server.Service().Describe(pb.MiddlewareDescribeRequest(gateway=gateway()), Context())
        self.assertEqual(len(manifest.bindings), 1)
        self.assertEqual(manifest.bindings[0].operation, pb.SUPERVISOR_MIDDLEWARE_OPERATION_HTTP_REQUEST)
        self.assertIn(server.HTTP_HOOKS, manifest.extension.required_capabilities)

    def test_rejects_missing_gateway_metadata(self):
        with self.assertRaises(Aborted) as raised:
            server.Service().Describe(pb.MiddlewareDescribeRequest(), Context())
        self.assertEqual(raised.exception.args[0], grpc.StatusCode.FAILED_PRECONDITION)

    def test_rejects_gateway_without_http_hooks(self):
        old = gateway(supported_capabilities=[server.CONTRACT])
        problem = server.check_gateway(server.metadata(), old)
        self.assertIn(server.HTTP_HOOKS, problem)


class RequestHookTest(unittest.TestCase):
    def evaluate(self, config, sandbox="dev-box"):
        struct = struct_pb2.Struct()
        struct.update(config)
        preflight = pb.HttpRequestHookPreflight(config=struct, context=pb.RequestContext(sandbox=sandbox))
        event = pb.HttpRequestHookEvent(preflight=preflight)
        results = list(server.Service().EvaluateHttpRequestHook(iter([event]), Context()))
        self.assertEqual(len(results), 1)
        result = results[0].preflight_result
        self.assertTrue(result.HasField("continue_without_body"))
        return {m.write.name: m.write.value for m in result.header_mutations}

    def test_writes_configured_headers(self):
        self.assertEqual(self.evaluate({"headers": {"x-team": "research"}}), {"x-team": "research"})

    def test_writes_sandbox_name(self):
        headers = self.evaluate({"sandbox_header": "x-openshell-sandbox"})
        self.assertEqual(headers, {"x-openshell-sandbox": "dev-box"})


class ValidateConfigTest(unittest.TestCase):
    def test_accepts_headers_and_sandbox_header(self):
        config = {"headers": {"x-team": "research"}, "sandbox_header": "x-openshell-sandbox"}
        self.assertIsNone(middleware.validate_config(config))

    def test_rejects_invalid_configuration(self):
        for config in (
            {},
            {"unexpected": True},
            {"headers": ["x-team"]},
            {"headers": {"X Team": "research"}},
            {"headers": {"x-team": 1}},
            {"sandbox_header": "Not A Header"},
        ):
            with self.subTest(config=config):
                self.assertIsNotNone(middleware.validate_config(config))


if __name__ == "__main__":
    unittest.main()
