# Ticket 172: Bound noisy-tenant queue and cross-tenant service check

## Objective

Prepare a guarded single-L4 test showing that the `research` tenant cannot consume
unbounded request concurrency and that `customer-support` can still get a response
during the same short overlap.

## Current state

PR #170 merged the gateway ordering fix and proved one admitted research request plus
one research request-admission rejection across the two gateways. That test did not
include another tenant, so it did not prove that the noisy tenant left service for a
second tenant. This ticket adds a separate fixed-size test; it does not claim live
results before the AWS run.

## Proposed trial

- Start one long, bounded signed `research` request on gateway 8081 and observe its
  active-request gauge before proceeding.
- While that request is still active, send a second signed `research` request through
  gateway 8082 and require HTTP 429 from `tenant_request_admission`.
- Then send a signed `customer-support` request through gateway 8082. Require HTTP 200
  from vLLM and observe both research and customer-support active gauges above zero
  during that request, proving real overlap rather than eventual recovery.
- Check research and customer-support lease, reservation, request-queue, tenant GPU
  allocation, shared GPU allocation/queue, and both gateway active-request gauges
  before and after the trial.
- Enforce bounded response sizes, timeouts, request count, and explicit operator
  confirmation. Never flush Redis or retain prompt/completion content.

## Validation plan

Add unit coverage for the expected outcomes, a GPU-slot rejection being insufficient
evidence, a failed second-tenant request, and stale admission state. Run focused tests,
Ruff, shell syntax checks, Make dry-run, local docs validation, repository CI, and a
fresh-runner clean-room cycle. Keep the live phase pending until the PR is merged and a
fresh AWS/host/expiry/cost preflight passes.

Initial local validation is complete: 15 focused tenant helper tests passed, Ruff
passed, the shell syntax check passed, the Make dry-run selected the guarded host
wrapper, 164 Markdown files passed link validation, and `git diff --check` passed.
`make verify` passed Ruff and the full suite (357 passed, 2 skipped), then stopped at
the audit stage because the retained Python 3.14 virtual environment does not contain
`pip_audit`. Do not remove or recreate that environment; the fresh GitHub runner uses
the repository's Python 3.12 dependency set. No AWS or L4 operation has run for this
ticket.

## Security, cost, and limitations

The test uses synthetic identities on one existing L4 host and creates no AWS
resources. It does not provide physical GPU isolation, sustained-load capacity,
high availability, or production reliability. The helper refuses to start if earlier
admission state is not zero and never runs an open-ended load generator.

## Acceptance criteria

The live result must independently demonstrate one admitted research request, one
request-admission rejection while the first request is still active, and a
customer-support vLLM response while both tenant active gauges overlap. It must also
prove all checked counters and gauges return to zero afterward.
If capacity, rather than tenant request admission, produces the rejection, if
customer-support only succeeds after research completes, or if any counter remains
nonzero, record the real failure and keep this gate incomplete.

## CI clean-room results (2026-12-01)

PR #172 initial head `72c4a089eb07b0fe6734dcdbb5503a341017ca30` passed all six required
jobs in GitHub Actions run [46666467346](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46666467346).
The fresh Ubuntu 24.04 `local-e2e` job ran `make install`, `make bootstrap-local`,
`make smoke`, `make demo-flagship`, `make verify`, and `make clean-local`; the
project-scoped cleanup passed. This validates the local CPU package only. The AWS
noisy-tenant run remains pending. The initial run is recorded in the governance
validation ledger and evidence manifest. After that record was added, current head
`8b5fe9bb2344ffb06cf6d5ba62493146bf98da7c` also passed all six checks, including a
second clean-room cycle in
[46668274457](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46668274457).
Both runs are recorded. PR #172 is now ready for review; merge and live AWS execution
remain pending.

## Review follow-up: require the active-request metric

Source review first found that a missing `inference_gateway_active_requests` sample was
being treated as zero, which could falsely report clean gateway state. That was fixed
with tests distinguishing a missing sample from an observed zero. A follow-up Codex
review found the simultaneous client start did not prove the second tenant was served
while research remained active. The prepared revision now waits for the first
research gauge, tests the research rejection, observes both tenant gauges active while
the customer-support request is in flight, and requires support to complete before
the research request. The focused tenant helper suite now passes 21 tests with Ruff
and formatting clean. The overlap revision is local and
needs publication, review, and current-head CI; no AWS operation has occurred.

## Temporal-overlap revision CI (2026-12-01)

The exact revised source at head `0b6f05f529db0d928376b5345ca930d0c3bd904c` passed
all six required jobs in run
[46675904491](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46675904491).
The fresh-runner `local-e2e` job completed install, bootstrap, smoke, flagship,
verification, and scoped cleanup. This does not exercise the helper against AWS or
real GPU traffic. The review thread is resolved against the source change. The live
noisy-tenant acceptance gate remains open.

## Review follow-up: initialize tenant gauge series at gateway startup

A second current-head review found that active gauges are labeled lazily. On a fresh
stack, a tenant with no prior traffic on gateway 8082 has no Prometheus series there;
a strict missing-metric check would abort before the test. The gateway now initializes
active-request and queue-depth gauges to zero for each configured tenant during service
startup. A focused test scrapes the registry and verifies every configured tenant has
both zero-valued samples. The focused tenant suite passes 22 tests with Ruff/format
checks clean. This gateway initialization change is local and needs current-head CI
and review before the live test. No AWS operation occurred.

## Current-head CI result and review status (2026-12-01 15:40 UTC)

The fix initializes active-request and queue-depth gauge samples for every configured tenant on each gateway at startup. A registry scrape test verifies the expected zero-valued samples. The focused tenant suite passes 22 tests, and Ruff/format checks pass. Exact PR head `74822f43d00791f234fb8d927d3eb59a986477fa` passed all six required GitHub Actions jobs in run [46680518866](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46680518866), including the fresh-runner `local-e2e` clean-room job. The metric-initialization review finding is fixed in code and its inline thread is resolved; request fresh review on the current head. This is local/CI evidence only: the AWS noisy-tenant trial has not run, and no cloud operation was performed for this fix. Refresh live host, AWS identity, expiry, runtime, and cost before attempting it.
