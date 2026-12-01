# Ticket 167 — Verify shared tenant concurrency across the live gateways

## Objective

Add a guarded, bounded check that proves a research tenant's admission quota is
shared by both gateway replicas through Redis, then verify request state is released.

## Starting state

- PR #166 merged as `84f44b1`; the current project platform source on the L4 is
  `7162f42`.
- One NVIDIA L4 is shared by two gateway containers and one Redis service. Both
  gateways share the same Redis-backed tenant admission state.
- The `research` tenant has one logical GPU-capacity slot, a request concurrency
  limit of one, and a bounded wait queue. The gateway checks shared GPU-capacity
  admission before the request-concurrency ledger. These are logical controls, not
  hardware isolation.
- The project runtime and spend ceiling remain 30 cumulative L4 hours and $40.
  The currently configured Scheduler and guest expiry is 19:40 UTC; this package
  does not change the expiry or provision infrastructure.

## Implementation

- Add `scripts/gpu_ec2_tenant_concurrency.py`, which requires explicit confirmation,
  validates the exact host and one L4, reads only the owner-only research identity,
  and sends two simultaneous bounded requests through ports 8081 and 8082.
- Require exactly one vLLM-backed success and one rejection from either the tenant
  GPU-slot quota or tenant request-concurrency queue. Report which layer applied.
- After the requests finish, check Redis active leases, request reservations, and
  queued count, plus the active-request gauge on each gateway.
- Add the guarded `make gpu-ec2-tenant-concurrency` command and document how to run
  and interpret the result.
- Keep response text and authorization material out of results.

## Acceptance criteria

- [x] Ten local tests validate success/rejection shape, both admission layers,
      zero-state checks, known quota categories, omission of unknown response text,
      and separate bounded inference/metrics response sizes.
- [x] Static shell, lint, and documentation checks pass.
- [x] Live L4 run admits exactly one request and rejects the other at the shared
      tenant GPU-slot capacity layer across gateway replicas.
- [x] The helper verifies request and capacity Redis state plus both gateway active
      gauges return to zero.
- [x] Sanitized evidence is captured and indexed. This is expected quota behavior,
      not an application incident.
- [ ] PR checks and review pass; merge and verify the merge commit.

## Commands and validation

- `bash -n scripts/gpu-ec2-host-action.sh` — passed.
- `./.venv/bin/pytest -q gateway/tests/test_gpu_ec2_tenant_concurrency.py` — ten
  tests passed after addressing automated review findings.
- `./.venv/bin/ruff check scripts/gpu_ec2_tenant_concurrency.py gateway/tests/test_gpu_ec2_tenant_concurrency.py` — passed.
- `make gpu-docs-validate` and `git diff --check` — to be rerun after evidence is
  added.

## Security, privacy, and cost

- The helper refuses an identity file with group/other permissions and uses the
  existing exact account, instance, region, instance-type, and L4 guard.
- The API responses are bounded. The script reports status and usage only and does
  not store prompt or completion text.
- The workload contains two requests with a 256-token output ceiling. It must be
  stopped if response cleanup cannot be verified. No AWS resource, model, or host
  expiry change is part of this ticket.

## Remaining work

Run the helper on the current L4 host after rechecking account, instance, Scheduler,
guest timer, and Terraform state. Record the exact run and result here and in the
execution journal. If the workload fails, preserve the real failure and investigate
before retrying.

## Initial live attempt and recovery

- **SSM operation:** `ab74dafc-8cde-4ff2-a3cb-0f810183834a` failed with a generic
  `RuntimeError`. The script did not include HTTP statuses in its error output, so
  this attempt cannot establish whether requests were both admitted or a different
  condition failed. It is recorded as an unsuccessful test-helper run, not a proven
  application failure.
- The helper's exit trap restored the host checkout to `7162f42`. A separate
  read-only check (SSM operation `105fc833-b065-4791-a6a0-e036fb865160`) confirmed
  the L4 host guard and source commit, with Redis active leases `0`, reservations
  `0`, and no queued count. Its final metrics-print command failed at shell/Python
  quoting before it could read gateway counters; no service or data was changed.
- The test helper now reports only the observed HTTP statuses and bounded quota
  reason when its assertion fails. It still excludes response content, tokens, and
  credentials. Re-run only after the updated commit is checked out and readiness is
  confirmed. Verify cleanup again even if the expected status pair is not observed.
- **Updated live attempt:** SSM operation `50525902-89dd-47bd-9d76-5dda0a751701`
  reached response validation after cleanup and observed exactly one HTTP 200 and one
  HTTP 429. The 429 did not match the helper's initial expected categories, so the
  test failed. The previous helper version classified it generically and did not
  preserve the exact category. It is not counted as passing evidence.
- A command-construction syntax error happened locally before the next SSM request was
  sent; it made no host change. The follow-up code maps known gateway rejection
  details to a small safe category list so the next bounded run can identify whether
  the rejection came from request rate, token quota, or the concurrency queue without
  logging response text.
- Source review found that the gateway first calls its Redis-backed shared GPU-slot
  capacity service, then calls the separate tenant request-concurrency limiter. That
  first capacity check can reject the second request before the request-concurrency
  ledger runs. The exact live 429 reason remains unknown; the helper now tracks both
  Redis ledgers and recognizes the capacity service's documented rejection reasons.
  A capacity-slot rejection proves cross-gateway shared capacity quota behavior but
  must not be described as proof that the separate request-concurrency limiter fired.

## Successful shared-capacity run (2026-12-01 11:19 UTC)

- Before the run, the AWS account matched the project backend, the remote state had
  14 managed resources and two data-source records, one running L4 was in
  `us-east-1b`, SSM was Online, and the enabled Scheduler target matched the instance
  and the 19:40 UTC expiry.
- SSM operation `41a31852-7a67-4b6e-976f-1a9c74804149` completed successfully using
  helper commit `1fff1f9` while the platform services remained at source `7162f42`.
- Two simultaneous research-tenant requests crossed ports 8081 and 8082. Port 8081
  received HTTP 429 from `simulated GPU tenant capacity quota exceeded`; port 8082
  returned HTTP 200 from the real `vllm-single-l4` backend and reported 294 total
  tokens.
- All six Redis state counters and both gateway active-request gauges were zero after
  completion. The helper restored the host checkout to `7162f42` through its exit
  trap. No model, service deployment, Terraform state, or expiry changed.
- Sanitized evidence is in
  `docs/gpu-lab/evidence/multi-tenancy/2026-12-01-cross-gateway-quota-success.*`.
  This proves one bounded shared GPU-slot quota case. The GPU-slot capacity service
  runs first, so the separate request-concurrency ledger still has not been
  independently shown to reject a live request.

## Automated review findings and fixes

- The reviewer noted that Prometheus metrics can exceed the helper's 16 KiB inference
  response bound. The code now applies a separate 2 MiB bound to `/metrics` while
  preserving the 16 KiB inference bound.
- The reviewer noted that pool-wide queue exhaustion is not proof of a tenant limit.
  Pool queue-full and pool queue-wait responses are now rejected as inconclusive; only
  a tenant GPU-slot quota or tenant request-concurrency reason can satisfy the test.
- Ten focused tests pass, including regression coverage for both findings.
