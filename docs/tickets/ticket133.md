# Ticket 133 — Apply and verify bootstrap; correct the post-apply state check

## Objective

Use the owner's explicit authorization to create the seven planned AWS bootstrap
resources, verify their live configuration and billing notifications, inspect current
AWS account cost without confusing it with project cost, and fix the bootstrap script's
post-apply state validation.

## Starting state

- Repository branch started from merged `main` at `c3e2131`; PR #132 was merged and no
  PR was open.
- The private saved Terraform plan was created at 2026-11-30 00:06 UTC. Its SHA-256 is
  `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`.
- The user authorized AWS resource creation, including GPU work, under the existing
  `$25` project ceiling and safety limits. No GPU instance existed.
- The exact state bucket, lock table, and Budget were absent before the apply.

## AWS bootstrap result

The repository apply wrapper consumed the saved plan and AWS recorded:

```text
Apply complete! Resources: 7 added, 0 changed, 0 destroyed.
```

The seven managed resources are the encrypted/versioned S3 state bucket and its
ownership, public-access, encryption, and versioning controls; one pay-per-request
DynamoDB lock table; and one `$10/month` actual-cost Budget. The private local
Terraform state contains those seven managed resources plus `data.aws_caller_identity.current`.
AWS CLI read-only checks confirmed:

- S3 encryption is AES256, ownership is `BucketOwnerEnforced`, versioning is enabled,
  and all four public-access blocks are true.
- The DynamoDB table is `ACTIVE`, uses `PAY_PER_REQUEST`, and has the `LockID` hash key.
- The Budget is account-wide and alert-only. Its 50%, 80%, and 100% actual-cost
  notifications each have one email subscriber. AWS delivered all three alerts.
- No active EC2 instance with the project's GPU tags exists.

The Budget alerts arrived because account-wide November costs had already exceeded its
thresholds. They confirm delivery, not a hard spending stop or project-only accounting.

## Cost Explorer result and privacy

The read-only Cost Explorer query covered 2026-11-01 through 2026-12-01, grouped by
service. It returned non-zero account-wide month-to-date cost and `Estimated=true`.
Those charges can include other account workloads and cannot be attributed to this
project from service grouping. A `project` tag filter returned no rows, which is not
proof of zero cost because billing data and cost-allocation tags can lag. Exact account
totals and service amounts are in the mode-600 local file
`.local/cost-evidence/aws-cost-explorer-20261130T0540Z.txt`; it is ignored and must not
be committed to this public repository. The project cost estimate remains provisional,
project-attributed billing is not yet available, and GPU runtime is zero.

The first tag-filtered query returned no rows because the `project` and `cost_scope`
cost-allocation tags were inactive. On 2026-11-30 the AWS CLI activated only these two
reporting tags, and the follow-up list confirmed both Active. This creates no resource
and has no direct charge. Cost Explorer may need time to show tagged usage.

## Failed approach and correction

The first apply invocation included a `--dry-run` positional argument. The script did
not parse arguments and proceeded with the saved-plan apply because its explicit
confirmation and digest were set. This action was covered by the owner's broad AWS
creation authorization. The script then returned before printing its success message:
`terraform state list` includes a `data.aws_caller_identity.current` data-source
address, while the verifier compared every address to the seven managed resource
addresses. AWS and the private apply log confirmed that all seven creates succeeded.
No blind retry was made.

The code change filters Terraform `data.*` addresses out of the managed-resource count
and rejects all positional arguments before any AWS or Terraform command. The fake
Terraform regression fixture now includes a data-source address, and a new test ensures
`--dry-run` is rejected before contacting AWS or Terraform.

## Validation

- `make verify` passed: Ruff, **287 passed / 2 skipped**, dependency audit found no
  known vulnerabilities, both Compose configurations parsed, GPU observability config
  checks passed, and benchmark, evaluation, CUDA, Triton, and docs dry-runs completed.
- `make gpu-docs-validate` checked all ticket Markdown files and validated 128 Markdown
  files.
- The focused bootstrap test file passes: **30 passed** using Python 3.12 and the
  repository's `dev` dependencies.
- `bash -n` passes for the apply and shared bootstrap scripts.
- Ruff passes on the Python test file. An initial Ruff invocation included the Bash
  scripts and failed because Ruff parses Python; shell syntax validation is handled by
  `bash -n` instead.
- `git diff --check` passes.
- The corrected verifier was run against the actual private local state and confirmed
  exactly seven managed bootstrap resources.
- AWS identity, region, quota, resource inventory, S3 settings, table state, Budget
  notifications, and GPU instance inventory were checked with read-only CLI calls.
- AWS CLI activated the `project` and `cost_scope` cost-allocation tags; a read-only
  listing confirmed both Active.
- No GPU instance was created, no model was downloaded, and no GPU hours were used.

The first local test attempts found that `.venv` and `pytest` were absent; `uv run`
created the project Python 3.12 environment and installed the declared development
dependencies. That environment is local and ignored by Git.
The observability validator temporarily pulled four pinned Docker images. After
verification, those exact images were removed under the owner's storage-cleanup
instruction; a read-only inventory confirmed zero containers and zero local images.
No global Docker prune was run.

## Security and financial notes

- The AWS account identifier, subscriber address, raw Terraform plan/state, and exact
  account billing breakdown are not committed.
- The account-wide `$10` Budget is only an alarm. Cost Explorer's account-wide total is
  not project spend and is not used to claim this project is below its `$25` ceiling.
- The seven AWS resources are currently live. Bootstrap state migration to S3/locking,
  exact GPU planning, current price refresh, expiry verification, and authorized GPU
  execution remain.
- The synchronous apply did not use a repository PID monitor; none was found. Its
  private Terraform log is retained locally. Future long-running Terraform mutations
  must record their run ID, PID, root, and log path.

## Acceptance status

- [x] The authorized seven-resource bootstrap plan applied successfully.
- [x] AWS configuration and Budget notification delivery verified independently.
- [x] No GPU instance exists; no GPU behavior is claimed.
- [x] Post-apply verifier defect reproduced, fixed, and covered by tests.
- [x] Account cost scope and estimation limits documented without publishing account
      billing amounts.
- [ ] PR #133 checks and review pass, then PR merges through GitHub.
- [ ] After merge, migrate the private bootstrap state to S3 and verify locking.
- [ ] Complete the fresh GPU plan and execution under the $25 project cap.
