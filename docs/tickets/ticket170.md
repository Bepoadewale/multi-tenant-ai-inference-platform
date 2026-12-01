# Ticket 170: Prove tenant request concurrency independently of GPU slots

## Objective

Exercise the research tenant's shared Redis request-concurrency limit across both
gateways on the single L4. The test must identify a request-admission rejection, not a
GPU-slot rejection, and must verify that both ledgers and gateway active gauges return
to zero.

## Finding

The existing live helper correctly inspected the rejection category, but accepted
`simulated GPU tenant capacity quota exceeded` as successful request-concurrency
evidence. Source inspection showed why: `GatewayService.chat` reserved the tenant's
GPU slot before calling the separate request-admission ledger. With both research
limits set to one, the GPU-slot service necessarily rejected the competing request
first. The helper had not yet run live, so no false live result was recorded.

## Implementation

- Move shared tenant request/token admission before scarce GPU capacity admission.
- If capacity admission then fails or is cancelled, release the request reservation
  before returning the original failure.
- Keep the tenant reservation lease renewed while the request waits for GPU capacity;
  stop the temporary lease watcher after capacity admission or during failure cleanup.
- Count 429 results from either admission stage in the throttle metric.
- Tighten the live helper to accept only a request-admission concurrency or queue-wait
  rejection; a GPU-slot rejection now fails the trial.
- Add regression tests for ordering, reservation cleanup, and rejecting GPU-slot
  results as concurrency evidence.

This order matches the platform flow: authorize and route the model, enforce tenant
admission, then reserve shared accelerator capacity. It also prevents a request that
already failed a tenant concurrency limit from temporarily consuming a GPU slot.

## Validation

- Focused tests: 17 passed across gateway admission and tenant-concurrency result
  validation.
- `make verify` passed Ruff and the full Python suite: 352 passed, 2 skipped. Its
  dependency-audit step could not run locally because this checkout's Python 3.14
  virtual environment lacks `pip_audit`; the repository lock/extras require Python
  3.12. Do not remove or recreate the existing `.venv` to repair this local condition.
- Ruff check passed on all changed Python files.
- A review found that a slow capacity queue could outlast the request lease. The
  temporary lease watcher now starts immediately after tenant admission and stops on
  either the capacity result or cleanup. The focused 17-test suite and Ruff pass after
  this fix.
- All six required CI jobs passed on code head `0b44218ae4e21f7d2bbb3423ee79fac7af49c47a`
  in run [46655265644](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46655265644).
  The fresh Ubuntu 24.04 `local-e2e` job completed the recorded `make install`,
  `make bootstrap-local`, `make smoke`, `make demo-flagship`, `make verify`, and
  `make clean-local` sequence. Its limits are recorded in
  `docs/governance/VALIDATION.md`. The live AWS concurrency helper has not run.
- Automated review found no major issues on the code head; a P1 review gate still
  requires publishing the clean-room evidence before marking this PR ready.
- No AWS or GPU operation has been run for this change.

## Security, reliability, and cost

The change preserves fail-closed Redis admission and uses the existing reservation
lease and release behavior. Capacity failures release the already-created reservation;
tests cover this cleanup order. The live test uses only synthetic research identity and
prompts. It does not change physical GPU isolation. No extra cloud resource or managed
service is introduced.

## Outstanding work

After merge, recheck account, instance, SSM, Scheduler/guest expiry, host source, token
file permissions, Compose health, and all six Redis/gateway counters. Run the bounded
cross-gateway helper once, require the explicit request-admission rejection, and
independently confirm both counters and gauges are zero and normal inference remains
healthy. Keep the gate incomplete if the rejection comes from GPU capacity or the live
cleanup check fails.
