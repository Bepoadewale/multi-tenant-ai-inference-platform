# Ticket #186 — Diagnose the first live retry-drill attempt

## Objective

Preserve the first attempt honestly, add safe diagnostics that identify the failed stage, and rerun the bounded retry drill only after CI and fresh host preflight pass.

## Current state

PR #185 merged as `f40bbb9`. The first live run failed with a generic `RuntimeError` after the helper attempted recovery. An independent check verified recovery and zero tenant admission state, but the exact assertion failure is unknown. The gateway's research `backend_error` metric was zero afterward, so no successful backend-error accounting was demonstrated. The drill remains incomplete.

## What was observed

- Fault command `caac7f6e-3ca8-4c9b-bfa7-666c37f8f113`: 2026-12-01 21:32:33–21:33:12 UTC; returned exit code 2 with `bounded retry drill failed (RuntimeError); recovery was attempted`.
- Independent read-only recovery `ac9db870-2c84-470c-9d38-5d3d799d0738`: 21:33:59–21:34:00 UTC; L4 verified, all 13 services running, all three readiness endpoints HTTP 200, GPU 18,471 MiB used / 4,094 MiB free / 0% utilization, Redis/gateway admission clear.
- Read-only gateway metric query found `backend_error_count=0`; admission remained clear.
- A malformed local shell command failed before SSM dispatch while querying metrics; it did not change AWS or host state. A corrected read-only command returned the metric value above.

## Diagnosis status and change

The first helper suppressed its assertion detail and emitted no stage markers. The available evidence does not prove why it failed. Ticket #186 adds a safe stage name to errors and verifies the Compose service state before checking endpoint availability. These changes improve diagnosis but are not proof the root cause has been fixed; a new live run must show the exact stage and pass all acceptance checks.

## Safety and recovery boundary

Use only the named `vllm` Compose service, one logical request with at most one retry, and the existing 8-minute outer bound. Verify the project account, instance, L4, expiry, all services, readiness, and clear Redis/gateway counters first. If the diagnostic run fails, rely on its recovery handler and independently verify state; do not issue a blind second run.

## Outstanding

- [ ] Pass local/static validation and required PR checks.
- [ ] Reconcile the exact failure stage from the next bounded attempt or identify a code/configuration fix through source-level proof.
- [ ] Demonstrate two expected gateway failures, two distinct request IDs, and an exact backend-error metric delta of two.
- [ ] Verify vLLM, tenant inference/stream, and zero admission state after recovery.
- [ ] Record exact runtime, expiry, cost arithmetic, and sanitized evidence.
