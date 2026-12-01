# Ticket 155 — Recover safely from an initial G6 capacity failure

## Objective

Allow the isolated GPU Terraform root to recover from a failed initial launch when AWS
has created some supporting resources but cannot launch the L4 in the selected zone.
Keep a new availability-zone attempt bound to an exact, reviewed plan.

## Current state

- Terraform apply run `20261130T233040Z-gpu-apply-batch1` failed on 2026-12-01 at
  00:21:04 UTC with `InsufficientInstanceCapacity` for `g6.xlarge` in `us-east-1a`.
- EC2 made 25 launch attempts over 49m31s. No instance, root volume, or expiry
  schedule was created.
- The remote GPU state contains 11 project-owned managed resources, including the
  subnet in `us-east-1a`. A scoped EC2 query returned no active project instance.
- The expected AWS identity and 4-vCPU On-Demand quota passed. A read-only offering
  check listed `g6.xlarge` in `us-east-1b`, `1c`, `1d`, and `1f`.
- A fresh but un-applied plan for `1b` contains 5 creates, 0 updates, and 2 deletes.
  The two deletes are the project subnet and route association, which are AZ-bound.
- Successful GPU runtime remains 6h 00m 38s. The failed launch did not create a GPU
  instance. The `$25` cost ceiling and 20-hour cumulative runtime target remain.

## Research and decision

An EC2 offering check means the type can run in that zone; it does not reserve live
capacity. AWS returned a capacity error after 25 retries and listed four alternatives.
Do not repeat launches in `1a` without a fresh capacity signal. Because the first apply
partially populated Terraform state, the ordinary initial-plan validator correctly
rejects a plan that is not 14 creates. Add a separate `capacity-retry` mode with an
exact action allowlist. It must allow no unrelated replacement, update, or deletion.

The retry keeps the same region, `g6.xlarge`, Ubuntu AMI, encrypted 100 GiB gp3 root
disk, IMDSv2 requirement, no-inbound network rules, project tags, and exact expiry.
Only the subnet and route association may be replaced, and only when the target zone
differs from the prior subnet zone.

## Implementation tasks

- Add capacity-retry validation for the exact partial-state action map.
- Keep initial plan mode as the default.
- Pass an explicit plan mode through the existing plan and apply wrappers.
- Validate the replacement's old subnet and route-association binding.
- Add tests for accepted recovery, unrelated resource changes, and same-zone rejection.
- Document capacity versus quota and AZ offerings in the batch runbook.
- Update the cost report with the failed launch, partial state, and current billing-evidence limits.
- Record the real failure, partial state, plan actions, and current limitations in the
  goal, status, backlog, journal, evidence manifest, and evidence record.

## Acceptance criteria

- The existing initial 14-create plan still validates.
- Capacity-retry mode accepts only the 3 missing instance/expiry creates and the 2
  expected network replacements; all other project resources are no-op.
- The actual saved plan is summarized as 5 creates, 0 updates, and 2 deletes.
- The default validator rejects that partial-state plan.
- A wrong or extra action, same-zone retry, unsafe network, unsafe instance, or invalid
  expiry remains rejected.
- Plan/apply wrappers bind the explicit mode, digest, expected account, AZ, and expiry.
- No AWS apply occurs in this PR. A later launch must use a fresh exact plan and pass
  the existing `$25` ceiling and runtime checks.

## Commands and results so far

- `AWS_PROFILE=ai-platform-pilot-key AWS_SDK_LOAD_CONFIG=true AWS_REGION=us-east-1 terraform -chdir=infrastructure/terraform/environments/gpu-ec2 state list` — confirmed 11 managed resources in partial remote state.
- Exact project-tag `aws ec2 describe-instances` query — returned no active project instance.
- Read-only `describe-instance-type-offerings` query — returned `1b`, `1c`, `1d`, `1f` for `g6.xlarge`.
- `make gpu-ec2-plan` in `us-east-1b` — passed identity, quota, offering, and Budget preflight and generated a saved plan; the old initial-only summary rejected the partial-state action set as designed.
- `terraform show -json` plus the new capacity-retry summary — reports the actual saved plan as 5 creates, 0 updates, and 2 deletes limited to the project subnet and route association.
- The first local `pytest` and `ruff` commands could not run because this worktree's `.venv` has no pytest, pip, or Ruff executable. Reran with isolated `uv` tools: 34 focused tests passed; Ruff lint and format checks passed. The first Terraform validation attempt lacked AWS profile variables and failed before any mutation; the retry with `AWS_PROFILE=ai-platform-pilot-key AWS_SDK_LOAD_CONFIG=true AWS_REGION=us-east-1` passed formatting, validation, and all 12 mocked Terraform tests. Documentation links passed for 150 Markdown files; `git diff --check` passed.

## Security and financial considerations

The preflight verifies identity, account, quota, AMI, current AZ offering, no active
project instance, expiry, and the project Budget guard. It does not guarantee capacity
or make the Budget a hard spending stop. Keep the replacement and instance creation
inside the existing Terraform root and encrypted/locked remote state. Do not commit
raw state, the binary plan, credentials, request IDs, or unsanitized logs.

## Evidence

- [Initial L4 launch capacity failure](../gpu-lab/evidence/infrastructure/2026-12-01-initial-capacity-failure.md)
- Sanitized Terraform apply failure output and state summary.
- Read-only project instance and AZ-offering checks.
- Machine-readable summary of the real, unapplied `us-east-1b` plan.

## Outstanding work

- PR #155 is open at https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/155. Complete current-head validation, documentation review, CI, and review.
- Open PR #155 and resolve all required CI and review feedback.
- After merge, refresh the exact plan and capacity signal, then continue the authorized
  GPU batch in a viable AZ. Keep under both the `$25` project cap and 20 cumulative
  L4-hours, export evidence, and destroy project GPU infrastructure after the batch.

## Acceptance status

**In progress.** No retry has been applied and no new GPU instance exists.
