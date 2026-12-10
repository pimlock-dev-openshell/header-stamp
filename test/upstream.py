# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""Test upstream for the compatibility check. GET /headers returns the
request headers it received, one `name: value` line each."""

import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/headers":
            self.reply(404, b"not found")
            return
        lines = [f"{name.lower()}: {value}" for name, value in self.headers.items()]
        self.reply(200, ("\n".join(lines) + "\n").encode())

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


port = int(sys.argv[1])
with ThreadingHTTPServer(("0.0.0.0", port), Handler) as server:
    print(f"test upstream listening on 0.0.0.0:{port}", flush=True)
    server.serve_forever()
