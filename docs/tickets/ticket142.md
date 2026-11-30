# Ticket 142 — Add three bounded GPU incident scenarios

## Objective

Add interview-relevant failure scenarios to the project's planned GPU incident work:

1. A noisy synthetic tenant reaches its quota and bounded queue limit while another
   tenant remains able to make a request.
2. One gateway replica stops while the other continues to serve, followed by recovery
   of both replicas.
3. The EC2 host reboots through Systems Manager, followed by GPU, application, and
   monitoring recovery.

These are plans, not executed incidents. The single-host gateway check must not be
described as high availability.

## Current state

PR #141 is merged as `aecc98e`; no other PR was open at the time this package began.
The current branch is `codex/gpu-final-evidence-followup`. A fresh single-L4 Terraform
root is applied in `us-east-1c`; its `g6.xlarge` is stopped between work sessions, but
the Terraform resources remain. The manual NVIDIA driver `580.196.11` and CUDA Toolkit
`13.0.3` install was verified on that host. The live Redis outage, Prometheus alert,
and recovery are already recorded in the [GPU Redis incident report](../gpu-lab/incidents/INCIDENT-GPU-REDIS-001.md).

## Relevant research and design

The incident handbook already requires bounded fault injection, a prepared recovery
path, synthetic requests, safe log handling, and separate symptom/root-cause records.
The three added checks use the existing shared Redis admission state, the two
loopback-only FastAPI gateways, and the project's Systems Manager access. They add no
AWS services or persistent public endpoints.

## Implementation tasks

- [x] Add the three scenarios and safe boundaries to the incident response handbook.
- [x] Add them to the ordered Phase 10 implementation backlog.
- [x] Record that they are planned and have not been executed.
- [ ] Execute each scenario in a bounded L4 session when the remaining cost, expiry,
  and runtime checks permit.
- [ ] Capture real logs, metrics, alerts, recovery times, and evidence references.
- [ ] Write one incident report per executed scenario and update the goal/status.

## Acceptance criteria

- Documentation names each failure, safe test boundary, and independent recovery
  checks.
- No proposed drill is presented as actual execution.
- The gateway replica drill explicitly states both replicas share one host and do not
  provide high availability.
- Later execution is authorized by the existing cost/runtime gates and includes real
  failure and recovery evidence.

## Commands and validation

- Read `docs/gpu-lab/INCIDENT_RESPONSE_HANDBOOK.md` and
  `docs/gpu-lab/IMPLEMENTATION_BACKLOG.md` to align the scenarios with current plans.
- Updated the handbook, backlog, implementation status, persistent goal, execution
  journal, cost report, evidence manifest, and sanitized host evidence. `git diff
  --check` passed and referenced incident/evidence files exist. Required PR CI is
  pending for current head `3e00d44`.
- No new tests were added or run for this documentation-only package.

## Issues and decisions

- The local cancellation drill does not prove cancellation against live vLLM. Keep it
  open until a bounded GPU-backed request confirms reservations are released.
- Do not kill the host driver, fill the root disk, or run unbounded load. They add risk
  without improving the three requested interview scenarios.
- A surviving gateway on the same EC2 host demonstrates process-level fallback only;
  it does not demonstrate host-level availability.

## Security and cost

- Use only synthetic tenant identities and requests; do not retain prompts, outputs,
  tokens, or private endpoints in public evidence.
- The drills add no infrastructure. If executed, use the existing single L4, exact
  expiry, one-instance limit, and $25 total project ceiling. Stop paid compute during
  non-GPU work and destroy project resources after the final batch.

## Evidence and outstanding work

- Documentation changes: `INCIDENT_RESPONSE_HANDBOOK.md`,
  `IMPLEMENTATION_BACKLOG.md`, `IMPLEMENTATION_STATUS.md`, the persistent goal, and
  `EXECUTION_JOURNAL.md`.
- Actual Redis failure evidence remains in the [GPU Redis incident report](../gpu-lab/incidents/INCIDENT-GPU-REDIS-001.md).
- All three newly added scenarios remain outstanding pending GPU execution.

## Final acceptance status

**Documentation package: complete after required PR checks pass. Incident execution:
open.**
