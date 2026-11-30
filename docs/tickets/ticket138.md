# Ticket 138 — Validate CUDA matrix results with scale-aware error checks

## Objective

Replace the PyTorch matrix benchmark's failing elementwise low-precision check with
numerical criteria that reflect the whole matrix while still detecting a large
individual error. Record the first real L4 attempt honestly and rerun the corrected
check on the GPU before publishing performance measurements.

## Current state

- Base includes PR #137's Compose fix and first-batch evidence.
- Implementation adds relative L2 and maximum-error-to-reference-RMS metrics,
  per-precision thresholds, and explicit finite-value checks.
- Tests cover acceptance within both limits, non-finite rejection, and excessive
  relative error.
- [Draft PR #138 — fix: validate GPU matmul with scale-aware error checks](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/138) is stacked on draft PR #137 until live L4 validation passes.
- No valid CUDA matmul timings exist; the earlier process exited before writing output.

## Research and technical reasoning

The benchmark creates random matrices, rounds their inputs to FP16 or BF16, computes
the GPU result, and compares it with a reference multiply over the same rounded inputs.
This isolates multiplication/accumulation differences from input conversion. An
elementwise absolute-plus-relative comparison is sensitive to individual values near
zero: the relative term approaches zero there, even when the full matrix's error is
small. The first L4 run showed that behavior.

The replacement reports two complementary checks:

1. **Relative L2 error:** the Euclidean norm of the result difference divided by the
   Euclidean norm of the reference. This measures total error relative to result scale.
2. **Peak error divided by reference RMS:** maximum absolute element error divided by
   the reference matrix's root-mean-square magnitude. This prevents one bad element
   from disappearing inside the whole-matrix L2 metric.

All metrics must be finite. FP16 limits are 0.0005 relative L2 and 0.005 peak/RMS;
BF16 limits are 0.004 and 0.02; FP32 limits are 0.00001 and 0.0001. These are
project-specific lab gates informed by the first run's relative L2 diagnostics, with
additional headroom and a peak-error guard. They are not universal precision
guarantees. The GPU rerun must establish whether they accept the actual kernel output;
if not, inspect the output and backend settings rather than loosening a threshold
without evidence.

PyTorch's official numerical-accuracy guide explains that general matrix multiplication
may accumulate reduced-precision inputs in FP32 and that some GPU paths may truncate
intermediate reductions for performance. Results can vary across implementations and
platforms. See the [PyTorch numerical accuracy guide](https://docs.pytorch.org/docs/stable/notes/numerical_accuracy.html)
and [testing API](https://docs.pytorch.org/docs/stable/testing.html).

## Starting evidence and failure

On 2026-11-30, the real NVIDIA L4 run failed the original FP16 `assert_close` check on
257 of 1,048,576 result elements. Maximum absolute difference was 0.0293731689453125.
The benchmark stopped before writing output, so there are no accepted GPU timing
results. Separate diagnostics showed relative L2 errors:

| Precision | N=256 | N=512 | N=1024 |
| --- | ---: | ---: | ---: |
| FP16 | 0.0002077 | 0.0002068 | 0.0003025 |
| BF16 | 0.001662 | 0.0016608 | 0.0024164 |

These diagnostics establish only those relative L2 values. The new maximum-error/RMS
metric was not captured then and must be measured in the next GPU batch.

## Implementation

- Added named per-precision error limits.
- Rejects unknown precision, NaN/Inf error metrics, and metrics above either limit.
- Computes the FP32 reference over the same rounded inputs.
- Stores relative L2 error, maximum absolute error, peak/RMS ratio, reference RMS,
  limits, and method in the private JSON report.
- Added local unit tests for passing boundary samples and non-finite/excessive errors.
- Updated the CUDA lab and benchmark report to distinguish the failed attempt from
  valid performance evidence.

## Validation

- `pytest -q gateway/tests/test_gpu_cuda_benchmark_plan.py`: **5 passed**.
- Full `.venv/bin/pytest -q`: **291 passed, 2 skipped**; one existing Starlette/httpx
  deprecation warning.
- Ruff on changed Python source and test: passed.
- `python3.12 benchmarks/cuda_performance/torch_matmul.py --dry-run`: passed; it made
  no network request and ran no GPU operation.
- `make gpu-docs-validate`: passed for 133 Markdown files; `git diff --check` passed.
- The first local test run exposed a key-name mismatch between measured metrics and the
  limit map; the mapping was corrected and the focused test file then passed.
- The first PR #138 GitHub workflow run passed five jobs but failed `local-e2e` during
  `demo-operational-evidence` with exit code 4 after the service smoke checks passed.
  The shell script uses `set -e` and does not print which suppressed command failed,
  so the exact command/root cause is not established from that log. The same demo
  passed on PR #137 (run `46386515531`). Current-head run `46391282585` later passed all
  six required jobs, including `local-e2e`; the original failing command remains
  unknown, so no root cause is assigned.
- The first full-suite attempt in this clean worktree failed at collection because the
  generated ONNX fixture files were absent. Running `scripts/create_model.py` with
  system Python first failed because that interpreter lacked NumPy. Re-running the
  repository's fixture generator through the existing project virtual environment
  created the ignored test artifacts, after which the full suite passed. No source
  files were changed by fixture generation.
- No GPU is available on the local workstation. The numerical gate has not yet run on
  a new L4 batch.

## Cost and security

The code change is local and did not itself start cloud infrastructure, fetch model
artifacts, or make network requests. Benchmark output remains outside the public
repository with mode 0600. A fresh exact remote-state plan now validates 14 creates and
zero changes/deletes for one encrypted `g6.xlarge`, with a 17:30Z expiry. It remains
unapplied. The `$18.60` full-project envelope includes the first 1.25 GPU-hours and
contingency; settled project-attributed billing is not available. Recheck the saved
plan digest and all guards before use.

## Outstanding work

- Open draft PR #138 stacked on PR #137.
- CI passes all six required jobs; resolve code review after the live L4 evidence is
  complete.
- During the next authorized bounded L4 batch, run the corrected matrix checks for
  FP32, FP16, and BF16 where supported before collecting timings.
- Inspect and export actual error metrics and timing output, then update this ticket
  and benchmark report. If a check fails, capture sanitized metrics and diagnose before
  changing thresholds.

## Acceptance status

**In progress.** Local error-gate tests pass, but the new criteria remain unverified on
the NVIDIA L4. No benchmark result is accepted until that execution succeeds.
