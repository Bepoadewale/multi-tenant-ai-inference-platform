# Ticket 112 — Refresh scoped AWS launch prerequisites

## Objective

Refresh the current read-only AWS quota, G6 offering, project-instance, Terraform
state, lock-table, and Budget checks after PR #111 merged. Record any change to launch
readiness without mutating cloud resources.

## Verified current state

- AWS identity matched the configured project account; its identifier was not printed.
- On-Demand G/VT quota is 4.0 vCPUs in `us-east-1`.
- `g6.xlarge` is listed in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. These are AZ
  offerings, not capacity reservations.
- Exact project-tag filters found zero active GPU instances.
- Exact-name queries found zero project Terraform state buckets, lock tables, and
  Budgets. With no Budget, the alert recipient could not be verified.
- The workstation environment does not provide the exact AZ, AMI, future expiry, or
  private Budget recipient needed for the guarded preflight and bootstrap plan.
- PR #111 merged as `2a2b011` at 2026-11-29 15:58:02 UTC. Its six CI checks passed in
  run `46280186816`; automated review had no findings and its source branches were
  removed.

## Commands and validation

- Read-only AWS CLI identity, Service Quotas, EC2 offerings and instance filters, S3
  bucket listing, DynamoDB table listing, and AWS Budgets listing were executed.
- Output included only a sanitized identity match, quota, AZ names, and exact-name
  counts. No account identifier, credentials, or subscriber address was printed.
- Earlier `make gpu-ec2-preflight` invocations stopped locally on missing required
  inputs, before any AWS API call; see ticket #111.
- `make gpu-docs-validate` passed for 63 Markdown files and `git diff --check` passed.
- PR #112 merged as `e4a9444`; all six checks passed in run `46281712756`, including
  local end-to-end. Automated review completed without findings. The local and remote
  source branches were deleted after GitHub confirmed merge.

## Security and financial boundaries

- All AWS actions in this ticket were read-only.
- No Terraform plan, apply, destroy, resource creation, GPU hours, model downloads,
  or spend occurred.
- The $25 ceiling and `$18.60` provisional estimate are not approval to apply.
- Exact remote state, lock table, Budget, and private alert recipient are missing.
  Separate approval is still required for the exact reviewed plan.

## Outstanding work

Obtain a private Budget contact and owner-approved AZ, reviewed AMI, and future expiry;
establish the backend/Budget with an explicitly reviewed bootstrap plan; verify the
runtime/cleanup controls; refresh price and capacity; then request separate approval
for the exact saved GPU plan. DavDeploy must be confirmed to deploy only onto the
Terraform-managed host. All GPU phases remain incomplete.

## Acceptance status

Read-only launch-gate refresh complete and merged in PR #112. Phase 2 remains
static-only and the overall goal remains active.
