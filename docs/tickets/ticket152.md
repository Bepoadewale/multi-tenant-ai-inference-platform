# Ticket 152 — Reconcile current AWS cost and project resource state

## Objective

Capture a current, read-only AWS snapshot before preparing another GPU batch. Record
the actual quota, Terraform root, instance inventory, retained shared resources, and
Cost Explorer limits without exposing account identifiers or raw state.

## Current state

- The 4-vCPU On-Demand G/VT quota is applied in `us-east-1`; request history is
  `CASE_CLOSED`.
- No project-tagged instance in pending, running, stopping, or stopped state was
  returned by EC2 in `us-east-1`.
- The remote GPU state contains zero managed resource instances. The GPU expiry
  schedule group is absent.
- The shared state bucket, active DynamoDB lock table, and `$10` account notification
  Budget remain intentionally retained.
- Resource Groups Tagging API returns two tagged EC2 instance ARNs that EC2
  `DescribeInstances` and `DescribeTags` do not return. This discrepancy is unresolved.
- Follow-up at 22:26 UTC queried each indexed ARN through EC2 in its encoded region;
  both calls returned empty instance lists without an AWS error, while the tag index
  still returned two records. This is evidence of the mismatch, not its root cause.
- November Cost Explorer data is estimated: around `$25.02` account-wide, including
  unrelated services, and `$0.94` under the project tag. The project-tag amount appears
  only on Nov 30 and is inconsistent with the tracked `$4.84` GPU compute estimate.
- Tracked L4 use is 6h 00m 38s. The `$25` project cap and 20-hour cumulative runtime
  target remain unchanged. The `$26.82` estimate for 20 hours is not apply-ready.

## Changes

- Added sanitized evidence at `docs/gpu-lab/evidence/cost/2026-11-30-aws-state-and-cost-refresh.md`.
- Updated the current cost report, evidence manifest, persistent goal, implementation
  status/backlog, risk register, execution journal, manual reproduction guide, interview
  guide, and in-progress final report.
- Kept raw state and account service detail out of public Git.

## Acceptance criteria

- Current state comes from authenticated read-only AWS queries.
- The remote GPU state is summarized without saving or printing raw state.
- Estimated account cost and project-tag cost are distinguished from settled billing.
- The Tagging API / EC2 API mismatch remains visible and is not falsely called cleaned
  up or live infrastructure.
- The $25 ceiling remains binding; no plan is applied and no GPU is launched.
- Documentation links and formatting validate; PR checks pass before merge.

## Validation

- `make gpu-docs-validate` passed for 147 Markdown files.
- `git diff --check` passed.
- PR CI and review remain pending.

## Security and financial considerations

No credential, account identifier, raw state, plan, or exact account service breakdown
is included in the evidence. All AWS requests were read-only. Cost Explorer values are
estimated and cannot prove settled project spend. Do not start GPU work until the
current project cost and expanded batch estimate fit the authorized ceiling.

## Outstanding work

- Validate the documentation, open the focused PR, resolve review/CI, and merge.
- Reconcile the two stale EC2 Tagging API references before claiming full resource
  inventory agreement.
- Refresh the complete remaining GPU execution estimate.

## Acceptance status

**In progress.**
