# Ticket 162 — Record PR #161 live expiry renewal

## Objective

Reconcile PR #161's merged code with the AWS and host execution it enabled. Update the
persistent goal, implementation status, cost report, evidence manifest, and journal with
verified facts and the next project gates.

## Current state

- PR #161 merged as `d81fb8b` after all six required checks passed.
- The AWS project Budget guard passed before the plan and again before apply. The
  approved project cap is `$40`; the 30-hour all-in projection is `$37.0912`, an
  estimate rather than settled billing or a hard stop.
- The active single `g6.xlarge` remained running in `us-east-1b`, with SSM Online.
  Terraform state had 14 managed resource addresses and two data-source addresses.
- Terraform and the guest `systemd` timer now both expire at
  `2026-12-01T19:40:00Z`.
- The original cloud-init expiry remains at `12:50 UTC`, so a later renewal can advance
  the AWS and guest deadlines without changing instance user data.

## Implementation and evidence

- Reviewed plan SHA-256:
  `441b5543e382bb0b1e29e1b216057e9dfb76e373663d0a61eabb4a0674b78112`.
- The strict plan summary allowed 0 creates, 11 in-place expiry-only changes, and 0
  deletes. The instance was not replaced.
- Monitored apply run `20261201T081228Z-gpu-expiry-renewal-apply` completed with 0
  added, 11 changed, and 0 destroyed.
- A local attempt to run the host-only Make target stopped at its IMDS guard because
  the Mac cannot reach EC2 instance metadata; it changed nothing. The host checkout
  was clean and advanced to merged `d81fb8b` through Systems Manager. The guarded
  Ansible command verified the L4 and completed `ok=6 changed=2 unreachable=0 failed=0`.
- Independent EC2, Scheduler, SSM, and `systemctl` checks confirmed the same running
  instance and matching 19:40 UTC expiry controls.
- Sanitized evidence is in
  `docs/gpu-lab/evidence/infrastructure/2026-12-01-expiry-renewal.json`; raw plans,
  state, IDs, and logs remain private.

## Commands and validation

- Ran the guarded Terraform plan and apply wrappers with exact current instance,
  current expiry, original guest expiry, and SHA-256 inputs.
- Ran the guest expiry playbook over SSM on the verified L4 host.
- `make gpu-docs-validate` passed for 155 Markdown files.
- Evidence JSON parsing and `git diff --check` passed.

## Troubleshooting and decisions

- An inline state summary initially compared all 16 state entries against 14 expected
  managed resources. `terraform state list` showed 14 managed resources plus the two
  declared data sources; this was a counting mismatch, not unexpected infrastructure.
- An initial EC2 query used incorrect tag-key capitalization and returned no match.
  The corrected lowercase project/environment filters found the single expected L4.
- A local Python inventory attempt lacked `boto3` and stopped before an AWS request.
- The first local guest-timer invocation failed closed at the metadata guard. Running
  that operation through SSM was the correct host context and succeeded.
- Terraform emitted a deprecation warning for the DynamoDB backend lock parameter;
  the exact state lock was acquired and released normally. Do not change the shared
  backend during this expiry follow-up.

## Financial, security, and evidence boundaries

- One L4 only, in `us-east-1`, and a maximum 12-hour window per renewal.
- The $40 Budget is an alert, not a hard spending stop. The 30-hour projection retains
  about `$2.91` modeled headroom but is not a settled bill.
- No credentials, account IDs, instance IDs, addresses, prompts, raw state, binary
  plans, or unreviewed logs were committed.
- No resource was created or destroyed by this documentation package.

## Acceptance and remaining work

This evidence reconciliation is complete after the documentation PR passes the
required checks and merges. It does not complete the overall project. Remaining work
includes live cancellation accounting, governed release and rollback, tenant and
incident gates, dashboard/trace evidence, final clean-room reproduction, scoped
teardown, billing reconciliation, and the educational report and downloadable files.
