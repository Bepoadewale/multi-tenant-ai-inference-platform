# Ticket 164 — Record live cancellation recovery evidence

## Objective

Close the live validation gate for PR #163 by deploying its merged gateway source on
the authorized L4, verifying cancellation outcome accounting on both gateway replicas,
and retaining sanitized evidence with current project status.

## Starting state

- PR #163 merged as `7a5a8ce` after all six required checks passed. The first
  local-e2e attempt failed in the sandbox-control demo; rerunning only that job
  passed.
- The same `g6.xlarge` in `us-east-1b` remained running with SSM online and an exact
  `19:40 UTC` expiry.
- Host checkout and private `GPU_SOURCE_COMMIT` matched the prior merged source
  `d81fb8b`.
- Earlier authenticated cancellation traffic released active gauges and Redis leases
  but failed to increment either a success or cancellation outcome.

## Changes and execution

- Fast-forwarded the clean host checkout to PR #163 merge commit
  `7a5a8ce9fa69a075e82854ad4580aef38bcea3b8` and updated only the private
  `GPU_SOURCE_COMMIT` value.
- Ran guarded `make gpu-ec2-deploy`. Gateway-1, gateway-2, and MLflow rebuilt; both
  gateways and vLLM returned readiness HTTP 200.
- Refreshed synthetic identity tokens with the existing Ed25519 key. Verified the
  private-key digest did not change and the token file remained mode 0600. No secret
  value was printed or retained.
- Ran the bounded repository cancellation helper for four iterations. Streams through
  gateway ports 8081, 8082, 8081, and 8082 each returned HTTP 200, recorded the
  cancelled outcome, and released the active gateway request and shared Redis lease.
- The helper's normal post-cancellation inference returned HTTP 200.
- Added sanitized result evidence at
  `docs/gpu-lab/evidence/incidents/2026-12-01-cancel-outcome-live-pass.json`.

## Troubleshooting and failures

- The first token-refresh command expected `.venv/bin/python`, which is absent on the
  host. It failed before changing tokens. A read-only SSM check showed system Python
  had the necessary identity packages; the retry used `/usr/bin/python3`.
- A local attempt to run the full flagship demo failed before startup because Docker
  Desktop was not running; no containers were changed.
- The initial PR #163 local-e2e job returned HTTP 500 in the sandbox-control demo.
  The other five required jobs passed. Rerunning the failed job passed in 5m14s; no
  unrelated code change was made.

## Security, cost, and scope

- No Terraform apply, destroy, expiry extension, or security-group change occurred.
- The same instance remains under its current 19:40 UTC Scheduler and guest expiry.
- No prompts, completions, signing key, bearer token, AWS account ID, or instance ID
  were committed.
- At 09:12 UTC, tracked L4 runtime was approximately 13h15m and compute-only
  arithmetic approximately `$10.67`. The existing 30-hour all-in model is `$37.0912`
  under the `$40` ceiling. A rough 40-hour model is `$49.45`; clarification on the
  corresponding `$50` limit is pending. No additional runtime was authorized or
  applied by this ticket.

## Acceptance

- [x] PR #163 passed all required CI checks and merged.
- [x] The host checkout and private source pin match the merged commit.
- [x] Guarded deployment completed and gateway/vLLM readiness passed.
- [x] Four real cancelled streams across both replicas recorded outcomes and released
      active and shared lease state.
- [x] Normal inference succeeded after cancellation.
- [x] Sanitized evidence and current status documents were updated.

This ticket closes the live cancellation validation package. Candidate rejection,
independent release approval, rollback, remaining incident drills, project teardown,
and final educational deliverables remain open under the main goal.
