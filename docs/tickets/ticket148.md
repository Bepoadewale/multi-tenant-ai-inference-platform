# Ticket 148 — Reconcile the 20-hour runtime target with the cost ceiling

## Objective

Record the owner's revised 20-hour cumulative GPU runtime target, prepare the remaining
GPU work, and keep all launches within the unchanged `$25` project spending ceiling.

## Current state

PR #147 merged as `784f844` after all six required checks passed. It corrected the
instance count to four. Tracked L4 runtime is 6h 00m 38s; compute-only estimate is
`$4.84`. The GPU Terraform root is destroyed, and no instance is running.

The owner extended the cumulative target from 12 to 20 hours. At current cost assumptions,
a full 20-hour plan is estimated at `$26.8196`, which exceeds the unchanged `$25` ceiling
by `$1.8196`. Therefore that full-duration plan is not ready to apply. A 16h 00m 38s
planning case (current tracked runtime plus ten hours) estimates at `$22.7218`, leaving
`$2.2782`; actual project billing is unsettled and the exact plan still requires current
pricing and cost preflight.

## Changes

- Replace the obsolete pre-execution 12-hour cumulative target with the owner's 20-hour
  cumulative target.
- Preserve the Terraform expiry guard of at most 12 hours per plan/instance; it is a
  separate safeguard and does not cap cumulative instance use across lifecycles.
- Recalculate the 20-hour all-in estimate, showing that it is above `$25`.
- Plan at most ten additional hours for the next batch, projecting 16h 00m 38s total
  under current assumptions; require an exact estimate before apply.
- Group clean-room, tenant, model-release, observability, profiling, incident, evidence,
  and teardown work into bounded blocks.
- Keep stop behavior explicit: if the cost or time plan is exceeded, terminate resources
  and leave incomplete acceptance gates open.
- Preserve the goal, backlog, manual guide, validation record, research notes, cost report,
  runbook, status, and execution journal as the project sources of truth.

## Acceptance criteria

- The 20-hour cumulative target is accurately recorded, and the separate per-instance
  12-hour expiry guard is not changed.
- The 20-hour conservative envelope is shown as `$26.82`, above the `$25` ceiling; no
  20-hour AWS apply is permitted under current assumptions.
- The ten-hour next-batch plan is described as an estimate, not settled billing or a
  guarantee; exact preflight remains mandatory.
- No acceptance criterion is marked complete merely to fit a runtime or cost estimate.
- No AWS resources are created for planning or documentation.
- Local documentation and whitespace validation pass; required PR CI and review pass
  before merge.

## Financial and security constraints

The `$25` ceiling remains binding unless the owner changes it in a separate explicit
instruction. Runtime extension does not authorize additional spend. No credentials,
account identifiers, raw plans/state, prompts, or completions are included.

## Validation

`make gpu-docs-validate` passed for 143 files after the runtime extension;
`git diff --check` passed. Final-head documentation validation passed. All six required PR checks passed in run `46515311654`.

## Remaining blocker

The full 20-hour estimate exceeds `$25`. Continue non-billable work and do not apply a
plan whose refreshed total plus reserve exceeds the ceiling. A 16-hour-class plan may fit
under current assumptions, but exact costs and settled project attribution remain
unverified.

## Acceptance status

**Accepted.** PR #148 merged as `21ae1e0` at 2026-11-30 21:25:34 UTC. All six required jobs passed in run `46515311654`. The source branch was deleted after merge verification.
