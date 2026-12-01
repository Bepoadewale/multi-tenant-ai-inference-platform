# Ticket #185 — Bound retry amplification during a vLLM outage

## Objective

Measure how a fixed client retry policy interacts with an unavailable L4 inference backend, then verify backend restoration and tenant admission cleanup.

## Current state

The guarded helper and Make target are implemented and merged as PR #185 (`f40bbb9`). The first live run failed with a generic `RuntimeError`; the incident is not accepted as complete. PR #184 (`acd10f24`) records the bounded GPU-memory and cache-pressure incidents. The follow-up diagnostic work is ticket #186. The instance and expiry must be independently reconciled immediately before any live run.

## Design and safety boundary

- Verify the expected Ubuntu EC2 instance and NVIDIA L4 before changing container state.
- Require both gateways and vLLM to be healthy and all Redis/gateway admission counters to be zero before the drill.
- Stop only the project Compose service named `vllm`; do not change the gateway, Terraform, instance, or model configuration.
- Simulate exactly one original client operation with one retry (two HTTP attempts maximum), each using a one-token request through gateway 8081.
- Require HTTP 502 from both attempts and capture only status codes and request-ID counts.
- Restore vLLM in a `finally` block, allow at most four minutes for readiness, run the bounded authenticated smoke, and independently require Redis/gateway admission state to return to zero.
- Do not run concurrently with other GPU work. No prompt, response, bearer token, or raw log is retained.

## Commands

- `GPU_EC2_RETRY_AMPLIFICATION_CONFIRM=run make gpu-ec2-retry-amplification` — guarded, eight-minute maximum host operation.
- `make gpu-docs-validate` — validate repository Markdown links after recording results.
- `git diff --check` — check patch whitespace.

## First live attempt (2026-12-01)

SSM `caac7f6e-3ca8-4c9b-bfa7-666c37f8f113` ran 21:32:33–21:33:12 UTC and exited with `RuntimeError`; the helper emitted no stage or assertion. The guarded cleanup path attempted to restore vLLM. Independent SSM `ac9db870-2c84-470c-9d38-5d3d799d0738` at 21:33:59–21:34:00 UTC verified the L4, 13 services, readiness HTTP 200, baseline GPU memory/utilization, and zero Redis/gateway admission state. A later read-only metrics check found the research `backend_error` series at zero and research `success` at 5. This does not identify which assertion failed. No second run occurred before diagnosis.

## Acceptance criteria

- [x] A bounded helper limits one synthetic client operation to two attempts.
- [x] Automatic vLLM gateway retries are absent in the adapter implementation.
- [ ] Diagnose the failed first attempt without guessing; add safe stage reporting.
- [ ] Live L4 test observes the planned failure responses and exact attempt count.
- [ ] vLLM readiness and authenticated tenant inference recover afterward.
- [x] The independent recovery check found Redis reservations/leases/queues and gateway active/queue gauges at zero.
- [ ] Sanitized evidence, actual recovery duration, and limitations are recorded.
- [x] PR #185 passed all six CI checks and merged.

## Limitations

The planned test measures two client attempts while the vLLM service is stopped. It does not establish sustained retry traffic, production client behavior, production recovery time, physical GPU isolation, high availability, or settled billing. It is a controlled single-host lab exercise.
