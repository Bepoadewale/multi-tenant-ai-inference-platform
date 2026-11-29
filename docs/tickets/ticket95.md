# Ticket 95 — Verify the live project Budget before EC2 planning

## Objective

Make the read-only EC2 preflight verify the actual project Budget configuration before
any GPU plan or apply proceeds. A Budget name alone does not prove that its cost limit,
alerts, or recipients still meet the project guardrails.

## Current state

PR #94 merged as `061ad28` at 10:57:11 UTC; all six required checks passed in run
`46254295684`. Read-only AWS checks then confirmed the expected account identity without
printing it, applied quota of 4.0 G/VT vCPUs, no project-tagged EC2 or Resource Groups
resources, and absence of the named state bucket, DynamoDB lock table, and project
Budget. Local state-file searches found no Terraform state in the primary or isolated
worktrees. These reads do not exclude untagged or differently named resources.

## Finding

`scripts/gpu-ec2-preflight.sh` checked only that one Budget with the expected name
existed. A wrong amount, non-monthly budget, missing/incorrect alerts, or missing email
subscribers could pass this gate. The preflight is read-only and will now validate the
Budget amount and alert/subscriber configuration without printing subscriber addresses.

## Implementation

- Added `scripts/gpu_ec2_budget_guard.py` to check one monthly USD cost Budget with an
  amount greater than zero and no more than $25.
- Require exactly three actual-cost percentage alerts at exact 50%, 80%, and 100%
  thresholds, using the `GREATER_THAN` comparison.
- Query subscribers for each alert; require exactly one valid email subscriber per
  alert. Keep addresses in process memory and never print them or pass them as command
  arguments.
- Wire the guard into the EC2 preflight and add fake-AWS integration and negative tests.

## Validation

- Focused preflight test suite:
  `uv run --no-project --with pytest --with ruff python -m pytest -q gateway/tests/test_gpu_ec2_scripts.py`
  — 24 passed.
- Ruff passed for the changed Python files.
- `bash -n scripts/gpu-ec2-preflight.sh` passed.
- `make gpu-docs-validate` passed across 45 Markdown files; `git diff --check` passed.
- AWS commands already executed in this package were read-only inventory calls only.
  The project Budget is absent, so no live Budget-guard success can be demonstrated yet.
- No AWS plan/apply, resource mutation, GPU execution, model download, or spend.

The first final-check command mistakenly passed the Bash script to Ruff, which only
parses Python. That invocation failed on valid Bash syntax; validation was rerun with
Ruff on the changed Python files and `bash -n` on the shell script, and both checks
passed.

## Security and cost

The AWS CLI command for subscriber lookup includes notification fields only, never the
subscriber address. The helper captures AWS JSON in memory and emits generic failure
messages. AWS Budget alerts are notifications, not hard spending limits; the runtime,
resource-count, expiry, and teardown safeguards remain necessary. The $25 ceiling and
separate apply authorization are unchanged.

## Acceptance criteria

- [x] Reject wrong Budget amount and alert configuration in local tests.
- [x] Verify subscribers without exposing addresses in output.
- [x] Confirm the preflight reaches the guard only after account, AMI, quota, offering,
      instance, and backend checks.
- [x] Final local tests, Ruff, Bash syntax, docs validation, and diff checks pass.
- [ ] Review and merge PR #95.

## Outstanding launch gates

The Budget, remote Terraform state, private recipient handoff, exact cost-reviewed plan,
live capacity check, independent expiry/cleanup verification, and separate explicit
apply authorization remain. No GPU phase has been executed.
