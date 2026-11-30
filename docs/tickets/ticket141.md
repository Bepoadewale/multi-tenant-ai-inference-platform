# Ticket 141 — Benchmark evidence and structured-output evaluation

## Objective

Complete the L4 benchmark evidence package and correct the structured-output evaluation
request so it uses vLLM's supported JSON-object mode without weakening the exact-object
quality check.

## Current state

- Branch: `codex/gpu-benchmark-evaluation-evidence`, based on main after PR #140.
- PR: draft #141 is open at published commit `2eedae6`. Previous head `810da45` passed
  all six required checks in run `46466503766`; current head `2eedae6` passed all six in
  run `46468661057`, including local end-to-end. No PR review has been submitted.
- Phase: live work across Phases 2–10 is complete for this bounded batch; Phase 12
  evidence, clean-room reproduction, final docs, and PR review are active.
- GPU state: the L4 host was terminated at `2026-11-30T16:19:44Z`; the 14-resource
  GPU root was destroyed, the scoped verifier passed, and remote state is empty.
- The direct vLLM matrix and authenticated gateway benchmark completed. The current
  v1 model-evaluation reports reject both 1.5B and 7B candidates.

## Research and design

The vLLM OpenAI-compatible API supports `response_format: {"type":"json_object"}` for
constrained JSON output. The evaluator now allows this request field only on cases that
use the `json_object` check and only with that exact value. It still parses the output
and compares the complete object to the expected fields and values. This makes syntax
reliable without treating any JSON object as a correct answer. The suite identifier
changes from `single-l4-qwen-smoke-v1` to `single-l4-qwen-smoke-v2` so MLflow and release
provenance distinguish the changed workload.

## Implementation tasks

- [x] Retain sanitized direct-vLLM matrix aggregates and generated chart.
- [x] Retain sanitized authenticated gateway benchmark results and analysis.
- [x] Retrieve the 7B evaluation report from MLflow without reading response text.
- [x] Record the 7B candidate rejection and the 1.5B rejection.
- [x] Add constrained JSON request support and strict option validation.
- [x] Add unit tests for the JSON request and exact-object result check.
- [x] Run the complete v2 suite against the L4 with provenance bound to committed
      source. The 1.5B model passed constrained JSON output but failed the terminology
      check; the report remains a rejection.
- [x] Run the clarified v3 suite against the L4 and retain its exact report. All six
      deterministic checks passed; one subjective case remains for owner review.
- [ ] Review the subjective summary with the owner and obtain protected-release
      approval before making a release plan.
- [x] Attempt a sequential 7B v3 deployment only after the 1.5B run. The host source-
      commit guard refused it before Compose ran; no deployed service changed. Do not
      retry until remote checkout and private deployment provenance are reconciled.
- [ ] Complete release/restore and controlled incident evidence if the window allows.
- [x] Destroy the scoped GPU environment and independently verify absence.
- [ ] Finish evidence packaging and update the manifest for all remaining artifacts.

## Acceptance criteria

- Existing tests and local validation pass.
- The updated evaluator's options are narrow, tested, and do not relax exact content
  assertions.
- The real v1 evaluation failures remain visible and correctly reject both candidates.
- Any v2 L4 result is tied to the exact suite, model, artifact, runtime, and source
  revision and contains no prompt or completion text.
- Benchmark observations remain labeled as single-host lab data, not production SLOs.

## Commands and checks performed

- `PYTHONPATH=. uv run --no-project --python 3.12 --with pytest pytest gateway/tests/test_gpu_llm_evaluation.py gateway/tests/test_gpu_ec2_operator.py -q` — 33 passed.
- Ruff lint passed for the evaluator, tests, host wrapper test, and chart generator.
- `bash -n scripts/gpu-ec2-host-action.sh` passed.
- `make gpu-docs-validate` passed for 136 Markdown files.
- `git diff --check` passed.
- The current status correction passed Markdown-link validation for 136 files and
  `git diff --check`; the follow-up commit will trigger another CI run.
- A real L4 JSON-mode request returned valid JSON exactly matching the expected object;
  it used 47 input and 18 output tokens and took 918.95 ms.
- The complete suite-v2 L4 run recorded five deterministic passes, one terminology
  failure, and one subjective human-review case; MLflow run
  `ccb3cc3b8a33437ab2f9503c7f98d0e4`.
- The suite-v3 run recorded six deterministic passes and one subjective case pending
  owner review; MLflow run `0980dec967c6488396c7f311eff81aa8`.
- The optional 7B deployment command failed closed at `gpu_ec2_deploy_preflight.py`
  with `GPU_SOURCE_COMMIT must match the checked-out source commit`. The guard ran
  before Compose; no model change or service restart occurred. The exact remote Git
  HEAD and private environment value still need a read-only comparison.

## Failures and troubleshooting

- The original 1.5B v1 evaluation failed strict JSON syntax and required technical
  terms. The original 7B v1 evaluation failed strict JSON syntax but passed the other
  deterministic checks. These are real model failures, retained in the evidence.
- The 7B JSON-mode probe then passed the exact-object assertion. It is only one request,
  not a full suite pass.
- The full v2 run confirmed JSON mode fixed JSON syntax and exact content, but the
  separate terminology check still failed. The candidate remains rejected. The v3
  prompt now states that it must include the two literal required words.
- A first MLflow extraction command had a Python parenthesis error; it changed nothing.
  A corrected read-only SSM command returned only sanitized fields.
- Ruff initially found an import-order issue in the new chart script. The import block
  was sorted and Ruff passed. The available formatter also flags older formatting in
  the evaluator/test files; no unrelated whole-file reformat was performed.

## Security and financial considerations

- Prompts and completion text are synthetic and are not retained in public evidence.
- AWS access used SSM; no inbound rule or new infrastructure was added in this package.
- The two L4 lifecycles totaled 5h 12m 6s (5.2017 hours), under the 12-hour runtime
  bound. The known compute estimate is `$4.19` at `$0.8048/hour`; IPv4, disk, shared
  bootstrap usage, taxes, adjustments, and settled project billing are not included.
  The total project spend cannot be confirmed from estimated account-wide Cost Explorer
  data. AWS Budgets are notification-only.
- Destroy plan `20261130T161917Z` had 14 deletes, zero creates/changes, and SHA-256
  `476bf8d9312d29654b984dbc011d36f099b8fa0d4ac2d653440776715e7ef4d9`. Terraform
  returned 0; the independent cleanup verifier and empty remote-state list passed.

## Evidence

- `docs/gpu-lab/benchmark-results/direct-vllm-summary.json` and chart.
- `docs/gpu-lab/benchmark-results/gateway-benchmark-20261130.json`.
- `docs/gpu-lab/evidence/benchmarks/2026-11-30-direct-vllm-matrix.md`.
- `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-1.5b-initial-evaluation.md`.
- `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-1.5b-v2-evaluation.md`.
- `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-1.5b-v3-evaluation.md`.
- `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-7b-awq-initial-evaluation.md`.
- `docs/gpu-lab/evidence/evaluations/2026-11-30-qwen-7b-json-mode-probe.md`.
- `docs/gpu-lab/EXECUTION_JOURNAL.md`.

## Remaining work and acceptance status

**In progress.** The v3 deterministic evaluation and Redis alert/recovery drill passed;
the 7B redeploy guard refused before Compose. Teardown and scoped absence verification
passed. Owner review, governed release/rejection/rollback, broader tenant and incident
checks, dashboard/trace and profiler evidence, benchmark telemetry correlation, the
one clean-room reproduction, final documents/PDF/Word, and this PR's new commit/CI/review
remain open. Do not mark Phases 8, 9, or 12 complete from this package alone.
