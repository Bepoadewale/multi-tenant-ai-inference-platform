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
  `docs/governance/VALIDATION.md`. At that point in the work, the live AWS helper had
  not yet run; its result is recorded below.
- PR #170 was merged at 13:35:49 UTC as `3bad66f9bcf7b8b94eeb85c0425ac697e56da0f1`
  after all six checks passed and automated review found no major issues. The current
  head's clean-room record was published before the PR was marked ready.
- The live host was reconciled before execution: one tagged `g6.xlarge`, one L4,
  SSM Online, clean source, valid mode-0600 token file, healthy serving stack, zero
  research request/GPU admission state, and matching 19:40 UTC Scheduler and guest
  expiry.
- After deployment of the merged source, the cross-gateway helper passed on the real
  L4. Gateway 8081 admitted one inference (294 total tokens); gateway 8082 rejected the
  competing request at `tenant_request_admission` with `tenant queue wait exceeded`.
  The helper and an independent SSM check both found all research Redis counters and
  both gateway active-request gauges at zero. Readiness returned HTTP 200 on both
  gateways and vLLM; the host checkout remained clean. See
  `docs/gpu-lab/evidence/multi-tenancy/2026-12-01-request-concurrency-cross-gateway.md`.

## Security, reliability, and cost

The change preserves fail-closed Redis admission and uses the existing reservation
lease and release behavior. Capacity failures release the already-created reservation;
tests cover this cleanup order. The live test uses only synthetic research identity and
prompts. It does not change physical GPU isolation. No extra cloud resource or managed
service is introduced.

## Outstanding work

The separate request-concurrency gate is complete for this bounded two-request lab
case. Still exercise noisy-tenant overload and queue protection under the approved
runtime, including a successful tenant request, a quota or backpressure rejection,
and independent cleanup checks. This single trial does not establish sustained-load
capacity, physical GPU isolation, or production reliability.
