# Ticket 111 — Reconcile PR #110 and refresh handoff gates

## Objective

Update the persistent goal, status, journal, and evidence index after PR #110 merged.
Record the current local preflight attempt without turning missing launch inputs into
invented AWS evidence.

## Starting state

- Started from merged `main` commit `fc0ec1f`, which is PR #110's merge commit.
- GitHub confirmed PR #110 is merged at `2026-11-29 15:39:15 UTC`; its six checks
  passed in run `46278993003`, and the review completed with no findings.
- GitHub showed no open PRs before this reconciliation PR was opened.
- The current isolated worktree was clean and detached at `origin/main`.
- Latest live AWS inventory evidence remains PR #109: the exact state bucket, lock
  table, Budget, and subscriber were absent; no project GPU instance was found by the
  checked project filters. These are not a fresh inventory from this ticket.

## Work and findings

- Created the focused branch `codex/reconcile-pr110-state`.
- Updated the persistent goal and implementation status to record PR #110's merge,
  its CI/review result, source-branch cleanup, and the fact that GPU acceptance remains
  unexecuted.
- Added this ticket, an execution-journal entry, and an evidence-manifest row; linked
  the ticket from the documentation index and its link-validation target.
- A first `make gpu-ec2-preflight` attempt stopped locally because the expected-account
  input was unset. A second attempt supplied the configured account, profile, and
  region, then stopped locally because the exact availability zone was unset. Both
  attempts ended before any AWS API call. No arbitrary AZ or future expiry was chosen.
- `command -v` found AWS CLI, Terraform, and Docker; it did not find `davdeploy` or
  `ansible-playbook`. No connected DavDeploy tool is available in this environment.
  This does not rule out a separate owner-managed DavDeploy interface.

## Validation and evidence limits

- Validation commands and results for this documentation PR are recorded in the PR
  and execution journal before merge.
- No fresh live AWS identity, resource inventory, Terraform plan/apply, or cloud
  mutation was performed in this ticket.
- No GPU host, driver, CUDA computation, container GPU run, model inference, or spend
  occurred.
- The prior `$18.60` estimate is still provisional. The `$25` maximum remains a cap,
  not an apply authorization.

## Remaining gates

- A valid private Budget email recipient and authorized project state/Budget setup.
- Fresh account, region, quota, capacity, AMI, and exact availability-zone checks.
- A future expiry approved for the bounded run, plus independent expiry/cleanup review.
- A current saved Terraform plan, exact resource and cost review, and separate apply
  authorization before any AWS mutation.
- Confirmation that DavDeploy can deploy the product on the Terraform-managed host
  without creating or changing unmanaged AWS infrastructure.
- All GPU-dependent phases remain incomplete.

## Acceptance status

Documentation reconciliation only. This ticket does not advance Phase 2 to live AWS
readiness or complete any GPU acceptance criterion. Overall goal remains active.
