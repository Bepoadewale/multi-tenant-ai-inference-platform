# Ticket 140 — Guard a single-L4 Availability Zone migration

## Objective

Recover from a real `InsufficientInstanceCapacity` response in the selected
Availability Zone without expanding the AWS project scope. Correct the guest expiry
timer defect discovered during troubleshooting, then provide a reviewed and
checksum-bound Terraform migration path for the existing stopped L4 host.

## Current state

The guarded migration plan was applied successfully after the current PR head passed
all six CI jobs and the apply-time preflight rechecked account, state, exact instance,
expiry, and plan digest. The old `us-east-1c` instance is terminated. One replacement
`g6.xlarge` is running in `us-east-1a`, with no inbound security rules, SSM Online,
IMDSv2, encrypted gp3 storage, and independent EventBridge Scheduler and guest timer
expiry at `2026-11-30T17:30:00Z`. The migrated host has now completed the pinned
NVIDIA/CUDA/PyTorch setup and is serving the project Compose stack. The original
`InsufficientInstanceCapacity` remains a real recorded failure; the successful move
does not imply that an AZ offering reserves future capacity.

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
- [x] Open focused draft PR #140; its latest head `e3e348c` passes all six required jobs in run `46425374660`.
- [x] Reconcile the existing instance and generate a fresh remote-state plan that passes the migration validator.
- [x] Apply the reviewed, checksum-bound migration after current-head CI passes.
- [x] Independently verify new host, expiry, SSM, and resource count.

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
- PR #140's shell-fix head passed all six required jobs in run `46414648630`. A read-only apply preflight then confirmed the saved plan hash, target/source AZs, current stopped instance, remote state and exact expiry controls. The PID-based Terraform monitor recorded the apply run, root, PID, and log. Apply completed successfully: the old instance was terminated and exactly one replacement `g6.xlarge` was created in `us-east-1a`; no other managed resource count changed beyond the reviewed replacements and expiry-target updates.
- Independent AWS inventory and SSM checks confirmed the new instance is running and online, reports Ubuntu 24.04, uses IMDSv2, has no security-group ingress, and has a single enabled one-time 17:30Z expiry schedule. The guest systemd timer's `NextElapseUSecRealtime` also resolves to 17:30Z. The one L4 was then visible through SSM; the migration preserves one GPU only.
- The live benchmark launcher exposed a pinned-image compatibility issue after startup: its runtime-version probe called `python`, while the container provides `python3`. Directly testing `python3` returned vLLM `0.34.0`, PyTorch `2.14.0+cu130`, and CUDA `13.0`. Source commit `e3e348c` uses `python3` and includes a focused regression test; the four-test runner file passes locally. The benchmark run's source SHA is the parent `1a4353b`; the one-line host compatibility edit is separately documented and does not alter the benchmark workload or sampling behavior.
- On the migrated host, Ansible's first real application pass reported `ok=35 changed=5 failed=0`; the second pass reported `ok=34 changed=0 failed=0`, demonstrating idempotency for that host state. A CUDA 13 container ran `nvidia-smi`; synchronized PyTorch FP16 matmul and the CUDA vector-add correctness check passed. The measured short vector-add medians were CPU `0.381123 ms`, CUDA kernel `0.008192 ms`, host-to-device `0.793824 ms`, and device-to-host `0.393056 ms`; these are single-host microbenchmarks, not inference performance.
- The pinned Qwen/Qwen2.5-1.5B-Instruct revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` was downloaded and its weight digest verified. The manual vLLM endpoint returned health, a real completion, and a streamed response. Compose then brought up the full stack; both gateway replicas and vLLM passed readiness. Signed `customer-support`, `internal-engineering`, and `research` requests reached real inference; invalid identity returned 401, unauthorized model access returned 403, and a spoofed tenant header did not change the authenticated tenant. A real streamed gateway request passed.
- Prometheus reports all six configured jobs/targets healthy: vLLM, both gateways, Redis exporter, DCGM Exporter, and Node Exporter. Grafana health is `ok` with database `ok`; Prometheus health is healthy. Prometheus returned real L4 metrics (NVIDIA L4, about 19.37 GB framebuffer used / 24.15 GB capacity at one idle sample) and vLLM/gateway request metrics. These initial target and metric checks are not yet an alert drill, dashboard screenshot, trace-correlation validation, or sustained workload measurement.
- A fresh read-only Cost Explorer query still reports estimated November account-wide charges, but it cannot identify this project's share. Exact account service totals are kept private and are not copied into this public repository. The current host's runtime-derived cost and the full project ceiling still require reconciliation; project-tag attribution remains unavailable.

## Security and cost

The change preserves the one-instance `g6.xlarge` limit, `us-east-1` region, no
inbound security rules, instance metadata v2 (IMDSv2), encrypted disposable storage,
Systems Manager administration, exact termination role/schedule, and the existing
$25 project ceiling and 12 cumulative GPU-hour limit. The host remains stopped during
code, documentation, review, and CI. Terraform plans, plan JSON, account identifiers,
and raw AWS output stay in ignored private `.local` paths.

## Evidence

The actual capacity failure, applied migration, and independent host/expiry checks
are recorded in the execution journal and private AWS operation output. The timer
root cause is supported by the official Terraform `formatdate` reference and the real
guest timer discrepancy. Live GPU, inference, tenant, and observability summaries are
being collected for the evidence manifest; raw logs and sensitive host configuration
remain outside Git.

## Acceptance status

**Migration accepted; parent implementation package remains in progress.** The exact
reviewed plan was applied, and the replacement instance, SSM access, no-ingress
network, guest and Scheduler expiry, and one-instance scope were independently
verified. The original rejected plan remains private and unapplied. This does not
complete the broader project: benchmark, evaluation/release, alert/incident evidence,
public documentation updates, teardown, and cost reconciliation are still open.
