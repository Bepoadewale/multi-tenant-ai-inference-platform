# Ticket 147 — Reconcile current lifecycle cost and execution status

## Objective

Bring current cost and implementation summaries in line with the verified fourth L4
instance lifecycle, PR #146, and the remaining project acceptance criteria. Preserve earlier
execution entries as historical records.

## Current state

PR #146 merged as `dfa098c` after all six required CI checks passed. Its source branch
was removed. The GPU root is destroyed, and tracked L4 runtime is 6h 00m 38s with a
compute-only estimate of `$4.84`. Some current-facing documentation still reported
5h 12m 6s / `$4.19`, described only two lifecycles, or showed Phase 3 as ongoing.

## Changes

- Update the cost report's conservative lifecycle allocation to use `$4.84` and
  345,600 measured output tokens (`$14.00` per million, illustrative allocation only).
- Update the batch runbook and final-report draft to show four L4 instance lifecycles and the
  current tracked runtime/compute estimate.
- Refresh the implementation backlog's current state and distinguish historical
  snapshots from present infrastructure status.
- Record PR #146's merge in the persistent goal, implementation status, ticket, and
  execution journal.
- Keep unsettled billing, missing telemetry join, and remaining phases open.

## Review feedback and resolution

Automated review found that the retained execution journal records four distinct L4
instance lifecycles, not three: the first two total 5h 12m 6s, a third ran 18m 50s,
and the fourth ran 29m 42s. Their sum is 6h 00m 38s. Current-facing summaries now say
four instances; the runtime and compute estimate did not change.

## Acceptance criteria

- Current-facing runtime, lifecycle count, and compute estimate match the source of
  truth: 6h 00m 38s, four L4 instance lifecycles, `$4.84` compute-only.
- Older values remain only in dated historical records where they were true at capture.
- No document claims the goal, clean-room run, settled billing, or GPU incidents are
  complete without evidence.
- Local docs-link and whitespace validation pass.
- Required PR CI passes before merge.
- No AWS operations or paid GPU runtime are used.

## Validation

`make gpu-docs-validate` passed: local Markdown links and heading fragments are valid
in 142 files. `git diff --check` passed. PR #147 is open; required checks, review, and
merge remain pending.

## Security and financial considerations

No cloud mutation, credentials, account identifiers, raw Terraform state/plan, prompt
data, or completion data is added. The `$25` project spending ceiling remains binding. The owner later extended the
cumulative runtime target to 20 hours in PR #148; its conservative all-in estimate
currently exceeds the ceiling.

## Outstanding work

The full Phase 8 acceptance remains incomplete because settled billing and time-aligned
telemetry correlation are not retained. Other GPU, release, incident, clean-room, and
final-report acceptance criteria remain open.

## Acceptance status

**Accepted.** PR #147 merged as `784f844` at 2026-11-30 20:56:28 UTC. All six required CI checks passed in run `46510222665`. Automated review caught and resolved the lifecycle-count issue documented above. The source branch was deleted after merge verification.
