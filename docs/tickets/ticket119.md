# Ticket 119 — Continue the GPU project without DavDeploy

## Objective

Remove DavDeploy as a project dependency and continue toward the full single-L4 goal
using the repository's Terraform, Ansible, AWS Systems Manager Session Manager, and
Docker Compose workflow.

## Current state

PR #118 (`f065b0d`) is merged. The repository already provides `make gpu-ec2-configure`
and `make gpu-ec2-deploy`, routed through `scripts/gpu-ec2-host-action.sh`. These
commands are guarded and prepare host configuration and application deployment, but
have not yet been run against an EC2 L4. The latest read-only AWS evidence in ticket
#118 shows the expected account/quota/zone preflight reached the missing remote-state
bucket; the named state bucket, lock table, and Budget are absent. No project AWS
resources, GPU hours, or spend exist.

## Relevant research and architecture

Source inspection confirms the native configure action checks explicit confirmation,
host identity, and the configured Ansible virtual environment, then runs the pinned
`configure-gpu-host.yml` playbook with a timeout. The deploy action requires explicit
confirmation and root access, verifies an L4, validates the private environment and
Compose configuration, starts the checked-in profile with a bounded timeout, and
stops inference services if startup/readiness fails. The workload remains the
single-GPU Compose profile on a Terraform-managed EC2 host. The repo-owned workflow
does not mean the host or runtime has been tested.

## Implementation

- Updated the persistent goal and implementation status with the owner's current
  direction: do not use DavDeploy; finish through repository-managed deployment.
- Updated the root README and documentation index to link the native GPU runbook,
  Ansible host setup, and Compose profile.
- Replaced the DavDeploy handoff checklist content with a deprecated notice and direct
  links to the current project procedures. Historical journal and ticket records are
  preserved without rewriting their past statements.
- Added this ticket, an execution-journal entry, and an evidence-manifest entry.

## Acceptance criteria

- Current documentation no longer makes DavDeploy an active prerequisite.
- Native host setup/deployment targets and their guards are identified accurately.
- Historic project records remain intact and the deprecated checklist redirects readers.
- Documentation validation and required PR checks pass.
- No AWS mutation occurs as part of this documentation change.

## Commands and validation

`make gpu-docs-validate` passed for 69 Markdown files. The direct documentation check
including ticket119 passed for 26 files. `git diff --check` passed. PR #119's six CI
jobs passed in run `46315448007`, including local end-to-end; the automated review
reported no findings. PR #119 merged as `4d718b7` at 22:08 UTC, and GitHub confirmed
the source branch was removed. The source inspection covered `Makefile` and
`scripts/gpu-ec2-host-action.sh`. No local Docker builds or image downloads were run.

## Security and cost

No secret or infrastructure change is introduced. The $25 lifetime project ceiling,
private Budget contact, exact-plan review, bounded runtime/expiry, independent cleanup
verification, and separate apply authorization remain mandatory. No AWS operation or
spend occurred.

## Evidence and limitations

This ticket proves source/documentation alignment and CI only. It does not demonstrate Terraform
apply, Ubuntu host setup, NVIDIA drivers, CUDA, GPU containers, PyTorch, vLLM, inference,
or teardown. Evidence is indexed in `docs/gpu-lab/EVIDENCE_MANIFEST.md`.

## Outstanding work

Resolve the private Budget recipient and remaining bootstrap/launch gates. Then refresh
pricing and capacity, review the exact saved plan, obtain separate authorization, and
execute the bounded GPU batch. Keep GPU-dependent acceptance criteria open until actual
L4 evidence is collected.
