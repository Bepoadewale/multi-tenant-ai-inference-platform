# Ticket 146 — Reconcile completed L4 benchmark evidence

## Objective

Correct stale placeholders and cost statements in the benchmark report using the
committed, sanitized results from the completed 2026-11-30 L4 run. Record what the data
proves and what it cannot prove.

## Current state

The direct vLLM benchmark, authenticated gateway comparison, and sanitized aggregate
JSON are already committed under Phase 8 evidence. The GPU root has been destroyed and
independently checked. Several later report sections still said that no measurements
existed, and cost text referred to an older runtime total.

## Research and evidence

- Source artifact: `docs/gpu-lab/benchmark-results/direct-vllm-summary.json`.
- Integrity filter: include rows whose `integrity_note` begins with `included`; preserve
  the excluded terminal-affected sample as described by the evidence note.
- The included data contains 33 run aggregates, 3,300 successful requests, 5,318,100
  input tokens, 345,600 output tokens, and 3,157.599 seconds of run duration.
- The benchmark uses one L4, one Qwen 1.5B revision, BF16, 8,192-token context, and
  `max-num-seqs=2`; results are laboratory measurements, not production SLOs.
- The committed sanitized data does not contain per-request results or peak VRAM. A
  complete time-aligned telemetry join is not retained. Settled project billing is not
  available.

## Changes

- Replace stale “pending run” and “not measured” placeholders with actual metadata and
  aggregate ranges tied to the committed JSON.
- Correct the gateway benchmark description to 18 executed requests at concurrency six;
  60 is the runner's maximum.
- Recalculate the lifecycle allocation from the current tracked total of 6h 00m 38s
  and `$4.84` compute-only estimate, keeping it separate from the benchmark-window
  `$0.7059` compute allocation.
- Remove claims that raw data remains on the destroyed host or evidence is still being
  exported.
- Update the persistent goal, implementation status, and journal for this package.

## Acceptance criteria

- Every published figure matches the committed sanitized aggregate or states its
  calculation and assumptions.
- Run-level aggregate ranges are not mislabeled as per-request percentiles or
  confidence intervals.
- No settled cost, telemetry correlation, GPU memory peak, or production SLO is
  claimed without evidence.
- Documentation validation and whitespace checks pass.
- PR review and required checks pass before merge.
- No AWS operation or paid GPU runtime is used.

## Security and financial considerations

No cloud call, AWS mutation, credential, account identifier, raw Terraform state/plan,
prompt, or completion data is included. This is a documentation-only package. The
project `$25` ceiling remains binding.

## Validation

`make gpu-docs-validate` passed: local Markdown links and heading fragments are valid
in 141 files. `git diff --check` passed. Required PR CI, automated review, and merge
remain pending.

## Outstanding work

Phase 8 remains incomplete: no time-aligned GPU telemetry join is committed, settled
project billing is unavailable, and additional workload/capacity questions remain.

## Acceptance status

**Accepted.** PR #146 merged as `dfa098c` on 2026-11-30 at 20:37 UTC after all six required CI jobs passed in run `46506884706`. Local documentation validation passed for 141 files. The source branch was deleted after merge verification.
