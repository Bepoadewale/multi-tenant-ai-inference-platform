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

- Start exactly two simultaneous signed `research` requests and one signed
  `customer-support` request across gateway ports 8081 and 8082.
- Require one research HTTP 200, one research HTTP 429 from
  `tenant_request_admission`, and one customer-support HTTP 200 from the real vLLM
  backend.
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

The live result must independently demonstrate the two research outcomes and the
customer-support success while proving all checked counters and gauges return to zero.
If capacity, rather than tenant request admission, produces the rejection, or the
second tenant fails, record the real failure and keep this gate incomplete.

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

Source review found that a missing `inference_gateway_active_requests` sample was
being treated as zero, which could falsely report clean gateway state. The helper now
fails closed when the metric is absent; two tests distinguish a missing sample from an
observed zero. The focused tenant helper suite passes 17 tests, and Ruff plus format
checks pass. This fix is prepared locally and needs to be committed, pushed, and
validated by new-head CI before any merge or live test. No AWS operation occurred.
