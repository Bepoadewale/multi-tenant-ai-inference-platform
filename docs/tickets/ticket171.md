# Ticket 171: Record and reconcile live request-concurrency evidence

## Objective

Publish a truthful, sanitized record of the merged PR #170 live request-concurrency
trial, independent cleanup verification, and related host deployment troubleshooting.

## Starting state

PR #170 was merged as `3bad66f` after all six required checks passed and its fresh
local clean-room sequence was recorded. The real L4 test then passed: one signed
research request completed through vLLM while a competing request was rejected by the
separate Redis-backed request-admission limit. Before this ticket, the persistent goal,
status table, and ticket #170 still said the live request-concurrency check was
outstanding.

## Changes

- Add a sanitized evidence report for the actual cross-gateway test and independent
  cleanup check.
- Update the goal, execution journal, validation record, implementation status,
  evidence manifest, and ticket #170.
- Preserve the failed guarded deployment and read-only diagnostic attempts and explain
  how they were corrected.
- Keep the remaining noisy-tenant, release, observability, incident, clean-room,
  teardown, cost, and learning work clearly marked as outstanding.

## Evidence and validation

- SSM drill `d4276805-4817-409c-bfa1-0c4a70ec8573`: one HTTP 200 vLLM inference with
  294 total tokens; one HTTP 429 rejected by `tenant_request_admission` with
  `tenant queue wait exceeded`.
- Independent SSM check `93794839-ecbb-48bf-960c-741233b6ae36`: 13 Compose services
  running, gateway/vLLM health HTTP 200, all tested Redis counters and both gateway
  active-request gauges zero, host source clean at `3bad66f`, and the guest expiry
  timer still at 19:40 UTC.
- PR #170 CI run `46656778515`: all six required jobs passed.
- `make gpu-docs-validate`: passed for 163 Markdown files.
- `git diff --check`: passed.

See `docs/gpu-lab/evidence/multi-tenancy/2026-12-01-request-concurrency-cross-gateway.md`
and `docs/gpu-lab/EXECUTION_JOURNAL.md` for the detailed evidence and chronology.

## Security, cost, and limitations

Only synthetic tenant requests were used; prompt and completion content was not
retained. Fresh tokens were generated with the existing Ed25519 key pair, whose hashes
were verified unchanged. Token material stayed in the private mode-0600 host file.
There was no Terraform mutation, instance replacement, expiry change, or new AWS
resource. The test used one shared L4 host; it does not prove sustained-load capacity,
physical GPU isolation, high availability, or production reliability. Settled AWS
billing is unavailable; the existing $40 cap, 30-hour planning ceiling, and 19:40 UTC
expiry remain in force.

## Outstanding work

Run the bounded noisy-tenant overload and queue-protection test. Continue the governed
release workflow only with the required human review and independent approval. Finish
remaining dashboard/trace and telemetry evidence, incident drills, the GPU clean-room
reproduction, evidence export, scoped teardown, independent resource-absence checks,
cost reconciliation, and final educational deliverables.
