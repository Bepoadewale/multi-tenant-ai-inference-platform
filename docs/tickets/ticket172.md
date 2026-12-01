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
project-scoped cleanup passed. This validates the local CPU package only. At that stage, the AWS noisy-tenant run remained pending; its live result is recorded below. The initial run is recorded in the governance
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
real GPU traffic. The review thread is resolved against the source change. At that stage, the live noisy-tenant gate remained open; the later L4 result below closes it.

## Review follow-up: initialize tenant gauge series at gateway startup

A second current-head review found that active gauges are labeled lazily. On a fresh
stack, a tenant with no prior traffic on gateway 8082 has no Prometheus series there;
a strict missing-metric check would abort before the test. The gateway now initializes
active-request and queue-depth gauges to zero for each configured tenant during service
startup. A focused test scrapes the registry and verifies every configured tenant has
both zero-valued samples. The focused tenant suite passes 22 tests with Ruff/format
checks clean. At that stage, the gateway initialization change awaited current-head CI and review; the later CI/review and live result are recorded below.

## Current-head CI result and review status (2026-12-01 15:40 UTC)

The fix initializes active-request and queue-depth gauge samples for every configured tenant on each gateway at startup. A registry scrape test verifies the expected zero-valued samples. The focused tenant suite passes 22 tests, and Ruff/format checks pass. Exact PR head `74822f43d00791f234fb8d927d3eb59a986477fa` passed all six required GitHub Actions jobs in run [46680518866](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46680518866), including the fresh-runner `local-e2e` clean-room job. The metric-initialization finding was fixed and resolved. Fresh Codex review found no major issues, the PR merged as `71964c4`, and the live result is recorded in the closeout below.


## Live L4 result and closeout (2026-12-01)

PR #172 passed all six checks on final head `c606b2585b66e248aaaa2964a5f6b933f5dfb9f5` in run [46682511851](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46682511851), received a fresh Codex review with no major issues, and merged at 15:51:04 UTC as `71964c487c2089b7ce0d3622e8f8adf52d6b6016`.

A guarded deployment updated the host from `3bad66f` to the merged source. The first deployment operation stopped before Compose changed any service because a remote Python source-pin update had a quoting error; the corrected deployment completed in 13 seconds. Before the test, all 13 Compose services were running, gateway 8081/8082 and vLLM health returned HTTP 200, the L4 was visible, the mode-0600 synthetic token file was valid, and Redis/gateway admission state was zero.

The bounded SSM trial `5acf9e1b-2c18-48d8-818a-a104f3e9085d` ran from 16:04:41.959 to 16:04:53.959 UTC and returned `passed=true`. Research through gateway 8081 returned HTTP 200 with 655 total tokens. The competing research request through gateway 8082 returned HTTP 429 from `tenant_request_admission` with `tenant queue wait exceeded`. Customer-support through gateway 8082 returned HTTP 200 with 77 total tokens while both tenant gauges overlapped; support completed before research. The helper saved no prompt or completion content.

Independent SSM operation `40e626b0-1966-48d1-bd93-31eaa1218f51` completed at 16:06:36 UTC. It found all 13 services healthy, source/pin at the merged commit, all 10 inspected Redis counters zero, and all four gateway active gauges zero. The machine-readable result is [`2026-12-01-noisy-tenant-live.json`](../gpu-lab/evidence/multi-tenancy/2026-12-01-noisy-tenant-live.json); the incident report is [`2026-12-01-noisy-tenant-fairness-drill.md`](../gpu-lab/evidence/incidents/2026-12-01-noisy-tenant-fairness-drill.md).

This closes the bounded logical admission and cross-tenant serviceability acceptance criterion. It does not show physical GPU isolation, sustained-load fairness, high availability, or production reliability. At 16:09 UTC the L4 remained under the enabled 19:40 expiry. The $40 cap and 30-hour plan remain binding; Cost Explorer had no December project-tag row and settled billing was unavailable.
