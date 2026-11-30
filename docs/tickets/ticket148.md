# Ticket 148 — Plan the remaining GPU batch under the runtime target

## Objective

Update the GPU runbook to reflect work already completed and prepare one consolidated
remaining GPU batch that targets less than 12 cumulative L4 instance-hours.

## Current state

PR #147 merged as `784f844` after six required CI checks passed. It corrected current
cost/status summaries and, following review, records four L4 instance lifecycles.
Tracked runtime is 6h 00m 38s; the compute-only estimate is `$4.84`. The GPU root is
destroyed.

The earlier runbook's ten-hour batch was prepared before any GPU execution; using it
unchanged would put the total above 12 hours.

## Changes

- Replace the obsolete ten-hour remaining allocation with seven grouped work blocks
  totaling a 5.5-hour target.
- Set a projected total of 11h 30m 38s, leaving 29m 22s below the 12-hour target.
- Map remaining clean-room, tenant, evaluation/release, observability, profiling,
  incident, evidence, and teardown work into the blocks.
- State clearly that the plan cannot guarantee all acceptance criteria fit; stop at the
  target, retain honest partial evidence, and keep incomplete gates open.
- Record cost-only planning arithmetic (`$4.43` for 5.5h; about `$9.26` cumulative) as
  estimates, not settled AWS charges.
- Update persistent status after PR #147.

## Acceptance criteria

- Current tracked runtime, instance count, and compute estimate agree with execution
  evidence: four L4 instances, 6h 00m 38s, `$4.84` compute-only.
- Remaining planned runtime is mathematically below 12 cumulative hours and leaves a
  stated reserve.
- Every remaining workload has a bounded block and output, with honest stop behavior.
- No acceptance criterion is marked complete merely to fit the time target.
- No AWS resources are created for planning or documentation.
- Documentation links and whitespace validation pass; current-head CI passes before
  merge.

## Risks and limits

The model pull, provisioning, troubleshooting, reboot, or incident recovery may take
longer than planned. If so, the host must be stopped and destroyed at the approved
ceiling. The `$25` project spending limit and evidence requirements take priority over
finishing every drill in one run. The plan does not establish actual costs or guarantee
that all remaining work fits.

## Validation

`make gpu-docs-validate` passed: local Markdown links and heading fragments are valid
in 143 files. `git diff --check` passed. PR #148 is open; required checks, review, and
merge remain pending.

## Acceptance status

**In progress.**
