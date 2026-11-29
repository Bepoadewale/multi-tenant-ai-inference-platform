# Ticket 86 — Safe Terraform bootstrap-state teardown

**Status:** Merged as `c5e4259`; all six required checks passed in run `46240405266`. Static package acceptance is complete; live AWS teardown remains untested and separately authorized.

## Objective

Provide a bounded, reviewable way to migrate the project's bootstrap Terraform state
back to private local state and remove only project-owned backend resources after a
separate, explicit owner authorization. This closes a lifecycle gap: GPU teardown
alone does not remove the shared project's versioned state bucket, DynamoDB lock
 table, or Budget.

## Current state and constraints

- Phase 2 remains static-only. The repository state bucket, lock table, and Budget
  are absent; no AWS resource or GPU hour has been used for this goal.
- The approved total AWS ceiling is USD $25. This package makes no paid operation.
- Never run the destructive migration/apply wrappers as part of ordinary validation.
  Exact plan review and explicit teardown authorization are required.
- Preserve remote state and all unrelated bucket objects. `force_destroy` stays false.
- The private recovery file has restrictive local permissions; it is not encrypted by
  these scripts and must not be committed.

## Review feedback and correction

The initial PR review found three P1 gaps. First, a clean S3 backend keeps `-md5`
checksum entries in DynamoDB, so a nonzero table count does not prove an active lock.
The checker now accepts only the two known checksum IDs with valid MD5 digests and
rejects active or unknown lock IDs. Second, a Terraform destroy leaves the current
GPU state object and historical versions; the checker now reads the current state and
requires no managed resources while retaining history until the approved cleanup.
Third, versioned S3 `.tflock` keys retain old versions and delete markers after unlock;
the checker now allows only the exact two lock-file keys, rejects a current lock-file
version, and removes prior lock-file history alongside state versions by exact version ID.

Official Terraform v1.10.0 implementation confirms the `-md5` suffix and persisted
`Digest` field in `client.go` (`stateIDSuffix`, `getMD5`, and `putMD5`), the active
DynamoDB lock key in `lockWithDynamoDB`, and S3 lock acquisition/release in
`lockWithFile` / `unlockWithFile`:
[Terraform S3 client source](https://github.com/hashicorp/terraform/blob/v1.10.0/internal/backend/remote-state/s3/client.go).

## Research

- HashiCorp's [Terraform init command](https://developer.hashicorp.com/terraform/cli/commands/init)
  documents backend state migration and copy confirmation.
- HashiCorp's [backend documentation](https://developer.hashicorp.com/terraform/language/backend)
  explains that remote state can contain sensitive values and should be backed up.
- AWS's [versioned-object deletion guide](https://docs.aws.amazon.com/AmazonS3/latest/userguide/DeletingObjectVersions.html)
  requires key and version ID to remove old versions and delete markers.
- AWS provider 5.100.0 source confirms `force_destroy` empties bucket contents; that broad
  behavior is not used: [pinned provider source](https://raw.githubusercontent.com/hashicorp/terraform-provider-aws/v5.100.0/internal/service/s3/bucket.go).

## Proposed implementation

- Preserve a private state backup and migrate the bootstrap work copy from S3 to local.
- Read the current GPU Terraform state and require it to track no resources; retain
  historical versions until the authorized final deletion step.
- Accept only the two expected DynamoDB `-md5` state checksum items; reject active or
  unknown lock records. Permit historical `.tflock` versions only when a delete marker
  is current, and delete their history by exact version ID during final cleanup.
- Require a private, digest-bound Terraform destroy plan containing exactly seven
  deletes for expected project resources, including the correct bucket account and
  bucket controls.
- Enumerate the full S3 version history and allow only the two state keys and their two
  exact `.tflock` keys. Reject unknown keys, truncated inventories, duplicates, excessive
  version counts, and incomplete delete responses.
- Delete each reviewed key/version pair only after explicit teardown confirmation;
  verify the bucket is empty for those keys before applying Terraform destruction.
- Keep recovery state and logs private. Do not delete the backup automatically.

## Implementation tasks

- [x] Add guarded migration and destroy-plan/apply wrappers.
- [x] Add exact resource and object-key validation.
- [x] Add mock tests for plan refusal and version inventory.
- [x] Add current GPU-state and complete delete-response regression tests.
- [x] Run focused tests, Ruff, shell syntax, Terraform formatting/validation, docs links,
      and diff checks.
- [x] Review/update status, backlog, journal, and validation records.
- [x] Add merged code commit and CI result to the evidence manifest (`c5e4259`, run `46240405266`).
- [x] Publish PR #86.
- [x] Resolve the three P1 review findings in the current branch.
- [x] Wait for refreshed current-head CI; all six required jobs passed.
- [x] Resolve all three review threads and merge PR #86.

## Acceptance criteria

- Every destructive wrapper refuses without explicit confirmation and reviewed plan
  digest.
- The plan contains only the exact seven expected bootstrap resource deletions.
- Only the two exact state keys, their two `.tflock` keys, and explicit object version
  IDs can be deleted.
- Unknown state objects, active locks, nonempty GPU state, partial S3 errors, and
  unexpected AWS resource inventory fail closed.
- No AWS mutation occurs during tests or ordinary PR CI.
- Documentation says the private local state backup is permission-restricted, not
  encrypted, and warns that destructive execution requires separate authorization.

## Commands and validation

Initial focused tests failed because a new fixture referenced undefined `PROJECT`;
that fixture was corrected. The next run passed 65 tests:

```bash
PYTHONPATH=.:gateway/src uv run --no-project --with 'pytest>=9,<10' \
  python -m pytest -q --tb=short \
  gateway/tests/test_gpu_ec2_bootstrap_scripts.py \
  gateway/tests/test_gpu_ec2_bootstrap_state_versions.py \
  gateway/tests/test_gpu_ec2_plan_summary.py \
  gateway/tests/test_gpu_ec2_scripts.py
```

The refreshed focused suite passes **69 tests** after resolving the three review findings. Ruff, Python compilation, shell syntax,
`make gpu-ec2-validate` (12 mocked Terraform cases), bootstrap Terraform formatting and
validation, `make gpu-docs-validate` (36 Markdown files), and `git diff --check` pass.
No AWS credentials were used and no Terraform plan/apply/destroy was executed.

## Security, cost, and outstanding work

State files can contain secrets even when the current bootstrap resources do not.
Keep private files out of Git. S3 version deletion is irreversible; the operator must
review the exact state-key inventory and plan before authorizing it. AWS budget alerts
are not hard spending limits. The scripts do not create resources and this ticket does
not authorize teardown.

## Evidence and acceptance status

Local mocked/static evidence and passing PR CI establish the source and tests only; there is no AWS lifecycle evidence. The static implementation package is accepted. Real state migration and cleanup remain unverified until a separately authorized teardown.
