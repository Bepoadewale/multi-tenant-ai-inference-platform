# Ticket 163 — Preserve outcome accounting during streamed cancellation

## Objective

Make sure a client disconnect during a streamed inference request does not cancel the
request's one metadata-only outcome write. Keep cancellation handling idempotent and
release tenant capacity and Redis leases exactly once.

## Current state

- PR #161 safely renewed the active L4; its Scheduler and guest timer both expire at
  `2026-12-01T19:40:00Z`.
- A deployment refresh rebuilt both gateways from merged `d81fb8b`; readiness passed.
  vLLM remained healthy.
- The first live cancellation repeat used an expired four-hour synthetic identity and
  returned HTTP 401. The identity generator reissued tokens using the existing
  Ed25519 key pair; no token or key was recorded.
- Authenticated smoke then passed: signed requests through both gateways, tenant
  spoofing protection, invalid identity (401), unauthorized model (403), and streaming.
- A real 512-token-capped streamed request returned HTTP 200 and a content event. After
  the client closed, both the active gauge and Redis lease count were zero, but neither
  the success nor cancellation counter changed.
- PR #163 fixes the cancellation race in the source and adds a focused regression test.
  It has not yet passed CI, merged, or run on the L4.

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
is local only until committed and validated by CI; live AWS validation is still
required.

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
- The live cancellation assertions continue to fail before deployment of this fix.
  These are real observed failures, not evidence that the fix has passed in AWS.

## Financial, privacy, and security limits

- The L4 remains one `g6.xlarge` in `us-east-1b`, with expiry at 19:40 UTC. The total
  project cap is `$40`; the 30-hour `$37.0912` figure is an estimate, not a hard stop
  or a settled bill.
- Only synthetic tenant traffic was used. No model output, prompt, token, key,
  account/instance identifier, IP address, or raw cloud state is public.
- This is one host with logical tenant quotas; it does not prove physical tenant
  isolation or high availability.

## Acceptance and next actions

The ticket is complete only when final CI passes, the fix is merged, the current L4
checkout and `GPU_SOURCE_COMMIT` match that merge, the guarded deployment rebuilds both
gateways, short-lived identities are current, and the bounded live helper records the
cancelled outcome while clearing active gauges and Redis leases. Require successful
normal inference after cancellation and retain sanitized evidence. If it fails again,
record the new exact counters and continue root-cause analysis. Candidate rejection,
independent release approval, model rollback, and the rest of the project remain open.
