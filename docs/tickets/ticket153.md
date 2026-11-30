# Ticket 153 — Refresh current project status after AWS inventory reconciliation

## Objective

Keep current-facing goal and implementation records consistent with the latest merged
AWS inventory evidence. Preserve older snapshots as history rather than silently
rewriting what was true at the time.

## Current state

- PR #152 merged as `f55a4fd`; all six required CI jobs passed in run `46527810380`.
- PR #152's review summary found no issues. Its local and remote branches were deleted
  after GitHub confirmed the merge.
- The GPU Terraform root is destroyed and its remote state has zero managed resources.
- The shared `$10` monthly account notification Budget, state bucket, and lock table are
  retained. The Budget is alert-only; its exact subscriber and full configuration were
  not verified in the latest inventory refresh.
- The $25 project ceiling and 20-hour cumulative runtime target remain. The current
  conservative estimate of `$26.82` exceeds the ceiling, so no GPU apply is ready.

## Changes

- Update the persistent goal and implementation status with the merged PR #152 state.
- Correct the backlog's obsolete present-tense claims that the Budget and bootstrap
  resources are absent. Label the older pre-bootstrap observations as historical.
- Add a merge and branch-cleanup journal entry and this PR-numbered ticket.

## Acceptance criteria

- Current status matches merged PR #152 and the verified main branch.
- Historical PR #95 and pre-bootstrap observations remain but are clearly dated or
  labeled historical.
- No account identifiers, credentials, raw state, or secrets are added.
- Documentation links and formatting validate and required PR checks pass.

## Validation

- `make gpu-docs-validate` passed for 148 Markdown files.
- `git diff --check` passed.
- PR #153 is open; required checks and review are pending.

## Security and financial considerations

This is a documentation-only update. No AWS calls, resource mutations, cost changes,
or credential access are needed. Do not start GPU work while the full-cost estimate
exceeds `$25`.

## Outstanding work

- Resolve PR #153 checks/review and merge only after they pass.
- Continue remaining non-GPU readiness; GPU-dependent acceptance remains incomplete.

## Acceptance status

**In progress.**
