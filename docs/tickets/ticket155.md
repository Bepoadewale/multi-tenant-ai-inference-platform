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
- The first fresh plan for `1b` kept the current future expiry and contained 5 creates,
  0 updates, and 2 deletes. A second plan with a renewed expiry contains 5 creates,
  8 tag-only updates, and 2 deletes; the eight updates only change `expires_at` in
  `tags` and `tags_all` on existing tagged resources.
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
differs from the prior subnet zone. Existing tags may be updated only to the exact new
expiry; all other resource properties and tags must remain unchanged.

## Implementation tasks

- Add capacity-retry validation for the exact partial-state action map, including either
  no expiry changes or narrowly scoped expiry-tag updates.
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
- A same-expiry recovery plan is summarized as 5 creates, 0 updates, and 2 deletes.
- A renewed-expiry recovery plan is summarized as 5 creates, 8 tag-only updates, and 2
  deletes; unrelated tag or resource changes are rejected.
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
- `terraform show -json` — first plan with unchanged expiry reported 5 creates, 0 updates, and 2 deletes; the refreshed-expiry plan reported 5 creates, 8 tag updates, and 2 deletes. The summary must prove the updates touch only `expires_at` and the deletes affect the project subnet and route association.
- Initial local `pytest` and `ruff` commands could not run because this worktree's `.venv` has no pytest, pip, or Ruff executable; isolated `uv` tools were used. During the expiry-fix work, an expanded test run exposed mutable fixture tags and a missing old `tags_all` value (17 failed); both were corrected. A second run exposed one mismatched CLI fixture deadline; correcting it produced 38 passing focused tests. Ruff lint/format, links across 150 Markdown files, `bash -n` on the plan/apply wrappers, and `git diff --check` pass. Both real saved plans pass the updated summary at 5 creates / 0 updates / 2 deletes and 5 creates / 8 expiry-only updates / 2 deletes. The first Terraform validation attempt lacked AWS profile variables and failed before mutation; retrying with the configured profile and region passed formatting, validation, and all 12 mocked Terraform tests.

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

- PR #155 is open at https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/155 at `b0e1e2f`. All six checks pass, including `local-e2e`, which completed the full clean-room cycle on a fresh Ubuntu runner. Both automated review findings are addressed by code and recorded evidence; request renewed review. The separate macOS attempt failed because Docker Desktop returned an image-layer I/O error and the host filesystem reached 116 MiB free. The exact generated `.venv`, `models/`, and `.local/` paths in the isolated temporary checkout await owner authorization before removal; don't rerun Docker there until its storage health is restored.
- After merge, refresh the exact plan and capacity signal, then continue the authorized
  GPU batch in a viable AZ. Keep under both the `$25` project cap and 20 cumulative
  L4-hours, export evidence, and destroy project GPU infrastructure after the batch.

## Acceptance status

**In progress.** No retry has been applied and no new GPU instance exists.
