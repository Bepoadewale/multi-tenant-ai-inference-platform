# Ticket 134 — Migrate bootstrap state to the remote backend

## Objective

After PR #133 merged, move the seven-resource bootstrap Terraform state from private
local storage into the encrypted S3 backend, enable both supported locking mechanisms,
and independently verify remote state, lock status, and GPU-resource absence.

## Starting state

- PR #133 merged as `daaf0d3` after six passing CI checks; its source branches were
  removed.
- The user's authorization covers AWS resource creation and the remaining GPU work,
  subject to the `$25` project ceiling, single-L4 limit, expiry controls, and cleanup.
- The bootstrap root had seven managed resources plus the `data.aws_caller_identity`
  state entry in private local state. The encrypted/versioned S3 bucket and ACTIVE
  DynamoDB table already existed. The GPU root had no remote state or resources.

## Migration operation

The repository's guarded `make gpu-ec2-bootstrap-migrate` command ran with the existing
bootstrap run ID `20261130T000619Z`. Before migration, its read-only preflight confirmed
the expected account, seven managed local resources, no active DynamoDB locks, no
unexpected remote objects, and no project GPU resources. It then used Terraform's
`init -migrate-state` with the S3 backend, encryption enabled, S3 lock files enabled,
and the existing pay-per-request DynamoDB lock table.

The private run record is:

- Run ID: `20261130T061331Z`
- Terraform root: `.local/gpu-ec2-bootstrap-20261130T000619Z`
- PID: `7855`
- Log: `.local/terraform-runs/20261130T061331Z-bootstrap-state-migration.log`

## Independent verification

After migration, checks confirmed:

- Terraform's initialized backend is `s3`, with key
  `bootstrap/us-east-1/terraform.tfstate`.
- `terraform state list` plus the corrected managed-resource verifier finds exactly
  seven managed resources. The data-source entry is not counted as a managed resource.
- The state bucket contains only the approved bootstrap state key/history and allowed
  lock-file keys; no GPU state or unknown keys exist.
- The DynamoDB table has no active lock records.
- The independent GPU cleanup verifier finds no GPU EC2 instance, volume, project VPC,
  network interface, public address, expiry role, instance profile, or schedule group.
- The private migration log contains the successful completion marker and no uncertain
  failure marker.

This operation moved Terraform state; it did not create new AWS infrastructure, launch
an EC2 instance, or use GPU hours. The account-wide Cost Explorer total remains
estimated and is not project-attributed. The `project` and `cost_scope` cost-allocation
tags are Active, but tagged usage may take time to show up.

## Validation and limitations

- The migration preflight and post-migration state/lock/resource checks passed.
- No code changed in this package; the bootstrap migration script was exercised as
  merged in PR #133.
- The standard Ubuntu AMI remains available; the 4.0 G/VT vCPU quota meets the numeric
  need for one `g6.xlarge`; AWS currently lists that type in five `us-east-1` zones.
  These facts do not reserve instance capacity.
- Current `g6.xlarge` shared Linux On-Demand is `$0.8048/hour`; refresh every other
  applicable price before the exact GPU plan.
- No GPU plan or GPU host has yet been created.

## Next work

1. Refresh compute, IPv4, EBS, S3, DynamoDB, Scheduler, and data-transfer prices and
   recalculate the whole project envelope under `$25`.
2. Create a fresh remote-state-backed GPU plan for one `g6.xlarge` in an offered zone,
   with a future exact expiry no more than 12 hours after planning.
3. Verify that the plan creates only the expected L4 resources, inspect the exact saved
   plan digest, and apply within the user's bounded authorization.
4. Start the one consolidated GPU execution batch, track its runtime, export evidence,
   and tear it down as soon as the approved batch completes.
