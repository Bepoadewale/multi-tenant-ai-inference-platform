# Ticket #183 — Record isolated invalid-model startup failure and recovery

## Objective

Run a bounded, isolated vLLM candidate startup using an unavailable model artifact,
verify that it fails without disturbing the active L4 champion, and independently
verify tenant admission and service recovery.

## Current state

**Accepted locally; documentation PR in progress.** The live AWS L4 drill passed on
2026-12-01. The candidate exited with `LocalEntryNotFoundError`; the temporary
container was removed; authenticated smoke passed; independent checks found zero
active leases, reservations, and queue entries for all three tenants and zero
gateway active/queue gauges.

## Design and safety boundary

- Use one temporary container from the pinned image already on the host.
- Disable network and model downloads.
- Use a deliberately nonexistent candidate model and low bounded startup settings.
- Keep the serving champion, gateways, Compose configuration, and Terraform state
  untouched.
- Remove only the temporary container via its `--rm` policy.
- Preserve raw command output and secrets privately; publish sanitized facts only.

## Commands and validation

- Read-only guarded host checks found the clean host at `34aff70`, one NVIDIA L4,
  13 running services, active expiry timer, healthy vLLM/gateway endpoints, and
  private `.env` mode 0600.
- SSM invocation `f571498c-02a4-4e07-9de4-5538171192a7` ran the candidate failure
  and full bounded authenticated smoke. The candidate exited status 1 in about
  12 seconds with `LocalEntryNotFoundError`; three tenant requests and one stream
  succeeded afterward.
- SSM invocation `6f610d6e-7cbd-4202-b066-88d952ae8c59` independently verified
  Redis leases, reservations, queue counters, and gateway gauges at zero and
  confirmed the champion and 13 services. Its metrics parsing passed; the evidence
  collector was initially missing exported identity variables.
- SSM invocation `88f1aa4a-e828-4354-8342-4191eeae7083` exported the required
  identity variables and captured the private sanitized host snapshot with
  directory mode 0700 and file mode 0600.
- `make gpu-docs-validate` and `git diff --check` will be run before PR publication.

## Troubleshooting history

- The first SSM command packaging failed locally due shell quoting and never reached
  AWS.
- A preflight used an outdated expected source SHA and failed closed; read-only
  diagnosis confirmed the actual host checkout at `34aff70`.
- A gateway probe used `/health` and received 404; the implemented gateway route is
  `/healthz`, which then returned 200.
- The first independent metrics parser had incorrect `awk` escaping. Redis cleanup
  values were already verified zero; the corrected parser verified gauge values.
- The evidence collector initially lacked exported host identity variables. The
  corrected command succeeded without any infrastructure or serving changes.

These failed checks are retained as troubleshooting evidence. They did not mutate
the host services or AWS infrastructure.

## Security and cost

The candidate ran with Docker network disabled and could not receive tenant
requests. No secret values, prompts, completions, model outputs, private logs, or
private `.env` values were committed. No Terraform operation, AWS resource change,
expiry renewal, or instance replacement occurred. The run fit within the existing
30 cumulative GPU-hour and $40 project limits.

## Evidence

- [Incident report](../gpu-lab/incidents/INCIDENT-GPU-INVALID-MODEL-STARTUP-001.md)
- [Sanitized execution summary](../gpu-lab/evidence/incidents/2026-12-01-invalid-model-startup-recovery.md)
- [Persistent goal](../goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md)
- [Execution journal](../gpu-lab/EXECUTION_JOURNAL.md)

## Outstanding work

This closes only the isolated missing-artifact startup scenario. A sequential
candidate deployment that exercises the release controller's rollback remains
separate and is still outstanding, along with human review and independent model
approval. Bounded GPU memory pressure, model-cache storage pressure, and retry
amplification also remain planned incidents.

## Acceptance

- [x] Actual failure observed on the real L4.
- [x] Candidate failure classified without publishing raw logs.
- [x] Temporary container removed automatically.
- [x] Champion and gateways remained healthy.
- [x] Authenticated inference and streaming passed after the failure.
- [x] Redis and gateway admission state independently verified clear.
- [x] Sanitized evidence and troubleshooting history recorded.
- [ ] CI and PR review complete.
