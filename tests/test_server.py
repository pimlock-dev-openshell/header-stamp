# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

import unittest

import grpc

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
    def test_preflight_continues_with_header(self):
        event = pb.HttpRequestHookEvent(preflight=pb.HttpRequestHookPreflight())
        results = list(server.Service().EvaluateHttpRequestHook(iter([event]), Context()))
        self.assertEqual(len(results), 1)
        preflight = results[0].preflight_result
        self.assertTrue(preflight.HasField("continue_without_body"))
        self.assertEqual(preflight.header_mutations[0].write.name, middleware.HEADER)

    def test_rejects_configuration(self):
        self.assertIsNone(middleware.validate_config({}))
        self.assertIsNotNone(middleware.validate_config({"unexpected": True}))


if __name__ == "__main__":
    unittest.main()
