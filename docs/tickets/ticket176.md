# Ticket 176 — Renew the bounded single-L4 work window

## Objective

Record a safe expiry-only renewal for the existing single NVIDIA L4 host so remaining authorized work can continue without exceeding the `$40` project ceiling or the 30 cumulative GPU-hour plan.

## Starting state

- Main was at `7d856faf511faff4850764d9375b2f7511f43d60`; PR #175 had merged.
- One tagged `g6.xlarge` was running in `us-east-1b`, with EC2, Scheduler, and guest expiry set to 19:40 UTC.
- Tracked use was 21.1775 cumulative L4 hours at 17:08:48 UTC.
- The preserved untracked `uv.lock` was not modified or staged.

## Cost and authorization checks

The current official price inputs used for the estimate are `$0.8048/hour` for Linux shared `g6.xlarge`, `$0.005/hour` for an in-use public IPv4 address, and `$0.08/GB-month` for gp3. With the repository's fixed support-resource and contingency assumptions, the 30-hour model is `$37.0912`; 40 hours models `$47.3629` and is above the `$40` ceiling. The 30-hour boundary remains binding. The AWS Budget guard passed; Budget notifications are alerts, not a hard stop.

## Plan and execution

- Terraform plan digest: `47f06f018f108d3bbaea13c08dc3adf027523d3ba3b2f23adef379f78111a5ef`.
- Plan: 0 creates, 11 in-place expiry updates, 0 destroys; exact project instance and type unchanged.
- Monitored apply run: `20261201T170243Z-gpu-expiry-renewal-apply`; Terraform reported 0 added, 11 changed, 0 destroyed.
- EC2 expiry tag, enabled EventBridge Scheduler target, and guest timer were independently reconciled to `2026-12-02T01:58:00Z`.
- SSM Ansible completed with `ok=6 changed=2 unreachable=0 failed=0` after the initial attempt failed before command tasks because `/bin/sh` rejected Bash-only `set -o pipefail`. The corrected POSIX-shell attempt made the host change.

## Evidence

See [`2026-12-01-expiry-renewal-30h.json`](../gpu-lab/evidence/infrastructure/2026-12-01-expiry-renewal-30h.json) and the corresponding execution-journal entry. Raw plans, Terraform state, logs, account/instance identifiers, and addresses remain private.

## Acceptance and limits

- [x] Existing L4 renewed without replacement or new infrastructure.
- [x] Terraform exact plan and apply outcome recorded.
- [x] EC2 tag, Scheduler deadline, guest timer, and Budget guard independently checked.
- [x] Cost model reconciled to the `$40` cap; 40-hour runtime rejected as over cap.
- [ ] Complete remaining project work and perform scoped teardown by the automatic deadline.

This ticket does not establish settled billing, final infrastructure cleanup, or completion of the GPU project.
