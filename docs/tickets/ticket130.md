# Ticket 130 — Configure the private Budget-recipient input and refresh readiness

## Objective

Configure the owner-provided email as a local input for the project's AWS Budget
bootstrap, keep it out of Git, and update the persistent project state. Continue
non-GPU work while preserving the $25 ceiling and all AWS mutation gates.

## Starting state

- PR #129 merged as `7c8e1e4` on 2026-11-29 at 23:46 UTC.
- All six required CI jobs passed in run `46324421475`; automated review found no
  issues. GitHub showed no open PRs.
- The shell did not have `GPU_EC2_BOOTSTRAP_BUDGET_EMAIL` configured.
- The project remote state, lock table, Budget, and GPU instance do not exist, based on
  the last scoped read-only AWS inventory. No GPU hours or project spend are recorded.

## Implementation

- Saved the owner-provided value in
  `~/.config/multi-tenant-ai-inference-platform/gpu-ec2-budget.zsh`, outside the
  repository, with mode `0600`.
- Created `~/.zshenv` with mode `0600` to source that private config for new zsh shells.
- Did not place the email address or a credential in project files or command output.
- Corrected the goal, implementation status, backlog, execution journal, evidence
  manifest, and docs index. The recipient input is now configured, but it is not yet
  verified as a Budget subscriber because the project Budget does not exist.
- Clarified that the GPU expiry is a maximum resource lifetime selected for a specific
  authorized apply, not a scheduled appointment. The user does not need to choose a
  calendar date while non-GPU preparation continues.

## Validation

- A fresh `zsh -c` process verified the variable is non-empty; verification did not
  print the value.
- Local file modes were set to `0600`.
- Read-only account identity matched the expected project account; the account number
  was not emitted to user-visible output.
- Generated the non-mutating bootstrap Terraform plan `20261130T000619Z` with Terraform
  1.14.0. Its validator accepted exactly seven creates: one private encrypted/versioned
  state bucket, one pay-per-request lock table, one $10/month actual-cost alert Budget,
  and the bucket controls. The summary hid the recipient.
- Saved-plan SHA-256: `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`.
  The raw saved plan and logs remain in the ignored, mode-700 `.local/` directory; they
  are not committed because the plan contains the private Budget address.
- `make gpu-docs-validate`, direct link validation for this ticket, and `git diff
  --check` passed before the plan was generated. CI checks are recorded in the PR.

## Security and financial boundaries

- The email value remains outside the repository and is not copied into the journal or
  evidence manifest.
- The plan made no AWS resource changes. The $25 project ceiling, current cost review,
  per-apply expiry and cleanup checks, and separate apply authorization remain. The
  $10 Budget is an alert threshold, not a hard spending limit.
- The recipient cannot be checked against a live Budget until that Budget is created.

## Remaining work

- Complete the remaining non-GPU source, documentation, and static-validation review.
- Review exact bootstrap resources, price, and plan before any bootstrap mutation.
- Confirm the authorized run's exact expiry at apply time and verify the cleanup path.
- Obtain separate apply authorization after presenting the exact plan and cost.
- Complete the real L4 phases only after infrastructure authorization and then record
  actual evidence; do not mark GPU acceptance complete based on this local setup.

## Acceptance status

The recipient is configured locally and documented without exposing it. The bootstrap
plan is saved and validated, but not applied. Its exact resources still require owner
review and separate apply authorization.
