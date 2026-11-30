# Ticket 140 — Guard a single-L4 Availability Zone migration

## Objective

Recover from a real `InsufficientInstanceCapacity` response in the selected
Availability Zone without expanding the AWS project scope. Correct the guest expiry
timer defect discovered during troubleshooting, then provide a reviewed and
checksum-bound Terraform migration path for the existing stopped L4 host.

## Current state

The existing project-owned `g6.xlarge` is stopped in `us-east-1c`; its independent
EventBridge Scheduler expiry remains enabled for `2026-11-30T17:30:00Z`. Starting the
instance failed with `InsufficientInstanceCapacity`. No successful start or new GPU
runtime occurred. AWS lists other `g6.xlarge` offerings, but an offering does not
reserve capacity. The old private ad-hoc plan was not present in the current worktree
and is not being reused.

## Research and findings

HashiCorp's official [`formatdate` reference](https://developer.hashicorp.com/terraform/language/functions/formatdate)
defines `HH` as a padded 12-hour clock and `hh` as a padded 24-hour clock. The
Terraform guest timer used `HH`, so the approved 17:30 timestamp rendered as 05:30
with a literal UTC suffix. The live timer was manually corrected through Session
Manager and its next trigger was verified at 17:30Z. The Terraform template is now
changed to `hh`, and the existing Terraform test checks the rendered user-data value.

## Design and scope

The initial create-only plan and apply scripts remain unchanged. The migration-only
path verifies the expected AWS account and region, exact remote Terraform state,
Canonical AMI, source and target zones, current quota and type offering, existing
Budget controls, and one exact project instance. It refuses unless that instance is
stopped, remains a `g6.xlarge`, matches the recorded source zone and expiry, and is the
only non-terminated project GPU instance.

The saved-plan validator allows only these changes:

- Replace `aws_instance.gpu`, `aws_subnet.gpu`, and
  `aws_route_table_association.gpu` to move the existing workload to one offered
  `us-east-1` zone.
- Update `aws_iam_role_policy.expiry` and `aws_scheduler_schedule.expiry` so the same
  expiry still targets only the replacement instance.

The validator checks the source instance ID, one L4, Canonical AMI, unchanged
project-only network bindings, no ingress changes, IMDSv2, encrypted delete-on-
termination gp3 storage, project tags, exact expiry, and corrected 24-hour guest timer.
Apply rechecks the running AWS account, stopped host, state, full-plan summary, and
reviewed SHA-256 digest. The private run record captures the run ID, Terraform root,
process ID, saved plan and log path.

## Implementation checklist

- [x] Record actual capacity failure and keep host stopped.
- [x] Identify and correct 12-hour Terraform timer formatting.
- [x] Add Terraform regression check for user-data expiry rendering.
- [x] Add migration-only plan-summary validation and negative tests.
- [x] Add stopped-instance/source-state gate to the existing preflight's opt-in migration mode.
- [x] Add separate migration plan/apply scripts and Make targets.
- [x] Document migration recovery and current execution limitations.
- [x] Run complete local tests, Terraform tests, shell checks, and docs validation.
- [x] Open focused draft PR #140; required current-head CI is still running.
- [x] Reconcile the existing instance and generate a fresh remote-state plan that passes the migration validator.
- [ ] Apply the reviewed, checksum-bound migration after current-head CI passes.
- [ ] Independently verify new host, expiry, SSM, and resource count.

## Commands and results

- `start-instances` in `us-east-1c`: failed with AWS `InsufficientInstanceCapacity`; host stayed stopped.
- `describe-instance-type-offerings`: read-only list showed `g6.xlarge` offered in five zones; no capacity guarantee.
- `make gpu-docs-validate`: passed for 134 Markdown files before this ticket was added; rerun before publication.
- `pytest gateway/tests/test_gpu_ec2_migration_summary.py`: 8 passed.
- Ruff on the new validator and tests: passed after removing one unused local.
- `bash -n` on the preflight and migration scripts: passed.
- `make gpu-ec2-validate`: Terraform format, validate, and all 12 GPU-root Terraform tests passed, including expiry rendering.
- Migration, existing GPU plan-summary, and GPU EC2 script tests: 68 passed, including Bash syntax regressions.
- Full Python suite: the first attempt failed during collection because generated ONNX fixtures were absent in this clean worktree. The fixtures were generated with the repository's model-creation script; the rerun passed 299 tests with 2 skipped and one existing Starlette/httpx deprecation warning.
- Ruff across `gateway/src`, `gateway/tests`, `benchmarks`, `evaluations`, and `scripts`: passed.
- `make gpu-docs-validate`: passed for 135 Markdown files after adding this ticket; `git diff --check` passed.
- The first focused test command could not run because the new worktree had no virtual environment; the shared existing project venv was used instead. No install or AWS mutation was performed by that failed command.
- The first full test run also failed before collection completed for the same missing generated ONNX fixtures. Fixture generation is part of local setup; no tracked fixture files were created.
- The earlier ad-hoc Terraform initialization did not load the configured AWS profile until `AWS_SDK_LOAD_CONFIG=true` was set. The migration wrapper now exports this setting before remote-state initialization so it does not depend on an interactive shell's environment.
- The first guarded remote-state migration plan passed the account, Budget, state, stopped-host, AMI, quota, and AZ checks and generated a private saved plan, then stopped before apply because the validator expected plaintext user data. The AWS provider exposes only a SHA-1 hash for planned EC2 user data. The validator now verifies the instance configuration references the tested `local.expiry_systemd` template; the Terraform regression test verifies its rendered 24-hour UTC value. The rejected private plan is not being reused.
- The first repeat of `make gpu-ec2-validate` omitted `AWS_PROFILE` and `AWS_SDK_LOAD_CONFIG` in a fresh shell, so Terraform could not find credentials. No resource operation ran. Rerunning with the existing key profile, region, and configuration loading passed all 12 Terraform tests. The migration wrapper exports the config-loading flag explicitly.
- A second fresh plan with run ID `20261130T114652Z` passed the validator: exactly three replacements (instance, subnet, route association) and two updates (scoped IAM termination policy and Scheduler target), with no other managed changes. It keeps one `g6.xlarge`, encrypted 100 GiB gp3 root disk, IMDSv2, unchanged no-ingress network, and the enabled 17:30Z expiry. Its digest is recorded in the private run record and PR #140; the saved binary remains ignored and private. No apply has occurred. Current-head CI is still running.
- The first authorized apply-script invocation stopped before AWS or Terraform calls: `bash` reported an unmatched quote in a required-argument message containing an apostrophe. Removing the apostrophe fixed parsing. A new Python regression test runs `bash -n` on the migration wrappers and changed preflight. No resource mutation occurred; the shell-fix source update needs current-head CI before apply.
- A plan-inspection attempt in the wrong worktree found no private saved plan. No cloud operation ran; the old artifact will not be reused.

## Security and cost

The change preserves the one-instance `g6.xlarge` limit, `us-east-1` region, no
inbound security rules, instance metadata v2 (IMDSv2), encrypted disposable storage,
Systems Manager administration, exact termination role/schedule, and the existing
$25 project ceiling and 12 cumulative GPU-hour limit. The host remains stopped during
code, documentation, review, and CI. Terraform plans, plan JSON, account identifiers,
and raw AWS output stay in ignored private `.local` paths.

## Evidence

Actual capacity failure and stopped status are recorded in the execution journal and
private AWS operation output. The timer root cause is supported by the official
Terraform `formatdate` reference and the real guest timer discrepancy. Live migration
evidence, AWS resource changes, and post-migration validation have not yet been
captured.

## Acceptance status

**In progress.** A new exact remote-state plan passes the migration validator, but it
has not been applied. The earlier rejected plan remains private and unapplied. Apply
only the new plan after current-head CI passes. Do not mark the migration accepted
until the new host, SSM access, guest and Scheduler expiry, and scoped resource state
are independently verified.
