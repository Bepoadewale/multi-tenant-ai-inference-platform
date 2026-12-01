# Ticket 163 — Preserve outcome accounting during streamed cancellation

## Objective

Make sure a client disconnect during a streamed inference request does not cancel the
request's one metadata-only outcome write. Keep cancellation handling idempotent and
release tenant capacity and Redis leases exactly once.

## Current state

- PR #161 safely renewed the active L4; its Scheduler and guest timer both expire at
  `2026-12-01T19:40:00Z`.
- PR #163 merged as `7a5a8ce` after all six required CI jobs passed. The initial
  local end-to-end job failed in the unrelated sandbox-control demo; rerunning that
  failed job passed in 5m14s.
- The host checkout and private `GPU_SOURCE_COMMIT` now match `7a5a8ce`. The guarded
  deployment rebuilt gateway-1, gateway-2, and MLflow; both gateways and vLLM returned
  readiness HTTP 200.
- The first live cancellation repeat used an expired four-hour synthetic identity and
  returned HTTP 401. The identity generator reissued tokens using the existing
  Ed25519 key pair; no token or key was recorded.
- Authenticated smoke then passed: signed requests through both gateways, tenant
  spoofing protection, invalid identity (401), unauthorized model (403), and streaming.
- A real 512-token-capped streamed request returned HTTP 200 and a content event. After
  the client closed, both the active gauge and Redis lease count were zero, but neither
  the success nor cancellation counter changed.
- PR #163 fixes the cancellation race with a shared shielded outcome task and a
  two-second finalization bound. Its local regression covers both repeated
  cancellation and a stalled metering write.

## Diagnosis and implementation

The stream set `recorded = True` before awaiting `self._record`. With Redis metering,
`RedisMeter.record` awaits a transactional pipeline; Prometheus outcome counters
increment only after that await returns. If disconnect cancellation interrupted the
await, the `finally` fallback saw `recorded=True` and skipped another record. This
matches the live symptom: no outcome counter change despite cleanup completing.

The fix creates one task per request for the metadata/outcome write and awaits it with
`asyncio.shield`. The normal, cancellation, and `finally` paths share that same task,
so repeated cancellation cannot cancel the write or append the same record again.
The regression test cancels while the fake asynchronous meter is blocked and confirms
that exactly one cancelled record completes before request cleanup finishes.

## Live commands and results

- The first guarded deployment refresh stopped before Compose because the host's
  private `GPU_SOURCE_COMMIT` still identified the earlier checkout. No service was
  changed. Updating that one provenance value to merged `d81fb8b` let the guarded
  deployment rebuild both gateways and MLflow; gateway and vLLM readiness returned
  HTTP 200.
- The previous synthetic identity had expired. Reissuing tokens with the retained
  private key produced a verified customer-support identity with about four hours of
  validity. The bearer token was never printed or stored in evidence.
- Authenticated smoke passed four real inference requests and expected denial checks.
- The cancellation helper still failed. A one-iteration diagnostic reported that the
  active gauge and Redis lease had both returned to zero while the cancelled counter
  remained zero.
- A longer 512-token-capped probe returned the first streaming content event, then
  closed the client. The success counter remained `1.0`, cancelled remained `0.0`,
  active gauge was `0.0`, and active Redis leases were `0`. No prompt or response was
  printed or retained.

## Live validation after merge

- The guarded `make gpu-ec2-deploy` action rebuilt gateway-1, gateway-2, and MLflow.
  Readiness returned HTTP 200 for gateway ports 8081 and 8082 and vLLM.
- The first token-refresh attempt referred to `.venv/bin/python`, which is absent on
  the host; it failed before token generation. A read-only check confirmed system
  Python has the required packages. The corrected command refreshed synthetic tokens
  using the existing Ed25519 key; the private-key digest did not change and the token
  file remained mode 0600. No token or key was printed.
- `GPU_EC2_CANCEL_STREAM_CONFIRM=run python3 scripts/gpu_ec2_cancel_stream.py
  --iterations 4` passed on the real L4. Requests were cancelled after a content
  event through ports 8081, 8082, 8081, and 8082. All four returned HTTP 200, recorded
  the cancelled outcome, and cleared the active request gauge and shared Redis lease.
  A normal inference to gateway 8082 then returned HTTP 200. The helper did not save
  prompt or response content.
- Sanitized result: `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-outcome-live-pass.json`.

## Local validation

- `gateway/tests/test_vllm_streaming.py` and
  `gateway/tests/test_gpu_ec2_cancel_stream.py`: 34 passed after adding a stalled
  meter regression.
- Ruff lint check passed on the changed Python files.
- `git diff --check` passed.
- A Ruff format check reports older formatting differences elsewhere in these two
  files; no unrelated file-wide formatting changes were applied.

## Review follow-up

Automated review found that an indefinitely stalled Redis meter write could keep
the shielded outcome task and tenant concurrency slot alive indefinitely. The fix
now bounds the wait to two seconds, cancels a write that exceeds the bound, logs a
metadata-only warning, and proceeds with lease and capacity cleanup. A focused
regression holds the meter write open, cancels the stream, and verifies that the
write task is cancelled and the local concurrency slot is released. This follow-up
was committed, CI-validated, merged, and deployed. The live cancellation helper
passed its four-stream validation after merge.

## Failures and troubleshooting history

- The first local `uvx --with pytest` run failed collection because `httpx` was not
  installed in that isolated environment.
- The existing Python 3.12 environment then failed collection because this fresh
  worktree lacked the generated ONNX model fixture. Creating the ignored fixture in
  the worktree allowed the tests to run; no fixture was committed.
- One local nested-shell diagnostic had invalid Python quoting and stopped before an
  AWS request. Its corrected read-only command succeeded.
- A first telemetry grep assumed an active gauge series existed at zero; it exited
  early because Prometheus omits an uninitialized series. The corrected diagnostic
  used the repository's parser, which safely treats a missing series as zero.
- One local attempt to run the full demo failed before startup because Docker Desktop
  was not running; no containers were changed. The first GitHub local-e2e run failed
  with HTTP 500 in the unrelated sandbox-control demo. Rerunning only that failed job
  passed; no unrelated code change was made.

## Financial, privacy, and security limits

- The L4 remains one `g6.xlarge` in `us-east-1b`, with expiry at 19:40 UTC. The total
  project cap is `$40`; the 30-hour `$37.0912` figure is an estimate, not a hard stop
  or a settled bill.
- Only synthetic tenant traffic was used. No model output, prompt, token, key,
  account/instance identifier, IP address, or raw cloud state is public.
- This is one host with logical tenant quotas; it does not prove physical tenant
  isolation or high availability.

## Acceptance and next actions

The ticket's acceptance criteria passed: final CI passed, the fix is merged, the L4
checkout and private source pin match the merge, the guarded deployment rebuilt both
gateways, refreshed identities use the existing key, and four bounded cancellation
requests recorded outcomes and released active gauges/Redis leases. Normal inference
also passed afterward. The sanitized evidence is indexed. Candidate rejection,
independent release approval, model rollback, and the rest of the project remain open.
