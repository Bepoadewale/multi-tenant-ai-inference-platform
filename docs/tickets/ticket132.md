# Ticket 132 — Reconcile PR #131 and the bootstrap apply gate

## Objective

Record the merge of PR #131, keep the persistent project state current, and identify
the exact remaining non-GPU action that requires owner authorization.

## PR #131 outcome

- Merged as `7a8fb31` at 2026-11-30 00:52 UTC.
- All six required CI jobs passed in run `46330674074`, including local end-to-end.
- Automated review of final head `55211c5` found no issues.
- GitHub removed the remote source branch. The local branch was deleted after switching
  to detached `origin/main`; `git fetch --prune` confirmed the remote branch was absent.

## Current non-GPU readiness

- Repository source, static Terraform/Ansible/Compose automation, CI validation, manuals,
  runbooks, AI handbook, benchmark/incident reports, draft final report, and
  106-question interview guide are present and validated in the merged source.
- DavDeploy is not used. The active deployment path is repository-owned Terraform,
  Ansible, Systems Manager Session Manager, and Docker Compose.
- The owner-provided Budget-recipient variable is set in the local zsh environment and
  stays outside Git. Its subscription cannot be checked until the project Budget exists.
- A private-local Terraform bootstrap plan is available as run
  `20261130T000619Z`. Its SHA-256 is
  `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`.
- The plan validator accepted exactly seven creates: the project S3 state bucket and
  four security/ownership/versioning controls, the pay-per-request DynamoDB lock table,
  and the $10/month actual-cost alert Budget. It creates no EC2 instance or GPU.
- The raw plan and logs remain ignored in `.local/` because the plan contains the
  private subscriber. Only the sanitized plan summary and digest are recorded in Git.
- The plan has not been applied. No project AWS resource, GPU hour, or spend exists.

## Cost and limits

- The full-lab provisional envelope is `$18.6023` under the `$25` ceiling, leaving
  `$6.3977` in the model. It assumes up to 12 GPU instance hours, 100 GiB gp3, one
  month of state storage, request allowances, data transfer, a 25% tax placeholder, and
  a `$5` general reserve. It is not a settled bill or a hard cost cap.
- The AWS Price List CLI reconfirmed `g6.xlarge` at `$0.8048/hour` on 2026-11-30. The
  other listed price inputs were refreshed on 2026-11-29 and must be refreshed again
  before a paid apply.
- The bootstrap-only cost is expected to be small: the existing estimate allocates up
  to `$0.0247` for 1 GiB-month of S3 state, `$0.01` for S3 requests, `$0.01` for DynamoDB
  lock requests, and `$0` for the Budget. Actual usage can differ. The `$10` Budget is an
  alert threshold, not a cap.

## Authorization boundary and next steps

1. The owner reviews the exact seven-create plan, current support-resource estimate,
   and the full-lab estimate. No calendar date is needed for this non-GPU bootstrap.
2. Apply only that exact bootstrap plan after separate explicit authorization. Before
   apply, recheck the AWS identity, account, exact-name resource absence, plan digest,
   current prices, and the $25 total ceiling.
3. Verify the live Budget subscriber and migrate the Terraform state to the encrypted
   remote backend with locking.
4. Refresh regional capacity and all applicable prices, generate the exact GPU-root
   remote-state plan with its bounded expiry, and request a second explicit approval
   before any L4 instance is created.

## Security and validation

- Email, account identifiers, AWS credentials, saved plans, state files, and logs are
  not committed.
- `make gpu-docs-validate` and `git diff --check` passed on PR #131. Its CI and review
  results are recorded above.
- No AWS mutation, model download, GPU run, or project spend occurred.

## Acceptance status

All remaining repository-side non-GPU preparation is complete for the current design.
The goal is not complete: the owner must explicitly approve the exact bootstrap plan
before the non-GPU AWS resources can be created. GPU-specific phases remain unexecuted.
