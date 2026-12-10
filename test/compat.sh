#!/usr/bin/env bash
# SPDX-FileCopyrightText: Copyright (c) 2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

# Compatibility checks, run by the shared compat action against a released
# gateway with this extension registered. The action documents the
# environment: OPENSHELL_CLI, GATEWAY_ENDPOINT, SANDBOX_IMAGE, EXTENSION_DIR,
# WORK_DIR, LOG_DIR, and RUN_ID.

set -euo pipefail

UPSTREAM_PORT="$(python3 -I -c 'import socket; s = socket.socket(); s.bind(("0.0.0.0", 0)); print(s.getsockname()[1])')"
SANDBOX="compat-$RUN_ID"
CLI=("$OPENSHELL_CLI" --gateway-endpoint "$GATEWAY_ENDPOINT")
UPSTREAM_PID=""
SANDBOX_CREATED=0

cleanup() {
  if [[ "$SANDBOX_CREATED" -eq 1 ]]; then
    "${CLI[@]}" sandbox delete "$SANDBOX" >>"$LOG_DIR/checks.log" 2>&1 || true
  fi
  if [[ -n "$UPSTREAM_PID" ]]; then
    kill "$UPSTREAM_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

fail() {
  printf 'FAIL %s\n' "$1" >&2
  exit 1
}

pass() {
  printf 'PASS %s\n' "$1"
}

python3 -I "$EXTENSION_DIR/test/upstream.py" "$UPSTREAM_PORT" >"$LOG_DIR/upstream.log" 2>&1 &
UPSTREAM_PID=$!
for _ in {1..30}; do
  kill -0 "$UPSTREAM_PID" 2>/dev/null || fail "test upstream starts"
  curl -fsS --max-time 1 "http://127.0.0.1:$UPSTREAM_PORT/headers" >/dev/null 2>&1 && break
  sleep 1
done

sed "s|\${UPSTREAM_PORT}|$UPSTREAM_PORT|g" "$EXTENSION_DIR/test/policy.yaml" >"$WORK_DIR/policy.yaml"

SANDBOX_CREATED=1
"${CLI[@]}" sandbox create --name "$SANDBOX" --policy "$WORK_DIR/policy.yaml" --from "$SANDBOX_IMAGE" \
  --no-tty --detach -- sleep infinity >>"$LOG_DIR/checks.log" 2>&1 ||
  fail "sandbox starts with the extension attached"

out="$("${CLI[@]}" sandbox exec --name "$SANDBOX" --no-tty -- \
  curl -sS --max-time 20 "http://host.openshell.internal:$UPSTREAM_PORT/headers" 2>>"$LOG_DIR/checks.log")" ||
  fail "request reaches the upstream"
grep -Fqx 'x-team: research' <<<"$out" || fail "configured headers are added: $out"
pass "configured headers are added"
grep -Fqx "x-openshell-sandbox: $SANDBOX" <<<"$out" || fail "the sandbox name is added: $out"
pass "the sandbox name is added"

"${CLI[@]}" sandbox delete "$SANDBOX" >>"$LOG_DIR/checks.log" 2>&1
SANDBOX_CREATED=0

# ValidateConfig rejects a policy with an invalid header name before it is stored.
sed 's|x-team: research|"X Team": research|' "$WORK_DIR/policy.yaml" >"$WORK_DIR/invalid.yaml"
SANDBOX="bad-$RUN_ID"
if "${CLI[@]}" sandbox create --name "$SANDBOX" --policy "$WORK_DIR/invalid.yaml" --from "$SANDBOX_IMAGE" \
  --no-tty --detach -- sleep infinity >"$WORK_DIR/invalid.log" 2>&1; then
  SANDBOX_CREATED=1
  fail "a policy with an invalid header name is rejected"
fi
cat "$WORK_DIR/invalid.log" >>"$LOG_DIR/checks.log"
grep -Fq 'must be a lowercase HTTP token' "$WORK_DIR/invalid.log" ||
  fail "the extension's ValidateConfig rejects the policy: $(cat "$WORK_DIR/invalid.log")"
pass "a policy with an invalid header name is rejected"
