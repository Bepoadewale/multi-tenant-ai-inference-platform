# Ticket 136 — Accept AWS Budget notification responses with omitted type

## Objective

Make the read-only GPU launch preflight correctly validate the existing AWS Budget
while keeping the $25 planning guard strict.

## Starting state

- PR #135 had merged as `dea3ee3`; its six checks and automated review passed.
- The first real, read-only GPU preflight stopped at the Budget notification check.
- The live Budget contains three `ACTUAL` / `GREATER_THAN` notifications at 50, 80,
  and 100. AWS omits `ThresholdType` from the response.
- Private Terraform state for the exact project Budget records `threshold_type =
  PERCENTAGE` in all three notification blocks.
- No GPU plan, instance, or GPU runtime was created by the failed preflight.

## Research and decision

The AWS Budgets `Notification` API model marks `ThresholdType` optional and documents
`Threshold` as a percentage. The live API response has no field to distinguish the
stored percentage type, so the guard accepts an omitted field only together with the
exact expected `ACTUAL`, `GREATER_THAN` threshold set `{50, 80, 100}`. It still rejects
any explicit value other than `PERCENTAGE`, including `ABSOLUTE_VALUE`. Terraform
state was inspected with a field allowlist; it confirms the intended stored setting.
The Budget is alert-only and is not the project's spending cap.

Official reference:
[AWS Budgets Notification API](https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_Notification.html)

## Implementation

- Updated `scripts/gpu_ec2_budget_guard.py` to handle the omitted response field.
- Changed the live response test fixture to omit `ThresholdType`, matching AWS's actual
  API payload.
- Added a regression case that rejects an explicit `ABSOLUTE_VALUE` threshold.
- Updated the goal, implementation status, research notes, validation record, execution
  journal, and this ticket with the real failed preflight and its limits.

## Validation

- `uv run pytest gateway/tests/test_gpu_ec2_scripts.py -q`: **28 passed**.
- `uv run ruff check scripts/gpu_ec2_budget_guard.py
  gateway/tests/test_gpu_ec2_scripts.py`: passed.
- `make gpu-docs-validate`: passed for 131 Markdown files.
- `git diff --check`: passed.
- Live AWS read-only query: exactly three notifications, expected thresholds and
  comparison/type; AWS omitted `ThresholdType` in each object.
- Private Terraform state read: three notifications store `PERCENTAGE`; only approved
  fields were printed.
- Reran `scripts/gpu-ec2-preflight.sh` with the exact approved account, current Ubuntu
  AMI, `us-east-1c`, and a bounded ten-hour expiry. The account, AMI, region, quota,
  instance offering, empty project-instance inventory, remote state/lock table, and
  live Budget guard all passed. This was a read-only check.
- No apply, plan, AWS resource mutation, GPU instance launch, or GPU spend occurred.
- Full CI and review remain pending for PR #136. The saved GPU plan and exact plan-cost
  review have not been created.

## Security and cost

No email subscriber addresses, account identifiers, credentials, raw Terraform state,
or cost line items are included. The $25 cap remains enforced through exact-plan review,
resource bounds, runtime expiry, and teardown; the $10 account-wide Budget provides
notifications only.

## Outstanding work

- Complete review and CI for PR #136.
- Rerun the read-only preflight after merge.
- Create and inspect a fresh saved GPU plan and its full cost estimate before any GPU
  resource creation.
- Continue only if exact scope, expiry, and $25 constraints all pass.

## Acceptance status

**In progress.** Regression behavior is locally validated. The live preflight and the
remaining launch readiness gates must pass before Phase 2 can advance.
