# Ticket #185 — Bound retry amplification during a vLLM outage

## Objective

Measure how a fixed client retry policy interacts with an unavailable L4 inference backend, then verify backend restoration and tenant admission cleanup.

## Current state

The guarded host helper and Make target are implemented. No AWS failure drill has run from this code yet. PR #184 merged as `acd10f24`; its bounded GPU-memory and cache-pressure incidents are now tracked. The instance and expiry must be independently reconciled immediately before any live run.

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

## Acceptance criteria

- [x] A bounded helper limits one synthetic client operation to two attempts.
- [x] Automatic vLLM gateway retries are absent in the adapter implementation.
- [ ] Live L4 test observes the planned failure responses and exact attempt count.
- [ ] vLLM readiness and authenticated tenant inference recover afterward.
- [ ] Redis reservations/leases/queues and gateway active/queue gauges are independently zero.
- [ ] Sanitized evidence, actual recovery time, and limitations are recorded.
- [ ] CI and PR review complete.

## Limitations

The planned test measures two client attempts while the vLLM service is stopped. It does not establish sustained retry traffic, production client behavior, production recovery time, physical GPU isolation, high availability, or settled billing. It is a controlled single-host lab exercise.
