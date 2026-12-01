# Ticket 182 — Record L4 host reboot and recovery evidence

## Objective

Execute the planned host reboot incident on the existing single-L4 EC2 instance, independently verify recovery, and update the incident handbook and project status.

## Starting state

- The host guard verified the expected account, exact instance, `g6.xlarge`, and one NVIDIA L4.
- Docker and all 13 Compose services were running. Both gateway endpoints and vLLM returned HTTP 200.
- Ten Redis admission counters and four gateway active-request gauges were zero.
- The actual guest unit, `gpu-lab-expiry.timer`, was active at `2026-12-02T01:58:00Z`. The EC2 expiry tag and enabled EventBridge target were independently verified at that deadline.
- The one-minute reboot was scheduled with `shutdown -r +1`; no Terraform or AWS resource mutation was made.

## Result

The guest reboot was scheduled at 19:53:59 UTC for 19:54:59 UTC. The kernel boot time afterward was 19:55:13 UTC. The same NVIDIA L4 was visible, Docker and the expiry timer were active, both gateways and vLLM passed readiness, and all 13 services were running. Authenticated smoke passed four tenant inference calls and one stream; invalid identity, unauthorized model, and spoofed tenant checks behaved as expected. All Redis/gateway admission state returned to zero. Prometheus reported all six active targets up, and Grafana returned HTTP 200 with database status `ok` on configured host port 3002. The 1.5B champion still matched the active manifest and private `.env`.

The SSM ping watcher did not observe the brief offline interval. The boot time proves the reboot happened, but the exact inference interruption was not measured. The full recovery verification completed 6m13s after the scheduled reboot deadline; that is verification time, not a recovery-time objective.

## Troubleshooting retained

- The first preflight checked nonexistent unit name `gpu-ec2-expiry.timer` and failed before reboot. Diagnosis found the correct active unit, `gpu-lab-expiry.timer`, with the expected deadline; the corrected preflight passed.
- The first Grafana probe used port 3000 and received connection refused. The Compose mapping uses host port 3002; the corrected health probe returned HTTP 200 and `database=ok`.
- The SSM watcher did not observe an Offline state; subsequent kernel boot time and service checks were used to verify restart and recovery. No downtime duration is claimed.

## Evidence

- Incident report: `docs/gpu-lab/incidents/INCIDENT-GPU-HOST-REBOOT-001.md`.
- Sanitized summary: `docs/gpu-lab/evidence/incidents/2026-12-01-host-reboot-recovery.md`.
- PR #181, merged as `4e79cfb`, records the preceding live release API rejection.
- `make gpu-docs-validate` passed for 173 Markdown files.
- `git diff --check` passed.
- No application tests were run because this PR changes documentation/evidence only; PR CI remains the merge gate.

## Cost and remaining work

At 20:04 UTC, cumulative tracked GPU runtime was about 24.10/30 hours and compute-only arithmetic about `$19.40`; billing is not settled. The same host remained under the existing `$40` cap and `2026-12-02T01:58:00Z` automatic expiry.

The 7B v3 subjective review, independent release approval/promotion/rollback, four planned incident categories, observability exports and telemetry join, GPU clean-room, evidence export, scoped teardown, final cost, and educational deliverables remain.
