# Ticket 158 — Reconcile project status after PR #157

## Objective

Bring the persistent goal, implementation backlog, cost report, risk register, validation
status, evidence manifest, benchmark report, and execution journal into agreement with
the latest merged code, live AWS inventory, and post-merge validation. Preserve earlier
snapshots as history and do not imply that documentation checks prove cloud behavior.

## Current state

- PR #157 merged as `1929e93bac41e338c489cecef99400cfafd4b84c`; its six checks passed.
- The live `us-east-1b` `g6.xlarge` L4 host is online through Systems Manager and has an
  existing one-time termination schedule for 2026-12-01 12:50 UTC. The remote GPU state
  contains 14 managed resources. No Terraform mutation is active.
- Two Ansible passes succeeded with `changed=0`; `python3.12-dev` was installed manually
  before them, so installation from an absent package state is not demonstrated.
- A post-merge Triton vector-add run passed its comparison against PyTorch. Its small,
  cache-sensitive workload is not evidence of physical memory bandwidth or LLM speed.
- Tracked GPU runtime is about 9h16m; `$7.46` is compute-only arithmetic, not settled
  project billing. The $25 project cap remains. The existing expiry is not extended.
- The goal tracks eight remaining failure-drill categories. The broader original Phase
  10 catalogue contains 29 candidate scenarios; these are not all required irrespective
  of cost, safety, and value.

## Research and design

The current state was reconciled against the merged repository, GitHub PR/check status,
AWS identity and direct EC2/SSM inventory, remote Terraform state metadata, and live host
validation. The latest status takes precedence over older status blocks, which remain in
the documents as historical evidence. Billing data is estimated and does not reconcile
to the tracked GPU compute arithmetic, so no settled project total is claimed.

## Implementation tasks

- Update persistent goal with the current PR, AWS, cost/runtime, validation, and next-step
  status.
- Update implementation status, backlog, risk register, and cost report, clearly
  separating current findings from historical snapshots.
- Add the sanitized post-merge Triton aggregate and index it in evidence and benchmark
  documentation.
- Update ticket #157 and retain the manual-package-install limitation.
- Record the work in the execution journal and validate the documentation changes.

## Commands executed and validation

- `git diff --check` — passed before the final ticket and status edits.
- `make gpu-docs-validate` — passed earlier in this documentation batch; rerun after all
  edits before opening the PR.
- `python3 -m json.tool docs/gpu-lab/evidence/benchmarks/2026-12-01-triton-vector-add-post-ansible.json`
  — passed earlier in this documentation batch; rerun with final validation.
- Two host Ansible plays — each reported `ok=34 changed=0 unreachable=0 failed=0 skipped=7`.
- `GPU_EC2_TRITON_CONFIRM=run GPU_EC2_TRITON_MAX_RUNTIME_SECONDS=60 make gpu-ec2-triton`
  — passed against the configured, authorized host; the sanitized result is linked in the
  evidence manifest.

This is a documentation-only follow-up. A new clean-room implementation run is not
applicable and no cloud resource was created, changed, or destroyed for this ticket.

## Issues and decisions

- A prior SSM command used `set -o pipefail`, unsupported by the command's `/bin/sh`; it
  stopped before subsequent work. Retried with portable `set -eu`.
- An earlier local shell command failed during quoting before it issued an AWS request;
  the corrected command retrieved only sanitized aggregate fields.
- The measured Triton run varies from the earlier small-array sample. There are too few
  small, cache-sensitive measurements to infer a performance trend.
- Old backlog/risk/cost entries contain point-in-time claims that no GPU was active or
  the Terraform root was empty. These remain historical, with a dated current snapshot
  taking precedence.

## Security and financial considerations

No credentials, account ID, instance ID, raw Terraform state, saved plans, prompts, or
completions were added to public evidence. No Terraform mutation or expiry extension was
performed. The compute-only runtime arithmetic is not a final charge, and the broader
project cost remains unreconciled against Cost Explorer.

## Evidence

- `docs/gpu-lab/evidence/benchmarks/2026-12-01-triton-vector-add-post-ansible.json`
- `docs/gpu-lab/EVIDENCE_MANIFEST.md`
- `docs/gpu-lab/BENCHMARK_REPORT.md`
- `docs/gpu-lab/EXECUTION_JOURNAL.md`
- `docs/goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md`
- PR #157 merge: `1929e93bac41e338c489cecef99400cfafd4b84c`

## Outstanding work

- Rerun static documentation/JSON/diff validation after the final changes.
- Publish this focused documentation follow-up through a PR and verify required checks.
- Continue the remaining GPU release, tenant, observability, benchmark, selected incident,
  clean-room, teardown, and educational deliverables within the existing cost and expiry
  constraints.
- Reconcile the Tagging API versus direct EC2 inventory discrepancy before claiming
  complete cleanup or inventory agreement.

## Final acceptance status

In progress. The latest state and Triton evidence have been reconciled in the changed
files. Final validation and PR checks remain outstanding. This ticket does not claim the
overall GPU infrastructure goal is complete.
