# Ticket 161 — Safely renew the active L4 expiry

## Objective

Extend the active single-L4 work window under the owner's updated `$40` total AWS
ceiling without replacing the instance or removing its independent shutdown safeguards.
The renewal must change only project expiry tags and the exact Scheduler deadline in
Terraform, then update the Ubuntu guest timer through Ansible.

## Current state

- PRs #157–#161 are merged. PR #161 merged as `d81fb8b` after all six required checks
  passed; the live cancellation helper still
  leaves success/cancelled counters unchanged while active gauges and Redis leases
  return to zero.
- At 07:11 UTC, one `g6.xlarge` was running in `us-east-1b`, SSM Online, with 14
  managed resources in the remote GPU Terraform state. The exact Scheduler expiry was
  `2026-12-01T12:50:00Z`; no Terraform lock or active Terraform mutation existed.
- The owner raised the total project AWS cap to `$40` and directed a runtime extension.
  The dated 30-hour estimate is `$37.0912`, including the tax and general reserves,
  and is not settled billing. Settled project billing remains unavailable.
- The reviewed expiry renewal succeeded. Scheduler and guest timer now agree on
  `2026-12-01T19:40:00Z`.

## Design

Terraform's current cloud-init expiry is replacement-triggering. The new
`expiry-renewal` plan mode therefore holds the original cloud-init deadline constant,
validates every current expiry tag and Scheduler expression, and permits only their
replacement values. It rejects instance replacement, user-data changes, unrelated
tag changes, schedule disabling, creates, and deletes. A preflight binds the exact
running L4 instance and its current expiry. After Terraform updates the schedule, a
pinned Ansible play updates the live systemd timer to the same deadline. Each renewal
is no more than 12 hours.

## Implementation tasks

- Add strict Terraform plan validation for `expiry-renewal`.
- Keep current guest cloud-init input stable while updating expiry metadata.
- Add existing-instance renewal preflight and a PID/log/run-record monitor for apply.
- Add an Ansible expiry role, renewal playbook, and guarded host command.
- Document the `$40` cap, the 30-hour cost projection, and exact renewal sequence.
- Preserve the first-boot cloud-init expiry across repeated renewals while the AWS
  expiry tags and Scheduler deadline move forward.
- After merge and current-state preflight, review and apply one exact expiry plan.
- Verify Terraform state, tags, enabled Scheduler target and deadline, SSM, and the
  guest timer's next fire time independently.

## Validation performed so far

- Focused Python plan/script tests initially found a missing parent directory in the
  new Terraform run monitor; the wrapper now creates the private registry directory
  before recording a run.
- Terraform format and root validation passed; all 12 GPU-root Terraform tests passed.
- Both Ansible playbooks passed syntax checks after installing the hash-locked local
  Ansible environment.
- Ruff and shell syntax checks passed.
- Focused plan/script tests passed: 74 tests after adding a repeated-renewal regression
  case. Ruff and shell syntax checks passed. The
  GPU Terraform root passed formatting/validation and all 12 Terraform tests; both
  Ansible playbooks passed syntax checks. No AWS plan or mutation has been performed by
  this package yet.
- The first post-PR focused script run exposed a PID polling loop that continued after
  the fake Terraform child exited. It was interrupted before completion; replacing the
  loop with blocking `wait` fixed the behavior, and the focused 73-test suite passed
  again. This was test-harness behavior only; no Terraform process or AWS resource was
  involved.
- Automated review found the guest expiry check incorrectly tied to the mutable current
  expiry after the first renewal. It now retains the original cloud-init value and the
  plan verifies user data is unchanged. The review thread is resolved; CI on the fixed
  head remains pending.

## Financial and security limits

- Total project AWS usage must remain at or below `$40`; the 30-hour projection is an
  estimate with about `$2.91` modeled headroom, not a hard AWS stop.
- Do not exceed one `g6.xlarge` L4, `us-east-1`, the existing project Terraform root,
  or 12 hours per expiry renewal.
- Never print credentials, bearer tokens, model prompts, account IDs, or raw state.
- Do not rely on the account Budget notification as a spending limit.

## Evidence and acceptance

The renewal package is accepted only after a merged PR and an exact saved Terraform
plan showing expiry-only changes with zero creates or deletes, a monitored apply with
verified terminal state, a successful Ansible timer update, and independent AWS/host
checks proving both expiry safeguards share the new deadline. The actual cost remains
estimated until AWS billing settles.

## Outstanding

- CI, review, merge, exact saved-plan review, apply, Ansible execution, and independent
  post-apply verification are complete. Plan SHA-256 is
  `441b5543e382bb0b1e29e1b216057e9dfb76e373663d0a61eabb4a0674b78112`; monitored
  apply run is `20261201T081228Z-gpu-expiry-renewal-apply`.
- Status, cost, journal, and evidence records are updated. Future renewals still need
  a fresh read-only inventory, cost check, and exact plan review; each window remains
  limited to 12 hours.
