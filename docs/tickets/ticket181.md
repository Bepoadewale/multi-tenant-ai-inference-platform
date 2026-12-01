# Ticket 181 — Record live GPU release rejection evidence and reconcile project status

## Objective

Update the persistent goal, implementation status, backlog, runbook, cost report, evidence manifest, and execution journal after completing PR #180's live failed-candidate rejection acceptance check.

## Starting state

- Main was current at PR #180 merge `34aff70`; no PR was open.
- The GPU host was the existing `g6.xlarge` in `us-east-1b`, with the 1.5B champion active.
- The EC2 expiry tag and enabled EventBridge Scheduler target were both set to `2026-12-02T01:58:00Z`.
- The tracked worktree was clean except the pre-existing untracked `uv.lock`, which was preserved.

## Live result

On the L4, pinned Qwen 7B AWQ candidate revision `b25037543e9394b818fdfca67ab2a00ecc7dd641` was evaluated with archived suite SHA-256 `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`. It passed five deterministic cases and failed one. MLflow run `b51819ee46d24fc1b72160341bac0799` records the failed gate.

The guarded helper returned HTTP 422, `candidate did not pass deterministic evaluation`, with result `rejected_before_plan_creation`. An independent read-only SQLite query found zero plans. The controller restored the 1.5B champion; an independent SSM check verified the active manifest and private model configuration matched, both gateways and vLLM returned HTTP 200, and all 13 Compose services ran.

## Troubleshooting and decisions

- An initial SSM wrapper failed because `/bin/sh` does not accept Bash `pipefail`; the command exited before host changes.
- The first candidate attempt called a readiness smoke that waits for gateways that were intentionally stopped. It timed out. The recovery trap restored the champion and its authenticated smoke passed.
- The retry relied on Compose health for the evaluator's actual dependencies (vLLM and MLflow), kept both tenant gateways stopped, and produced the expected failed report.
- The SSM output did not include the later helper result in the same invocation. Before making a separate API call, a read-only query confirmed no release plan existed. The separate guarded helper call returned the expected 422.
- These failures are retained in the execution journal. No generated response text or bearer token was copied to public evidence.

## AWS and cost

No Terraform, infrastructure, or expiry mutation occurred. Read-only checks confirmed the same single L4, IMDSv2 required, and the enabled schedule still targets that instance at `2026-12-02T01:58:00Z`. At 19:43 UTC, tracked cumulative GPU runtime was about 23.76 hours of the 30-hour ceiling; compute-only arithmetic was about `$19.12`. This is not settled billing. The `$40` cap remains binding.

## Evidence and validation

- Public evidence summary: `docs/gpu-lab/evidence/evaluations/2026-12-01-qwen-7b-awq-v1-live-rejection.md`.
- Host-only sanitized report: `/var/tmp/gpu-lab/evaluation/qwen-7b-awq-v1-failure-20261201-retry2.json`.
- Evidence manifest, runbook, cost report, persistent goal, implementation status/backlog, and execution journal updated in this PR.
- `make gpu-docs-validate` passed for 172 Markdown files.
- `git diff --check` passed.
- No application tests were run because this PR changes documentation and evidence only; PR CI remains the merge gate.

## Remaining work

The 7B v3 subjective answer still needs human assessment. Independent release approval, sequential promotion, and verified rollback remain outstanding, along with five failure categories, dashboard/trace and cost telemetry evidence, GPU clean-room reproduction, evidence export, scoped teardown, final cost reconciliation, and the final learning deliverables.
