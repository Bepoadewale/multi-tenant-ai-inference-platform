# Ticket 154 — Cost-feasible GPU batch planning refresh

## Objective

Replace the outdated ten-hour GPU batch estimate with a transparent planning scenario
that includes time allowance for the three incident drills added by PR #150. Keep the
20-hour cumulative runtime target distinct from the $25 project cost ceiling.

## Current state

- Tracked GPU runtime is 6h 00m 38s across four L4 lifecycles.
- The conservative 20-hour estimate is `$26.8196`, above the `$25` ceiling.
- The latest Cost Explorer project-tag amount is `$0.9426` estimated and does not
  reconcile with `$4.84` compute-only arithmetic. Settled project billing is not
  available.
- A 23:02 UTC read-only recheck returned `$0.942552`, `Estimated=true`, across four
  service groups; it does not change the billing limitation above.
- Read-only Budget calls confirmed a `$10` USD cost Budget with no filters, actual
  notifications at 50%, 80%, and 100%, and one owner-matching email subscriber per
  threshold. The address is not stored here. All three notifications were `ALARM`; the
  Budget remains alert-only, not a hard spending stop.
- No GPU instance is running; the GPU Terraform root is destroyed.
- The three added incident drills have not been executed.

## Proposed planning scenario

The prior runbook allocated 10 more instance-hours but did not include a time allowance
for the three added drills. Add one hour for those three drills, bringing the remaining
planning ceiling to 11 hours. Under the current assumptions this is 17h 00m 38s
cumulative and `$23.7489` estimated all-in, leaving `$1.2511` under the ceiling.

This remains an unvalidated time estimate. It does not guarantee all remaining gates
fit, prove billing completeness, or authorize an apply. A fresh identity, state,
capacity, exact-plan, expiry, and cost preflight remains mandatory.

## Changes

- Refresh the GPU batch runbook and cost report, preserving the 20-hour and $25 limits.
- Correct the old Cost Explorer statement that the latest project-tag query returned no
  rows; the 22:04 UTC capture returned `$0.9426` estimated.
- Update the persistent goal, implementation status/backlog, and journal.

## Acceptance criteria

- The eleven-hour arithmetic and formula are reproducible.
- The three added drills receive an explicit but clearly unvalidated allowance.
- The document does not claim the complete workload will fit or that the cost is billed.
- The existing 20-hour target and $25 hard ceiling remain separate and binding.
- Documentation links and formatting validate; PR checks pass.

## Validation

- `make gpu-docs-validate` passed for 149 Markdown files.
- `git diff --check` passed.
- A local Python calculation reproduced `$23.7489` total and `$1.2511` modeled
  headroom from the formula; no AWS billing data was changed or treated as exact cost.
- PR CI and review are pending.

## Security and financial considerations

This package is non-billable and documentation-only. No AWS calls, Terraform plans,
resource mutations, credentials, or raw billing artifacts are required. Do not apply a
GPU plan if its refreshed all-in estimate exceeds `$25`.

## Outstanding work

- Validate the cost formula and documentation links.
- Open a focused PR and resolve CI/review.
- Before a later GPU run, prepare all remaining scripts and validate that the exact
  cost plan fits the authorized ceiling.

## Acceptance status

**In progress.**
