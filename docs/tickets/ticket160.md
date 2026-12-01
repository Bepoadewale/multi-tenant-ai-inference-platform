# Ticket 160 — Record stream termination when the ASGI iterator exits

## Objective

Ensure an interrupted streaming response records exactly one terminal outcome even when
the iterator reaches cleanup without delivering the expected cancellation exception.
Keep reservation and capacity cleanup in `finally`, and validate the live behavior with
the existing bounded cancellation helper after the code passes CI.

## Current state

- PR #159 merged as `11e2a40`; the cancellation metric parser now matches Prometheus
  labels by name and passes seven focused tests.
- The live helper now parses the live cancellation series but its counter assertion
  fails. One iteration left the gateway active gauge and shared Redis lease at zero,
  while the cancellation counter stayed at `3.0`. A before/after outcome check showed
  gateway-1 success remained `2.0` and cancelled remained `3.0`.
- A later read-only check confirmed both gateway active gauges and the shared lease were
  zero; the gateways and metrics endpoints were healthy.
- No normal post-cancellation inference ran because the helper stopped at the outcome
  assertion. The exact path that ends the ASGI iterator without recording an outcome is
  still a hypothesis, not a proven root cause.
- PR #160 merged as `73f172b` after all six required CI checks passed, including the
  fresh-runner local clean-room cycle. Its `finally` fallback and regression test did
  not resolve the live counter symptom.
- A post-merge bounded helper returned a generic `RuntimeError`; a read-only follow-up
  still showed gateway-1 success/cancelled at `2.0/3.0`, gateway-2 at `1.0/1.0`, both
  active gauges at zero, and the shared lease at zero. The helper hides the assertion
  text, so the exact terminal stage of this repeat remains unverified.

## Research and design

The gateway records success, stream errors, and known cancellation exceptions through a
one-time `record` closure. The `finally` block already releases the active gauge, lease,
and capacity reservation. Live evidence shows these cleanup actions run while neither
success nor cancellation metrics change. The proposed fix records an interrupted stream
as `cancelled` if no path has yet recorded an outcome, while retaining `finally` cleanup
in a nested block so metering errors cannot skip resource release. Existing outcomes set
a `recorded` flag before awaiting storage, preventing duplicate records.

## Implementation tasks

- In stream finalization, record `cancelled` only if no terminal outcome was recorded.
- Keep metric, meter, Redis lease, active gauge, and capacity cleanup protected by
  `finally` even if recording fails.
- Add a regression test for an unclassified stream interruption and verify normal
  cancellation and success tests remain unchanged.
- Pass focused tests, lint, full required CI, and the fresh-runner clean-room job.
- The bounded post-merge live repeat failed again without an outcome-counter delta.
  Recheck AWS identity, exact instance, Terraform state/lock, and expiry before any
  further inference attempt.
- Require the cancellation counter to advance, active gauge and Redis lease to return to
  zero, and post-cancellation inference to return HTTP 200 before closing the incident.

## Commands and validation

- `uvx --python 3.12 --with pytest pytest -q gateway/tests/test_gpu_ec2_cancel_stream.py`
  — initially could not collect `test_vllm_streaming.py` because the isolated pytest
  environment lacked `httpx`.
- `uv run --python 3.12 --extra dev pytest -q gateway/tests/test_vllm_streaming.py gateway/tests/test_gpu_ec2_cancel_stream.py`
  — then could not collect because the generated ONNX fixture was absent in this clean
  worktree.
- `uv run --python 3.12 --extra dev python scripts/create_model.py --output models/tiny-intent-classifier.onnx`
  created the required ignored test fixture.
- Re-running the focused suites passed 32 tests. Ruff passed for the changed gateway
  source and test files. `git diff --check` passed.
- `make gpu-docs-validate` — passed locally after documentation changes.

## Issues and failed approaches

- First live SSM invocation omitted the required expected-account and instance
  environment variables. The host guard rejected it before inference. Retrying with the
  externally verified identity passed that guard.
- The next helper run ended with an opaque `RuntimeError`. A one-iteration diagnostic
  exposed `active=0`, `leases=0`, and an unchanged cancellation counter.
- A nested local Python f-string failed before an AWS request while preparing a
  Prometheus range query; no cloud call occurred. The corrected query ran read-only but
  returned only the initial sample, so it did not provide a useful time series.
- A nested remote Python snippet had malformed quote escaping and stopped before any
  inference. A subsequent shell-based before/after check succeeded and showed no success
  or cancelled counter delta.
- These command-construction failures are retained here; no error output was fabricated.

## Security and financial considerations

No prompt, completion, bearer token, account ID, instance ID, or raw host log is included
in public evidence. The captured sanitized aggregate contains only outcome values and
cleanup signals. No Terraform state, infrastructure, or expiry setting changed during
the cancellation repeat. The owner raised the total AWS cap from `$25` to `$40` on
2026-12-01; the current expiry remains `2026-12-01T12:50:00Z` until the separately
tracked renewal workflow is reviewed and applied.

## Evidence

- Sanitized live counter and cleanup failure:
  `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-counter-failure.json`
- Updated incident record:
  `docs/gpu-lab/incidents/INCIDENT-GPU-STREAM-CANCEL-001.md`
- Source/test: `gateway/src/inference_gateway/services/gateway.py`,
  `gateway/tests/test_vllm_streaming.py`
- Prior helper and parser: `scripts/gpu_ec2_cancel_stream.py`,
  `gateway/tests/test_gpu_ec2_cancel_stream.py`
- Execution details: `docs/gpu-lab/EXECUTION_JOURNAL.md`

## Outstanding work

- Run docs-link validation and review the complete diff.
- Investigate cancellation while the gateway awaits the usage-meter write; this is a
  source-based hypothesis, not a proven root cause.
- Add diagnostics for the helper failure stage without exposing prompts or credentials,
  then fix and test the server-side cancellation path.
- Re-run the bounded helper only after the code passes CI; require an outcome delta,
  zero cleanup state, and normal post-cancellation inference.
- Update the incident status and goal from actual observed results.

## Final acceptance status

In progress. Local tests and lint pass, and the live failure has been captured. The live
cancellation metric and post-cancellation inference acceptance checks remain open.
