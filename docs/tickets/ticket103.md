# Ticket 103 — Record live preflight blockers and GPU handoff boundary

## Objective

Record the latest read-only EC2 preflight and exact-name resource inventory, reconcile
stale current-state summaries, and capture the owner's direction to finish non-GPU work
before a later DavDeploy GPU handoff.

## Current state

PR #102 merged as `eb7c446` at 2026-11-29 13:08:18 UTC after all six required checks
passed in run `46265236921`. AWS's read-only preflight matched the configured identity and accepted the
pinned Canonical Ubuntu AMI, approved 4-vCPU quota, `g6.xlarge` offering in `us-east-1c`,
and no-active-project-instance guard. It stopped at the missing remote-state bucket.
Exact-name inventory queries returned zero for that bucket, the DynamoDB lock table, and
the project Budget. The exact-name resources are absent and the exact project-tag instance
query found no active instance; untagged or differently named resources are not ruled out.

## Actual preflight evidence

`make gpu-ec2-preflight` returned AWS `HeadBucket` status 404 for the expected state
bucket. The wrapper's command order establishes that identity, AMI validity, quota,
instance offering, and no-active-instance checks passed before reaching that call. The
404 alone is not treated as conclusive absence: subsequent read-only list queries for
the exact expected bucket, lock table, and Budget each returned a count of zero.

No bootstrap, saved plan, Terraform apply, or other AWS mutation was attempted. The
private Budget alert recipient remains unknown and is required for the next bootstrap
plan. A separate apply authorization remains necessary after the exact plan and cost
review.

## Owner direction

On 2026-11-29, the owner directed that all non-GPU codebase and readiness work be
completed first, followed by notification. The owner plans to use DavDeploy for the
later GPU deployment. This supersedes the earlier no-DavDeploy instruction for that
future deployment only. The handoff does not mean the GPU-specific phases or final
project goal are complete, and no DavDeploy work has started.

## Tasks

- [x] Reconcile PR #102 merge and Scheduler price evidence.
- [x] Run current read-only preflight and exact-name inventory.
- [x] Update goal, status, backlog, journal, validation, and evidence manifest.
- [x] Record the owner-directed future handoff boundary.
- [x] Validate docs and publish PR #103.
- [x] All six CI checks passed in run `46266609652`; no review comments were returned.
- [x] Merge PR #103 as `d5571e8` at 13:23:54 UTC and remove its source branches.

## Security and cost

AWS calls were read-only. Account identity was compared without retaining its ID; the
private email recipient is not present. No resource, plan, GPU hour, or spend occurred.

## Merge outcome

PR #103 merged as `d5571e8` at 2026-11-29 13:23:54 UTC after all six required checks passed in run `46266609652`. Its source branch was deleted; the worktree remains detached at the merge commit.
