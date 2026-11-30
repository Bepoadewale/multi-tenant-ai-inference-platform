# Ticket 150 — Add three bounded GPU incident scenarios

## Objective

Add three interview-relevant fault scenarios to the incident plan so they are prepared
before the next GPU batch: missing GPU access inside a container, bounded model-cache
storage pressure, and retry amplification.

## Current state

The GPU Terraform root is destroyed and no GPU is running. Tracked L4 runtime is
6h 00m 38s; the `$25` project spending ceiling remains. PR #148 changed the cumulative
runtime target to 20 hours, but its current conservative full-duration estimate is
`$26.82`. PR #149 merged as `4b27fce`. Eight GPU-backed incident scenarios were already
planned; this package adds three more. None of these three has been executed.

## Research and design

- Keep the container test to a one-shot negative control and corrected launch flag;
  do not alter the host driver or Docker daemon.
- Bound storage pressure to an isolated, explicitly size-limited temporary filesystem
  or test volume with synthetic data. Do not fill EBS or the persistent model cache.
- Measure retry amplification against a test-only slow or failing backend, or a
  separately reviewed bounded L4 exercise. Track original requests, attempts, queue
  depth, and Redis reservations. Verify state settles and inference recovers.
- The earlier 10-hour GPU batch breakdown predates these additions. It is not a
  validated estimate for the expanded plan; refresh full cost and duration before
  scheduling the GPU-backed checks.

## Changes

- Added the three procedures and truthful evidence boundaries to the incident
  response handbook.
- Added the scenarios and cost/time re-estimation gate to the implementation backlog.
- Updated current status, persistent goal, execution journal, and documentation index.
- Updated the batch runbook to mark its 1.25-hour incident block as a baseline only.

## Acceptance criteria

- The three scenarios include safe boundaries and independent recovery checks.
- Documentation states clearly that the drills are planned, not executed.
- The prior 10-hour plan is not presented as validated for the expanded incident list.
- No GPU instance or AWS resource is created or changed by this documentation package.
- Documentation link checks and `git diff --check` pass; PR checks pass before merge.

## Validation

- `make gpu-docs-validate` passed for 145 Markdown files.
- `git diff --check` passed.
- All six required CI checks passed in run `46519178357`.
- Automated review found no issues on the implementation commit.
- PR #150 merged as `eade3a6` on 2026-11-30; its source branch was deleted.

## Security and financial considerations

All three drills are bounded. Storage pressure does not fill persistent disks; container
visibility testing does not change host configuration; retry testing uses synthetic
requests only. The $25 ceiling remains binding. Do not apply a GPU plan unless fresh
costs fit the existing authorization or the owner changes it.

## Evidence

No execution evidence is collected by this documentation-only ticket. The planned
procedures must be recorded as real incidents only after observed failure and recovery.

## Outstanding work

- Resolve PR CI and review feedback, then merge through the pull request workflow.
- Prepare and cost the incident batch before any future GPU execution.

## Acceptance status

**Accepted.** The procedures are documented; execution and evidence remain pending for
the future GPU batch.
