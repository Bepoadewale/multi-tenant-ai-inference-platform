# Ticket 118: Refresh the guarded single-L4 AWS preflight

## Objective

Refresh read-only AWS launch checks using a current Canonical Ubuntu image candidate,
verify the exact project prerequisites, and record where the guarded preflight stops.
No infrastructure is to be created by this ticket.

## Commands and results

At 2026-11-29 17:21–17:22 UTC, the AWS CLI identity matched the expected project
account without printing its identifier. The current Canonical Ubuntu 24.04 amd64 AMI
candidate was `ami-0b9493369813fed42`, created at `2026-11-29T10:50:29Z`. The guarded
preflight used the currently offered `us-east-1c` zone and a ten-hour expiry candidate
that was explicitly **not approved for apply**. It passed account, AMI, quota, zone
offering, and exact-tag active-instance checks, then stopped at S3 `HeadBucket` with
`404 Not Found` for the project's exact state bucket.

Separate exact-name read-only calls at 17:22 returned zero project state buckets, lock
tables, and Budgets. No Budget recipient or subscriber can be verified because the
Budget is absent. These are scoped queries; they do not rule out differently tagged or
named resources. An instance-type offering is not a capacity reservation.

## Failed attempt and correction

The first local orchestration attempt indexed the AWS CLI AMI result as if it were a
nested list. It therefore passed the one-character value `a` as the AMI input, and the
preflight rejected it before making AWS calls. The AMI result was inspected as a flat
three-item list and the corrected run used the full `ami-...` identifier. No AWS
mutation occurred during either attempt.

## Current authorization boundary

The ten-hour expiry above is a disposable preflight candidate, not an approved session
window. The owner still needs to provide a private verified Budget recipient and
approve the exact resource plan, total cost, runtime, and teardown procedure before
any apply. The $25 ceiling remains a cap, not apply authorization.

## Validation and evidence

- [x] Identity matched without printing the account identifier.
- [x] Current Canonical Ubuntu 24.04 amd64 AMI candidate queried from EC2.
- [x] Guarded preflight passed through the exact state-bucket existence check.
- [x] Exact-name state bucket, lock-table, and Budget counts were queried read-only.
- [ ] Update repository status, validate links, publish the focused PR, and merge after
  CI and review pass.

No Terraform plan, apply, destroy, AWS resource mutation, GPU runtime, model download,
or project spending occurred. The preflight proves no L4 or inference behavior.
