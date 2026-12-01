# Ticket 159 — Match the live cancellation counter regardless of label order

## Objective

Fix the bounded live stream-cancellation drill so its cancellation counter parser accepts
valid Prometheus metric labels in any order. Add regression coverage for reordered
labels, unrelated series, and escaped label values. The helper must still require all
expected tenant/model/outcome labels before it records a cancellation.

## Current state

- The last live helper run failed because the parser expected labels in the order
  `tenant, model, outcome`; the running Prometheus exposition used a different order.
- Gauges and Redis leases returned to zero, but that run did not prove the exact counter
  delta or complete the helper's post-cancellation request. No exact cancellation count
  is inferred from the failed run.
- The focused local suite now passes seven tests, including new label-order and escaping
  cases. No live retry has been run with this change yet.
- This change was initially stacked on PR #158, then rebased onto the squash-merged
  `main` commit `c44c93f` so PR #159 contains only the parser fix and its supporting
  ticket/status changes. It does not change AWS resources or extend the host's existing
  12:50 UTC expiry.

## Research and design

Prometheus exposition format treats labels as a set of name/value pairs; their textual
order is not part of a metric's identity. Matching a serialized label string by position
is therefore incorrect. The helper now extracts and decodes labels for the target
counter and compares the required tenant, model, and outcome by name. Additional labels
are allowed. The helper returns zero when no matching series is exposed, preserving the
existing handling for an uninitialized counter.

## Implementation tasks

- Parse the target counter's labels into a name/value mapping instead of requiring one
  specific order.
- Decode quoted Prometheus label values and require all expected labels to match.
- Add tests for reordered labels, other outcomes, extra labels, and escaped quoted text.
- Run focused tests, lint, and repository CI; then use the helper once on the existing
  host only if it remains within the existing fixed expiry and the result can be exported.
- Verify that cleanup gauges and Redis leases return to zero and that post-cancellation
  inference succeeds before recording the live drill as complete.

## Commands executed

```bash
uvx --python 3.12 --with pytest pytest -q gateway/tests/test_gpu_ec2_cancel_stream.py
uvx --python 3.12 --with ruff ruff check scripts/gpu_ec2_cancel_stream.py gateway/tests/test_gpu_ec2_cancel_stream.py
```

The focused test command passed seven tests. Ruff passed. A live AWS/GPU rerun is not
claimed by these local checks.

The workstation's Docker client reports that it cannot connect to the Docker daemon.
Therefore no workstation clean-room run is claimed. The required GitHub Actions `local-e2e` job later completed the clean
bootstrap/demo/validation/scoped-cleanup cycle successfully; see
`docs/governance/VALIDATION.md` and the evidence manifest. This is local CPU evidence,
not a live GPU cancellation result.

## Security and financial considerations

The change parses only internal Prometheus exposition and does not persist prompts,
completions, identities, or tokens. No cloud action was performed. Any live drill remains
bounded by the existing single-L4 expiry and the $25 project ceiling; do not extend either.

## Evidence

- Implementation: `scripts/gpu_ec2_cancel_stream.py`
- Regression tests: `gateway/tests/test_gpu_ec2_cancel_stream.py`
- Prior live incident and limitation: `docs/gpu-lab/incidents/INCIDENT-GPU-STREAM-CANCEL-001.md`
- Current host/cost state: `docs/goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md`

## Outstanding work

- Run the corrected helper on the current host, if time and fixed expiry permit.
- Confirm cancellation counter increment, zero active gauges/leases, and successful
  post-cancellation inference; otherwise preserve the failure and investigate further.
- Update the incident report, evidence manifest, journal, implementation status, and
  persistent goal with the actual result.

## Final acceptance status

In progress. The parser fix, seven focused tests, lint, and all six required CI jobs
(including clean-room) pass. The live helper ran, but it failed because neither request outcome counter advanced. The active gauges and Redis lease returned to zero; post-cancellation inference did not run. PR #160 tracks the gateway finalization follow-up.
