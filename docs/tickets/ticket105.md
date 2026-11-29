# Ticket 105 — Reconcile current status and verify non-GPU readiness

## Objective

Record PR #104's merge, confirm the approved quota from a read-only AWS query, and
validate the repository's non-GPU preparation from the current merged source before
the owner-directed DavDeploy GPU handoff.

## Starting state

- Source commit: `21c8b2a84aa2c8383e7ac78972ba67a340d9b5e8` (PR #104 merge).
- PR #104 merged at 2026-11-29 13:52:12 UTC. Its six CI jobs passed in run
  `46268454308`; the run reported zero annotations. GitHub showed no open PR before
  this work package.
- AWS quota was reported by the persistent project record as 4.0 vCPUs. The account's
  latest exact-name inventory found no project state bucket, lock table, or Budget.
- The primary checkout was stale and dirty. It was left untouched; work ran in a clean
  worktree based on the current `origin/main` commit above.

## Work performed

The read-only Service Quotas CLI query returned 4.0 On-Demand G/VT vCPUs in
`us-east-1`. No AWS resources were listed in this package, and no cloud mutation was
attempted.

Local checks used the existing Python 3.12 environment so a second dependency
environment did not need to be installed. The first pytest collection failed because
the clean worktree did not contain the generated ONNX test fixtures. Running the
repository's `scripts/create_model.py` created the two tiny, ignored test artifacts;
the full tests then passed.

## Validation results

- Ruff: passed.
- Gateway tests: **285 passed, 2 skipped**. One Starlette/httpx deprecation warning
  remains in the dependency environment.
- `pip-audit`: no known vulnerabilities found in the installed non-editable
  distributions.
- Local Compose and the single-GPU Compose profile: configuration passed.
- GPU observability validator: passed. It pulled the pinned Prometheus, Alertmanager,
  Tempo, and OpenTelemetry Collector images and used temporary containers; no
  containers were retained.
- Benchmark, gateway benchmark, evaluation, CUDA, and Triton planning commands: all
  dry-runs passed. They performed no inference, GPU operation, or network request.
- GPU documentation links: passed for 54 Markdown files.
- Cloud-delivery contract validation: passed without contacting AWS or a cluster.
- Bootstrap Terraform, existing AWS Terraform, and isolated GPU Terraform validation:
  passed. The GPU root's **12** Terraform tests passed.
- Ansible validation: the local executable was not installed. The `ansible` CI job in
  PR #104 run `46268454308` passed, including installation from the hash-locked
  requirements file.
- `git diff --check`: passed before publication.

## Security, cost, and evidence limits

- The AWS query was read-only. No Terraform plan or apply was run.
- After validation completed, the four pinned observability images downloaded by the
  validator were removed by their exact image IDs; there were no project containers.
  Host disk availability still read 2.3 GiB, so Docker image deletion did not visibly
  recover space in the host filesystem.
- No project AWS resource, GPU host, model download, GPU hour, or project spend was
  created by this package.
- The $18.60 experiment estimate remains provisional under the $25 ceiling. It is not
  a settled bill or permission to apply.
- A 4-vCPU quota does not reserve instance capacity. The private Budget-recipient
  address remains an owner-side input and must not be committed.
- Passing static tests and CI does not prove NVIDIA drivers, CUDA, vLLM inference, GPU
  telemetry, or the later DavDeploy deployment work.

## Outstanding work

- Finish the final static documentation and version review, then provide the owner the
  non-GPU readiness handoff.
- If the repository Terraform route is selected, the owner must provide a private
  Budget-alert recipient, authorize the state/lock/Budget bootstrap plan, review the
  exact GPU plan and full cost estimate, and separately authorize any apply.
- GPU execution remains reserved for the later owner-directed DavDeploy handoff; it is
  not complete evidence for this repository goal.

## Acceptance status

This ticket records a successful static and local validation pass. The overall goal
and Phase 2 remain active because AWS infrastructure, GPU execution, and GPU-specific
acceptance criteria have not been performed.
