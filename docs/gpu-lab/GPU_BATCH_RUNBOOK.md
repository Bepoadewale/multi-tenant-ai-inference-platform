# Single-L4 GPU Batch Runbook

**Latest host recovery update (2026-12-01 20:04 UTC):** a controlled SSM reboot of the same L4 host completed. The kernel boot time advanced to 19:55:13 UTC; post-reboot checks verified the GPU, Docker, vLLM, both gateways, all 13 services, four signed inferences, streaming, six healthy Prometheus targets, Grafana health, and clean admission counters. The reboot did not change the EC2 expiry at 2026-12-02 01:58 UTC. Exact service downtime was not measured because the SSM watcher missed the brief offline interval. See `incidents/INCIDENT-GPU-HOST-REBOOT-001.md`; one prioritized failure category remains: retry amplification.

**Incident update (2026-12-01 21:37 UTC):** the first PR #185 retry helper run exited with an undiagnosed `RuntimeError`; the independent follow-up verified recovery, all 13 services, healthy endpoints, and cleared admission state. Retry amplification remains open pending safe-stage diagnostics and a successful bounded run.

**Historical incident update (2026-12-01 20:27 UTC):** live L4 evidence now covers gateway replica recovery, host reboot recovery, and isolated invalid-model startup recovery. The missing offline model exited with `LocalEntryNotFoundError`; the disposable container was removed, tenant smoke passed, and Redis/gateway admission state returned to zero. Bounded CUDA memory and model-cache `ENOSPC` drills have since passed with recovery; only retry amplification remains among these prioritized categories. See tickets #183/#184 and the new incident reports.

**Tracked helper update (2026-12-01 17:56 UTC):** the guarded helper then passed on the L4 in 4.656 seconds and its independent post-check found gateway 2 `healthy`, both gateways and vLLM ready, another real L4 response, and zero Redis/gateway admission state. An earlier helper attempt received HTTP 401 because the synthetic research token had expired; refreshing tokens with the existing keypair resolved it. The helper now reports the HTTP code without response content. Evidence and troubleshooting are in the incident report and ticket #177.

**Current owner update (2026-12-01 17:08 UTC):** ticket #176 renewed the existing L4 deadline in place to `2026-12-02T01:58:00Z`; Terraform made 11 in-place expiry updates, with zero creates/destroys or instance replacement. The EC2 tag, Scheduler, and guest timer independently agree. At capture, tracked use was 21.1775 cumulative hours and compute-only estimate `$17.04`. The 30-hour project estimate remains `$37.09` under the `$40` ceiling; 40 hours is `$47.36` and is outside the cap. Cost is not settled. Continue only within this bounded window, then perform scoped teardown and independent verification.

**Current owner update (2026-12-01 13:48 UTC):** PR #170 merged as `3bad66f` after
all six checks passed. Its live L4 request-concurrency trial returned one successful
vLLM request and one request-admission rejection across the two gateways; independent
checks confirmed all active and queued state returned to zero. The project L4 remains
under the last verified expiry of `2026-12-01T19:40:00Z`; no extension was applied.
Tracked use is about 17h50m and compute-only arithmetic about `$14.36`; billing is not
settled. The `$40` project cap and 30-hour / `$37.09` estimate remain binding; 40 hours
is about `$49.45`. PR #172's bounded noisy-tenant check now requires customer-support
and research active at the same time, not just eventual HTTP success. Its temporal-
overlap revision passed all six CI jobs; no live test has run.
Governed release and rollback, dashboard/trace and cost evidence,
other incident drills, final clean-room reproduction, evidence export, teardown, and
learning deliverables remain. Recheck AWS, host, expiry, and cost before later paid
operations.

**Historical owner update (2026-12-01 10:18 UTC):** PRs #161–#165 are merged. The
expiry-only renewal and guest timer now agree on `2026-12-01T19:40:00Z`; no further
extension has been applied. PR #163 fixed live stream cancellation accounting, and
four cancelled streams were verified across both gateways. PR #165 separated the
platform source pin from model-release provenance and its live champion restore
preserved the new pin. The current-source Qwen 7B AWQ v3 evaluation passed six
deterministic cases with zero failures, but its subjective summary still needs human
review. The active 1.5B champion was restored and authenticated smoke passed. The
30-cumulative-hour cost projection remains `$37.09` under the `$40` cap; 40 hours
projects about `$49.45`, and a matching `$50` cap is pending clarification. These are
estimates rather than settled billing or a hard stop. Renewals remain limited to 12
hours each and require fresh cost, identity, state, and lock checks.

**Historical status (2026-12-01 03:15 UTC):** PR #155 is merged as `c32b446`. The reviewed
capacity-retry plan applied successfully in `us-east-1b`; the single `g6.xlarge` is
running under SSM with IMDSv2, encrypted 100-GiB gp3, no inbound rules, and a Scheduler
expiry at `2026-12-01T12:50:00Z`. The fresh Ubuntu 24.04 host passed pinned Ansible
configuration and idempotency, host PyTorch GPU computation, a digest-pinned CUDA
container, manual vLLM serving, real Qwen 1.5B completion and streaming, and the full
Compose platform smoke for three signed tenants. The v3 deterministic evaluation
passed six checks with no failures; its one subjective summary still needs owner
review. Prometheus had six live targets, and real GPU/vLLM series were present. Four
live streams were cancelled across both gateways with Redis leases and active gauges
returning to zero. Pausing DCGM Exporter for 75 seconds produced its Prometheus alert;
resuming it restored the scrape. A one-second temporary gateway timeout returned 502
in 1.071 seconds and released admission state. A second vLLM process failed during
KV-cache allocation while the first model remained healthy; this exposed an unsafe
Compose override attempt and is documented in detail. The release-controller
first-champion check exposed a positional-model compatibility bug; no release was
initialized, and PR #156 contains the fix and a reusable cancellation command.
Tracked successful L4 use is about 7h17m15s. The 20-hour target is still subordinate
to the hard $25 project ceiling. Settled AWS billing remains unavailable. Do not extend
the independent instance expiry without a fresh cost and authorization review.
On the earlier L4 runs, manual NVIDIA/CUDA setup, container GPU access, PyTorch
computation, Ansible idempotency, Qwen/vLLM streaming, the Compose platform, signed
tenant inference, live metrics, benchmarks, deterministic evaluation, and a Redis
alert/recovery drill were demonstrated. The first Compose deployment and initial CUDA
timing gate failed; both issues were corrected and retested. Governed release/rollback,
remaining quota/overload tests, a repeatable cancellation helper run, dashboard
and trace exports, release/rollback, other incident drills, clean-room reproduction,
evidence export, and teardown remain incomplete. Earlier successful L4 lifecycles
contributed 6h00m38s; the current instance has added about 1h16m37s. The earlier failed
apply did not launch an instance; its partial network/IAM resources were reconciled by
the successful retry plan. Tracked compute-only arithmetic is now about `$5.87`; settled
project billing is not available.
**Update (2026-12-01 03:45 UTC):** PR #156 merged as `c699042` after all six required
checks passed in run `46569136992`; its cancellation review thread is resolved and its
source branches are deleted. The stricter cancellation command still needs a real EC2
run. Triton first failed because `/usr/include/python3.12/Python.h` was missing. After
manually installing `python3.12-dev`, one real L4 vector-add passed exact comparison
with PyTorch; ten synchronized CUDA-event samples had a 0.037376 ms median. Its
derived 313.5367 GiB/s rate is cache-sensitive and is not physical DRAM bandwidth.
The follow-up source package adds the missing Ansible dependency and verifies result
metadata; it is being prepared on `codex/gpu-triton-evidence-ansible`. Cumulative L4
runtime is about 7h47m37s at 03:45 UTC (about `$6.27` compute-only); these figures are
estimates, not settled billing.
**Last source review:** the `g6.xlarge` AWS Price List rate refreshed 2026-12-01;
quota, G6 zone offerings, other AWS prices, package indexes, vLLM image metadata, and
Qwen revision last refreshed 2026-11-30.
The model revision, Apache-2.0 metadata, safetensors digest and size, vLLM latest
release, and AMD64 image digest were rechecked through command-line public metadata
endpoints. These checks do not verify APT signatures, download artifacts, or prove
L4 compatibility. Recheck prices, quota, package indexes, signatures, image digest,
and model revision immediately before any paid session.

This runbook turns the prepared repository into one short, evidence-rich GPU work
window. The quota is approved and the owner has authorized project AWS resource
creation, including GPU work, within the updated $40 ceiling and these safeguards. It
groups paid work so the instance is not left running while code, documents, CI, or
reviews are handled. The authorization does not permit scope or cost overrun.

## Gates before any paid operation

All checks below must pass before the GPU root is applied.

1. **Quota:** verify the configured key profile with
   `AWS_PROFILE=ai-platform-pilot-key aws sts get-caller-identity`; check the applied
   On-Demand G/VT quota in `us-east-1` is at least four vCPUs. An email or request
   marked open is not approval. Check the selected AZ's G6 offering separately; an
   offering does not reserve capacity.
2. **Repository:** read the latest goal, execution journal, open PRs, and this
   runbook. Start only from a clean reviewable commit with the required static checks
   passing. Confirm the vLLM adapter, gateway behavior, Compose stack, benchmark
   harness, evaluation set, incident drill, and evidence export commands are already
   prepared. Avoid spending GPU time to edit scripts.
3. **Tools and state:** run `aws --version`, `terraform version`, `ansible --version`,
   `docker compose version`, and the project validation target. The encrypted,
   versioned state bucket and pay-per-request lock table already exist. Ticket #134
   records the verified seven-resource bootstrap state at `bootstrap/us-east-1/terraform.tfstate`;
   use a separate `gpu-ec2/us-east-1/terraform.tfstate` key. Confirm both S3 lock files
   and the existing DynamoDB table are available before planning.
4. **Price and budget:** on 2026-11-30, the AWS Price List API reconfirmed shared Linux
   `g6.xlarge` at `$0.8048/hour`, in-use public IPv4 at `$0.005/hour`, and gp3 at
   `$0.08/GB-month`. S3 Standard, S3 request, DynamoDB request and data-egress rates
   also matched the existing cost report; AWS's EventBridge pricing page still lists
   14 million scheduled calls free and `$1` per million beyond that. Recheck these
   before the exact plan, plus account-level tax and transfer use. The user's runtime
   Owner direction on 2026-12-01 raised the total cap to `$40`. The dated 20-hour
   estimate is `$26.82`; extending the same model to 30 cumulative L4 hours is about
   `$37.09`, leaving `$2.91` modeled headroom. This is not a settled invoice; stop
   earlier if updated attribution or prices make the cap uncertain. The `$10` AWS
   Budget is account-wide and alert-only, not a project hard limit.
   The `$10` AWS Budget is account-wide and alert-only, and its notices have fired; it
   is not a project-level hard limit or a stop mechanism. Cost Explorer is estimated;
   its latest November project-tag query returned `$0.9426`, which does not reconcile
   with tracked compute and does not prove the full project cost.
5. **Exact plan and expiry:** run the account/region/quota/AMI/availability preflight,
   save and review the exact remote-state plan, record its SHA-256, and independently
   count resources. The remaining-work table below is an unvalidated 11-hour planning
   allowance. At the 2026-12-01 01:58 UTC launch, tracked use was 6h 00m 38s; the
   approved 11-hour instance window therefore modeled 17h 00m 38s total, below the
   revised 20-hour target. The modeled total was `$23.7489` with `$1.2511` headroom.
   By the 04:08 UTC live-state check, about 8h 10m 45s had accrued and about 8h 41m
   remained before the fixed 12:50 UTC expiry, projecting roughly 16h 51m 51s total if
   the host runs until expiry. This is a runtime projection, not evidence of settled
   cost; stop earlier if refreshed charges or the cost reserve require it.
   Set each instance's exact expiry to the authorized work session, subject to Terraform's per-plan 12-hour
   guard. Verify the guest shutdown timer and separate one-time AWS scheduled-
   termination path. Record the run-monitor ID, root, PID, and log path for Terraform
   mutation. Do not run concurrent Terraform operations against this state.
6. **Authorization:** the owner has authorized GPU runtime under the revised `$40`
   total cap and existing single-L4 safeguards. If the plan changes instance count/type,
   region, resource boundary, 12-hour-per-renewal limit, cleanup behavior, or
   total project estimate, stop and obtain new authorization. If any prerequisite fails,
   do not apply.

## Recover from an Availability Zone capacity failure

### Initial instance creation failed before EC2 created an instance

AWS availability-zone listings say whether an instance type is offered in a zone. They
do not reserve a physical host or prove that capacity is available at launch time.
`InsufficientInstanceCapacity` is a temporary capacity failure for that instance type
and zone; it is not evidence that the account quota is exhausted or that the entire
zone is permanently full. In this run, EC2 retried `g6.xlarge` in `us-east-1a` 25 times
and reported that capacity could currently be obtained in `us-east-1b`, `1c`, `1d`, or
`1f`. Repeating the same launch in `1a` is not the recovery path.

The failed initial apply left a partial remote state: 11 of the 14 planned resources
exist, but the EC2 instance, volume, and expiry action do not. First confirm the apply
monitor is terminal, then check the Terraform state, tagged instance inventory, exact
account identity, quota, selected-zone offering, expiry, and Budget. The preflight in
`gpu-ec2-plan` repeats the account, quota, offering, instance, and Budget guards.

For a capacity retry, `GPU_EC2_PLAN_MODE=capacity-retry` selects a separate strict
validator path. It accepts five creates (the instance, its scoped expiry policy, the
termination schedule, and a replacement subnet plus route association) and two deletes
(only the old project subnet and its association). Eight retained resources may be
unchanged, or may have their existing `expires_at` value updated to the new reviewed
deadline. When updated, the validator confirms that `tags` and `tags_all` change only
that one value and that all other resource fields remain the same. No other update or
replacement is allowed. The target remains one encrypted, IMDSv2 `g6.xlarge`, with no
inbound rules. Depending on whether the old expiry remains valid, the summary may report
5 creates, 0 or 8 updates, and 2 deletes. Inspect the full plan locally and confirm
the sanitized summary and digest before applying:

```bash
export GPU_EC2_AZ='us-east-1b' # Choose a currently offered alternative after fresh checks.
export GPU_EC2_PLAN_MODE='capacity-retry'
export GPU_EC2_PLAN_FILE="$PWD/.local/gpu-ec2-capacity-retry.tfplan"
make gpu-ec2-plan

# Reuse the same AZ, mode, expiry, and saved plan for the exact-plan check.
export GPU_EC2_PLAN_SHA256='<digest printed by the reviewed plan>'
export GPU_EC2_CONFIRM='apply'
make gpu-ec2-apply
```

The shell values above are examples, not a standing authorization to use that zone or
deadline. Use the owner-approved runtime and expiry that are still in the future. If
launch fails again, do not retry that zone repeatedly: wait for a capacity change or
choose another zone that the fresh AWS error and offering check support. Reconcile the
remote state and instance inventory before creating a new plan. Keep failed logs and
evidence private until sanitized; never commit the binary plan or raw Terraform state.

### Moving an existing stopped instance

An EC2 type offering means AWS supports that type in a zone; it does not promise that
AWS has a free host at this moment. If `start-instances` returns
`InsufficientInstanceCapacity`, first verify that the project instance is still
stopped and its independent termination schedule is enabled. Do not keep retrying the
same zone. The migration path below is limited to replacing this project's stopped
`g6.xlarge`, subnet, and subnet/route association in a different offered zone. It
updates only the Scheduler target and its scoped IAM policy so that the new instance
has the same exact expiry. It refuses if any other managed resource changes.

For the current migration, the source zone is `us-east-1c`, the target is `us-east-1a`,
and the expiry remains `2026-11-30T17:30:00Z`. These are historical execution values;
re-read the persistent goal and AWS state before using any future migration.

```bash
export EXPECTED_AWS_ACCOUNT_ID='<approved 12-digit account ID>'
export AWS_PROFILE=ai-platform-pilot-key
export AWS_REGION=us-east-1
export GPU_EC2_SOURCE_AZ=us-east-1c
export GPU_EC2_AZ=us-east-1a
export GPU_EC2_UBUNTU_AMI_ID='<reviewed Canonical Ubuntu AMI ID>'
export GPU_EC2_EXPIRES_AT='2026-11-30T17:30:00Z'
export GPU_EC2_MIGRATION_RUN_ID='<UTC run ID printed by the plan>'
make gpu-ec2-migration-plan
```

The plan command checks the account, exact remote state, sole project instance, stopped
state, source zone, destination offering, quota, current Budget controls, AMI, and
expiry. It emits a private saved plan and a SHA-256 digest. Inspect the full saved plan
locally; never commit it. Confirm it contains exactly three replacements and two
expiry-related updates, and confirm the replacement remains one encrypted, IMDSv2
`g6.xlarge` with no new ingress. A zone listing still cannot reserve capacity.

Apply only that same artifact after the saved-plan actions, digest, and cost remain
within the active project limits. This old migration example was written under the
previous `$25` / 20-hour plan; the current project authorization is `$40` with a
30-hour planning ceiling and a dated `$37.09` total estimate. Re-read the goal and
refresh the exact cost and resource plan before any future migration. Those current
limits do not authorize a new migration automatically:

```bash
export GPU_EC2_MIGRATION_CONFIRM=migrate
export GPU_EC2_MIGRATION_PLAN_SHA256='<digest printed by the plan>'
make gpu-ec2-migration-apply
```

The apply command rechecks the stopped source instance and current plan digest, then
records the Terraform process ID, root, and private log. If apply fails or its outcome
is uncertain, do not retry; reconcile the exact AWS inventory and remote state first.
After a successful replacement, independently verify the new instance ID and zone,
the enabled Scheduler target, corrected guest timer, SSM availability, and no other
active GPU instance before resuming the prepared GPU work.

Terraform's `formatdate` pattern `HH` is a padded 12-hour clock; `hh` is a padded
24-hour clock. The guest expiry template uses `hh` with a literal `UTC` suffix. The old
`HH` template changed 17:30 UTC into 05:30 while labeling it UTC; a Terraform test now
checks the rendered 24-hour value.

## Historical remaining GPU batch design

The owner extended the cumulative runtime target from 12 to **20 hours**. Four L4
instance lifecycles have used 6h 00m 38s; the remaining time to 20 hours is 13h 59m
22s. Stage all code, model metadata, workloads, incident scripts, evidence capture,
and teardown checks before launch.

The conservative 20-hour all-in estimate is `$26.82`, above the `$25` ceiling. It is
not safe to apply a 20-hour plan under the current financial authorization. The prior
10-hour remaining-work table gave 16h 00m 38s cumulative and `$22.7218` modeled cost,
but did not include time allowance for the three drills added later. Adding one hour
for those three new drills gives an 11-hour planning case: 17h 00m 38s cumulative,
`$23.7489` modeled total, and `$1.2511` below the ceiling. This one-hour allowance is
unvalidated and does not establish that every remaining acceptance criterion will fit.
The exact Terraform plan and refreshed full-cost review must still fit under `$25`.

| Remaining work block | Planned ceiling | Required output |
| --- | ---: | --- |
| Clean-room boot, manual checks, Ansible, Compose, model download, and readiness | 2.5 h | Fresh single-L4 host; driver/CUDA/container checks; verified model digest; real streamed inference |
| Multi-tenant and gateway checks, including cross-replica quota, cancellation, timeout, overload, noisy tenant, and replica recovery | 1.75 h | Actual authenticated responses, shared quota evidence, safe failures, and recovery records |
| Model evaluation and sequential release/reject/rollback | 1.5 h | Candidate gate result and independently verified rollback; stop if provenance or quality gate fails |
| GPU/inference observability, dashboard/trace evidence, scrape interruption and recovery | 0.75 h | Live metrics and trace evidence where supported; one real bounded scrape failure and recovery |
| CUDA profiling / Triton experiments and telemetry join attempt | 1.5 h | Short bounded profile and actual outputs where compatible; record unsupported counters or failures |
| Remaining GPU incident drills, including startup failure/restore, bounded GPU memory pressure, host reboot, bounded cache pressure, and retry amplification | 2.25 h planning allowance; includes 1 extra hour for the three drills added by PR #150 | Sanitized incident reports with observed failure, fix, and verified recovery; allowance is unvalidated and does not guarantee all drills fit |

The container visibility drill in ticket #168 is complete; see its
[live incident report](evidence/incidents/2026-12-01-container-gpu-visibility-drill.md).
For reproduction, `make gpu-ec2-gpu-visibility` uses only the cached, digest-pinned
vLLM image with networking disabled:
first with the NVIDIA runtime and `NVIDIA_VISIBLE_DEVICES=none` plus the `utility`
driver capability, then with `--gpus all`. The first command must exit nonzero and
report no devices in stdout or stderr. The second must
report exactly one L4. It uses `--rm`, does not pull an image, and does not restart serving services. Run it only
after refreshing the instance identity, L4, cached-image, and expiry checks. Until the
result is reproduced on another clean deployment, treat the recorded observation as
laboratory evidence for this host and image revision.
| Evidence export, stop, destroy, and independent cleanup verification | 0.75 h | Sanitized evidence manifest, Terraform destroy record, scoped absence checks |
| **Total remaining planning ceiling** | **11.0 h** | Stop at the reviewed runtime/cost ceiling or earlier; leave the GPU off between sessions. |

Several tasks share setup or recovery, so do not double-count them as separate runs.
The revised 11-hour table is still a planning estimate, not a validated execution
duration. Prepare and validate all incident drills locally first. At the current
estimate it would use 17h 00m 38s cumulatively, under the 20-hour target, while modeling
`$23.7489` and leaving `$1.2511` below the `$25` ceiling. Any GPU work still requires a
fresh identity/state/capacity check, reviewed exact plan, runtime expiry, and complete
cost estimate. If work exceeds the reviewed plan or the cost reserve becomes
insufficient, stop, export genuine partial evidence, destroy the authorized GPU root,
and leave incomplete phases open. Never hide failed attempts or skip evidence to meet
the target. The 20-hour runtime target does not allow exceeding the spending ceiling.

## Before launch: stage locally

Run these on the **local workstation**, from the focused branch that contains the
prepared scripts. They are static checks and do not launch AWS resources.

```bash
git status --short --branch
make verify
make terraform-validate
make gpu-ec2-validate
make gpu-ec2-preflight
```

`make verify` checks the local gateway, dependencies, and Compose syntax.
`make terraform-validate` checks Terraform roots without applying them.
`make gpu-ec2-validate` checks the dedicated EC2 environment's static configuration.
`make gpu-ec2-preflight` checks account, region, requested instance type, quota,
availability, and other implemented launch guards. Confirm the output does not print
credentials. Record failures; do not bypass a guard to keep the schedule.

Before the paid window begins, prepare and review:

- the exact Terraform saved plan and checksum;
- a current resource cost calculation with line items and cost assumptions;
- the exact maximum runtime and absolute expiry timestamp;
- the model revision, container image digest, package versions, and test workload;
- the benchmark matrix and evaluation inputs;
- commands to collect logs, metrics, traces, benchmark JSON, and sanitized screenshots;
- the post-destroy AWS verifier and a list of exactly scoped project resource filters.

Run `make gpu-benchmark-plan` locally to validate the context-safe vLLM workload
matrix and inspect the exact prepared command list. It does not contact AWS, start
Docker, or send inference requests. The paid run uses
`benchmarks/gpu_inference/run_vllm_matrix.py` and stores aggregate results outside
the public repository; it omits per-request response capture. Direct vLLM results
do not include gateway overhead or multi-tenant quotas.
The runner verifies EC2 instance type and region through IMDSv2, confirms an NVIDIA
L4 is visible, limits a batch to 120 minutes by default, and times out a single run
after 10 minutes. These checks supplement, but do not replace, the independent
instance expiry and exact-cost approval.

Do not put the saved plan, Terraform state, AWS output containing identifiers, model
weights, private data, or credentials in public Git.

## Provision and secure access

On the **local workstation**, after the exact plan receives explicit approval:

```bash
make gpu-ec2-plan
# Review the exact plan and checksum with the owner before continuing.
make gpu-ec2-apply
```

The exported account, AZ, AMI, expiry, and reviewed saved-plan digest must remain the
same between plan and apply. The wrapper checks the plan's allowed resources and
security settings twice, including the one-time project schedule's EC2 terminate
target, and prints only a sanitized summary; it also verifies the
expected account before Terraform can create resources. This creates one `g6.xlarge`
only. Use Systems
Manager Session Manager from the local workstation for host administration; do not
open an SSH or application port to the internet. Confirm the instance is SSM-online
before running package installation. If the apply result is uncertain, inspect its
existing PID-based monitor and log; do not rerun Terraform or issue duplicate cloud
calls.

## Host inventory and manual GPU setup

Run on the **EC2 host through Session Manager**. Capture outputs to a sanitized local
evidence bundle. These are commands to execute during the future session, not results
already observed:

Session Manager's Ubuntu shell user can use `sudo`, but Docker's socket is a root-level
control interface. Do not add the login user to the `docker` group just to avoid
`sudo`; membership would grant root-equivalent control. For Docker, Compose, and the
private release files, start a root shell from the repository directory and verify
the identity before continuing:

```bash
sudo -s
cd /path/to/multi-tenant-ai-inference-platform
id -u
pwd
```

`id -u` should print `0`. Replace the repository path with the actual checkout path.
Run the following host-side Docker and release-controller commands in this shell, and
type `exit` to leave it. Do not copy AWS or model-service credentials into shell
history.

```bash
uname -a
lscpu
free -h
lsblk
lspci -nn | grep -i -E 'nvidia|3d controller|vga'
lsmod | grep -E '^nvidia'
nvidia-smi
nvidia-smi -L
nvidia-smi -q
```

Confirm Ubuntu 24.04 x86-64, one NVIDIA L4, expected memory, the encrypted root disk,
and an active NVIDIA kernel driver. An empty `lsmod`/failed `nvidia-smi` before driver
installation is expected; record it as the initial state. After the driver install,
an empty device list or a kernel-module error is a stop condition. Check the running
kernel and matching headers before changing packages.

Install the researched **compute-only/headless** NVIDIA driver using the supported
Ubuntu package method, with kernel headers for the running kernel. Pin the selected
driver branch/version only after checking the current NVIDIA package index and its
CUDA compatibility. Reboot through Session Manager's supported workflow, reconnect,
then verify `nvidia-smi`, `nvidia-smi -L`, and `nvidia-smi -q`. Do not install an old
`.run` file over distribution-managed packages. Avoid switching kernel or driver
branches mid-session unless the documented recovery path is available.

Install Docker Engine and the NVIDIA Container Toolkit from their signed official
repositories. Pin the toolkit package set. Run `nvidia-ctk runtime configure
--runtime=docker`, inspect the resulting daemon configuration, restart Docker, and
verify `docker info`. Do not assume a successful host `nvidia-smi` proves Docker GPU
access.

Run a minimal pinned CUDA base image with `--gpus all` and execute its device-query
or sample workload. Record the immutable image digest and output. Then run PyTorch
GPU validation: print `torch.__version__`, `torch.version.cuda`,
`torch.cuda.is_available()`, device name, and memory; allocate CUDA tensors; multiply
matrices; call `torch.cuda.synchronize()` before timing; verify the result and observe
nonzero GPU activity during the workload. A CPU fallback is a failed GPU check.
The isolated PyTorch wheel and its hash-locked install procedure are documented in
the [CUDA performance lab guide](../../benchmarks/cuda_performance/README.md). Check
free disk before installation; do not add these libraries to the vLLM container.

The current vendor docs recommend distribution packages on Ubuntu and describe a
headless driver path. The current candidate package versions are pinned in the
Ansible role and install manifest, but they are dated research inputs. Recheck package
signatures, availability, exact AMI/kernel support, and the vLLM compatibility
matrix at launch time. Do not treat a static syntax check as proof of a working
driver or GPU container.

## Manual vLLM model serving

First serve the model **manually**, before using Docker Compose. Confirm free disk and
GPU memory, then download only the pinned Qwen 1.5B model revision. The current
research record lists revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, Apache-2.0
metadata, and an expected weight-file digest; recheck the model card, file manifest,
license, and the repository artifact verifier before download. Do not expose or save
any Hugging Face token; this public model is expected to be retrievable without one,
but confirm current access requirements.

For the first pass, use the candidate pinned official `vllm/vllm-openai` image digest
recorded in `RESEARCH_NOTES.md`, after rechecking its architecture, release notes, L4
support, bundled PyTorch/CUDA versions, and host driver minimum. Never use `latest`.
The candidate startup settings should be conservative: one GPU, BF16 only if the live
runtime reports support, 8,192 token context, and a low maximum sequence count. Do
not increase context or concurrency until GPU memory telemetry proves the setting
fits with margin. Keep the manual server bound to loopback or an internal-only
container network.

```bash
docker volume create multi-tenant-ai-inference-platform-gpu-model-cache
docker run --name vllm-manual --gpus all --ipc=host \
  -p 127.0.0.1:8000:8000 \
  -v multi-tenant-ai-inference-platform-gpu-model-cache:/root/.cache/huggingface \
  'vllm/vllm-openai@sha256:<reviewed-image-digest>' \
  Qwen/Qwen2.5-1.5B-Instruct \
  --revision '<reviewed-model-revision>' \
  --served-model-name gpu-default \
  --dtype bfloat16 --max-model-len 8192 --max-num-seqs 2
```

The digest and revision placeholders are intentionally unresolved until the final
preflight. With pinned vLLM 0.34, pass the model ID positionally; the older `--model`
option produces a deprecation warning. Execute from the **EC2 host**, after exporting only non-secret variables
if the chosen model source needs them. For the approved artifact, use the existing
sanitized verifier before model load. Check `/health` and the OpenAI-compatible
`/v1/models` endpoint locally, send one deterministic non-sensitive prompt, then
send a short streamed prompt. Record first-token time, total response time, token
counts, server logs, and `nvidia-smi` before/during/after. Redact prompts and response
content from public evidence. A healthy HTTP process without a successful CUDA model
load is not a passing inference check.

After collecting the server log and measurements, stop and remove only this manual
container before starting Compose. It uses the same named model-cache volume as the
Compose service, so the pinned model does not need a second download:

```bash
mkdir -p /var/tmp/gpu-lab/evidence
docker logs --timestamps vllm-manual \
  > /var/tmp/gpu-lab/evidence/vllm-manual.log 2>&1
docker stop vllm-manual
docker rm vllm-manual
test -z "$(docker ps -q --filter 'publish=8000')"
if ss -ltnH 'sport = :8000' | grep -q .; then
  echo 'Port 8000 is still in use; do not start Compose.' >&2
  exit 1
fi
nvidia-smi
docker volume inspect multi-tenant-ai-inference-platform-gpu-model-cache
```

Review and sanitize the saved log before exporting it. Confirm `nvidia-smi` shows no
active model process. Do not start Compose until the port is free and the cache volume
is present.

Only after the manual request and stream work should the **single-GPU Docker Compose**
deployment in `deployments/single-gpu/` be started. It runs one vLLM server, Redis, and
the existing two gateway replicas. Its `.env.example` contains provisional pins and
must be reviewed before use. Keep Redis and vLLM on the private Compose network; the
gateway ports bind to loopback and should be reached only through Session Manager
port forwarding. The profile reuses Redis quota accounting and is not physical GPU
isolation. Test readiness, shutdown, and restart once, then continue to multi-tenant
work without leaving duplicate model servers active. GPU Compose parsing is checked
locally with `make gpu-compose-config`.

For release preparation, the host controller hashes every file in the exact pinned
Hugging Face model snapshot. From the repository root on the **EC2 host**, run:

```bash
python3 scripts/gpu_release_controller.py model-digest \
  Qwen/Qwen2.5-1.5B-Instruct 989aa7980e4cf806f80c7fef2b1adb7bc71aa306
```

The command reads the project's model-cache volume and prints a SHA-256 digest over a
sorted manifest of relative file paths, file sizes, and each file's SHA-256. It uses
the full snapshot (configuration, tokenizer files, and weight files), resolves Hub
cache symlinks, and rejects links escaping the model cache. The command does not
download weights. This is the digest that the evaluator will record; after evaluation,
compare the resulting MLflow metadata and report with this value. Set
`GPU_MODEL_ARTIFACT_SHA256` to the output and `GPU_SOURCE_COMMIT` to the exact source
commit before running the evaluator. `GPU_MODEL_ID` is the underlying
model repository; the evaluator records it separately from the served API alias.
The evaluator also records the pinned vLLM image and a digest of the exact runtime
settings passed to vLLM. The release API checks those values against the finished
sanitized MLflow run. Never fill a digest by hand or from an unverified source.

The single L4 cannot keep a champion and candidate model loaded together. During a
candidate evaluation, the gateway replicas must be stopped so tenants cannot receive
the unapproved candidate. After the evaluation is exported to MLflow, restore the
recorded champion before creating or approving a plan:

```bash
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml stop gateway-1 gateway-2
# Temporarily set the candidate model, revision, image, and runtime settings in .env.
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml up -d --no-deps --force-recreate vllm
GPU_MODEL_ID="$(sed -n 's/^GPU_MODEL_ID=//p' deployments/single-gpu/.env)"
GPU_MODEL_REVISION="$(sed -n 's/^GPU_MODEL_REVISION=//p' deployments/single-gpu/.env)"
MODEL_ARTIFACT_DIGEST="$(python3 scripts/gpu_release_controller.py model-digest \
  "$GPU_MODEL_ID" "$GPU_MODEL_REVISION")"
sed -i "s/^GPU_MODEL_ARTIFACT_SHA256=.*/GPU_MODEL_ARTIFACT_SHA256=$MODEL_ARTIFACT_DIGEST/" \
  deployments/single-gpu/.env
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml --profile gpu-evaluation run --rm evaluator
# Only after an initial champion has been initialized:
python3 scripts/gpu_release_controller.py restore-active
```

This block is for later candidate evaluation after a champion has been initialized.
For the first model, leave vLLM running after evaluation, build and verify the initial
champion manifest below, then initialize active state. The first run must not call
`restore-active` because there is no recorded champion yet. Candidate evaluation
causes service downtime. Evaluation is not deployment approval.

### Reject a distinct failing candidate through the live release API

The v1 suite is retained at `evaluations/gpu_llm/archive/tasks-v1.json` with its
original SHA-256. The earlier 7B AWQ run using that suite failed the deterministic
structured-output check. This procedure repeats the evaluation against the pinned 7B
artifact and then asks the live authenticated API to reject the failed run. The API
must return HTTP 422 for the quality gate before creating any approval plan.

Run this only on the guarded L4 host within the current expiry and cost limits. First
record the current champion identity and verify the 7B artifact digest. Stop both
gateways, update only `GPU_MODEL_ID`, `GPU_MODEL_REVISION`, and
`GPU_MODEL_ARTIFACT_SHA256` in the private `.env`, and restart vLLM as described in
the candidate-evaluation steps above. Do not route tenant traffic to the candidate.
The candidate values are:

```text
GPU_MODEL_ID=Qwen/Qwen2.5-7B-Instruct-AWQ
GPU_MODEL_REVISION=b25037543e9394b818fdfca67ab2a00ecc7dd641
GPU_MODEL_ARTIFACT_SHA256=cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee
```

Create a restricted output directory for the evaluator container's unprivileged user,
then run the archived suite. It stores only the sanitized report; do not enable
`--show-subjective-response` for this failure drill:

```bash
install -d -o 65532 -g 65532 -m 0700 /var/tmp/gpu-lab/evaluation
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml --profile gpu-evaluation run --rm \
  --volume /var/tmp/gpu-lab/evaluation:/results:rw \
  --entrypoint python evaluator \
  /app/evaluations/gpu_llm/run_evaluation.py \
  --suite /app/evaluations/gpu_llm/archive/tasks-v1.json \
  --output /results/qwen-7b-awq-v1-failure.json
```

The evaluator returns exit code 1 when deterministic checks fail. Preserve its MLflow
run ID from the printed summary, but do not treat the nonzero exit as proof by itself.
Restore the active champion with `python3 scripts/gpu_release_controller.py restore-active`,
then run the authenticated smoke check with `GPU_EC2_SMOKE_CONFIRM=run make gpu-ec2-smoke`.
Only after the 1.5B champion is ready, call the one-shot live rejection helper:

```bash
GPU_EC2_RELEASE_REJECTION_CONFIRM=run \
GPU_EVALUATION_RUN_ID=<failed-mlflow-run-id> \
GPU_EVALUATION_REPORT=/var/tmp/gpu-lab/evaluation/qwen-7b-awq-v1-failure.json \
make gpu-ec2-release-rejection
```

The helper verifies the L4 identity, champion manifest digest, report/run provenance,
failed MLflow metrics, candidate distinction, and owner-only token-file permissions
before it sends one request. It reads the `platform.admin` token without displaying
it. Expected output reports `rejected_before_plan_creation` and the quality-gate
reason. If the response differs, stop and inspect the release database before any
approval action; do not approve an unexpected plan. This experiment does not prove
that an approved candidate can be safely deployed or rolled back.

Live evidence now covers a later Qwen 7B AWQ candidate run on merged source `7162f42`.
The v3 deterministic suite passed six cases, but its subjective summary remains marked
for human review. The release controller restored the recorded 1.5B champion and the
authenticated tenant smoke passed afterward. See the sanitized
[7B AWQ evaluation report](evidence/evaluations/2026-12-01-qwen-7b-awq-v3-evaluation.md)
and its MLflow-backed JSON artifact. No release plan was created from this evaluation.

The archived v1 rejection gate was later completed on merged PR #180 source `34aff70`.
The pinned Qwen 7B AWQ candidate passed five deterministic cases and failed one;
MLflow run `b51819ee46d24fc1b72160341bac0799` records the failed gate. After the
controller restored the 1.5B champion, `make gpu-ec2-release-rejection` returned HTTP
422 with `candidate did not pass deterministic evaluation` and
`rejected_before_plan_creation`. An independent SQLite read found zero release plans.
The final host check confirmed the active champion matches private configuration, all
13 services run, and both gateways and vLLM are healthy. Public evidence is indexed in
[the rejection evidence note](evidence/evaluations/2026-12-01-qwen-7b-awq-v1-live-rejection.md).

During this run, the first attempt used the all-service readiness smoke while both
gateways were intentionally stopped. That helper correctly timed out waiting for those
gateways; the recovery trap restored the champion and its authenticated smoke passed.
For candidate evaluation, keep tenant gateways stopped and rely on Compose's health
checks for the evaluator's actual dependencies, vLLM and MLflow. Do not use the
gateway-aware smoke until after the champion is restored.

The authenticated gateway exposes `POST /gpu-release/v1/plans` for an operator with
the `platform.admin` role and `POST /gpu-release/v1/plans/{plan_id}/approve` for a
different identity with the `release.approve` role. Send no bearer token to shell
history or logs. The API records the plan, its champion/candidate manifests, and the
approver in a shared single-host SQLite volume. The API itself does not inspect the
running process or restart Docker. The host controller requires the exact target
environment `single-l4-lab`, an approved plan, and two distinct actors. It compares
the plan champion with a private active-release record, the live container command and
image, the model-cache volume, and a fresh digest of the full model snapshot. It
checks vLLM at host loopback port 8000 and each gateway replica at loopback ports 8081
and 8082. Compose maps these ports only to `127.0.0.1`; the security group has no
inbound rules. The controller updates only model-serving values in `.env`, restarts
only the `vllm` Compose service, starts the gateway replicas, and restores the previous
model if readiness fails. It checks service readiness, not an authenticated inference
request; perform the separate tenant smoke test after deployment.
It does not create a traffic-weighted canary or promise zero downtime. The live
`restore-active` path has now run on EC2/L4 and passed artifact, container, and
readiness checks. Plan creation, independent approval, candidate promotion, and
automatic rollback on a failed deployment remain locally fake-tested; they have not
yet run on EC2 or an L4.

`GPU_SOURCE_COMMIT` identifies the checked-out platform source used to build and
evaluate the release. The host controller requires a candidate evaluation's source
commit to match this guarded checkout pin. Promoting or restoring a model changes
model-serving values but preserves `GPU_SOURCE_COMMIT`; an older champion manifest
may retain its original evaluation source without changing the current platform
checkout or making the next guarded deployment fail provenance validation.

For the initial model, after vLLM has loaded the pinned snapshot, calculate its digest
as shown above and set `GPU_MODEL_ARTIFACT_SHA256` in `.env` before evaluation. Run the
evaluator, then download the sanitized MLflow report to
`.local/gpu-release/initial-report.json` through the loopback-only MLflow UI. Create a
runtime configuration file that matches `.env` exactly, for example:

```json
{
  "served_model_name": "gpu-default",
  "dtype": "bfloat16",
  "max_model_len": 8192,
  "max_num_seqs": 2,
  "max_num_batched_tokens": 8192,
  "gpu_memory_utilization": 0.85,
  "tensor_parallel_size": 1
}
```

Create a champion manifest from that report and the digest just computed:

```bash
VLLM_IMAGE="$(sed -n 's/^VLLM_IMAGE=//p' deployments/single-gpu/.env)"
GPU_SOURCE_COMMIT="$(sed -n 's/^GPU_SOURCE_COMMIT=//p' deployments/single-gpu/.env)"
MODEL_ARTIFACT_DIGEST="$(python3 scripts/gpu_release_controller.py model-digest \
  Qwen/Qwen2.5-1.5B-Instruct 989aa7980e4cf806f80c7fef2b1adb7bc71aa306)"
python3 scripts/gpu_release_controller.py manifest-from-report \
  .local/gpu-release/initial-report.json \
  --model-id Qwen/Qwen2.5-1.5B-Instruct \
  --model-revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306 \
  --model-license Apache-2.0 \
  --model-artifact-sha256 "$MODEL_ARTIFACT_DIGEST" \
  --vllm-image "$VLLM_IMAGE" \
  --runtime-config .local/gpu-release/runtime-config.json \
  --source-commit "$GPU_SOURCE_COMMIT" \
  --alias champion \
  --output .local/gpu-release/champion.json
```

For the initial model, start both loopback-only gateway replicas so the controller can
verify their health endpoints, then initialize the active champion. For later model
changes, apply only an approved plan:

```bash
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml up -d --no-deps gateway-1 gateway-2
python3 scripts/gpu_release_controller.py initialize /path/to/champion-manifest.json
python3 scripts/gpu_release_controller.py apply '<approved-plan-uuid>'
```

The apply command prompts for a short-lived `platform.admin` token without echoing or
storing it. If the process or instance stops during replacement, first run
`python3 scripts/gpu_release_controller.py recover`; it reapplies the last private
active manifest, verifies the model snapshot, and starts the gateway replicas. These
commands are prepared and fake-tested only; their first real execution requires the
authorized L4 batch.

## Gateway, telemetry, measurements, and recovery

Use the prepared test tenants: customer support, internal engineering, and research.
For each, capture successful authenticated inference, unauthorized model denial,
invalid identity rejection, spoofed-header rejection, request/token/concurrency
quota rejection, and a short stream. Confirm Redis meters across both gateway
replicas and that failed/cancelled requests release concurrency reservations.
Simulate Redis loss and one gateway restart with the prepared bounded drill. Do not
record customer prompts or secrets.

The live L4 cancellation drill uses the customer-support identity and alternates four
stream requests between gateway ports 8081 and 8082. It reads one event, closes the
client connection, then checks that both the process-local active gauge and shared
Redis lease count return to zero. It performs a short inference after cancellation to
verify recovery. The command is bounded to at most six requests and requires an
explicit shell confirmation:

```bash
GPU_EC2_CANCEL_STREAM_CONFIRM=run make gpu-ec2-cancel-stream
```

The helper checks that the token file has owner-only permissions and never prints
tokens or response content. It refuses to proceed if an earlier customer-support
lease remains active. Its real result is a sanitized JSON line; record that line in
the incident evidence and journal. The earlier first pass used a temporary equivalent
command and confirmed four cancellations, but did not perform the final recovery
request; repeat this repository helper after its PR has merged.

Start DCGM Exporter, Node Exporter, Prometheus, Grafana, Alertmanager, and Tempo only
after the model and gateway are ready. Verify scrape targets and real series before
the benchmark. Capture utilization, framebuffer memory, temperature, power if
exposed, GPU clocks, CPU/memory/disk, vLLM queue/cache, gateway latency, request/token
counts, errors, and traces. Run one alert drill after checking the expression against
live samples; avoid concurrent Nsight/DCGM profiling-counter collection.

Run the prebuilt benchmark matrix in order: one warm single request; concurrency 1,
2, 4, 8 (and 16 only if capacity allows); a small set of context/output lengths;
then the prepared tenant-contention and overload cases. Warm up, use monotonic
clocks, synchronize GPU measurements, record repeated samples, and preserve raw
JSON outside public Git. Do not compare results when prompt/output shapes differ.
Stop a test on out-of-memory, runaway queue growth, disk pressure, or when remaining
runtime/cost reserve becomes insufficient.

Run the bounded CUDA C++ and PyTorch labs before LLM benchmarks. Check the Triton
plan locally with `make gpu-triton-plan`; on the approved host, use the separately
confirmed `make gpu-ec2-triton` wrapper. One short Nsight Systems capture of the CUDA
C++ vector-add exercise is now recorded in the benchmark report and evidence manifest.
It shows the host/API/kernel timeline, not representative serving performance. Repeat
it only when a clean-room run requires fresh evidence. Run Nsight Compute only if its
CLI and hardware counters are available; counter replay changes timings and may require
administrator access.
Record counter restrictions instead of changing driver policy. Do not collect Nsight
and DCGM hardware counters concurrently, and keep both report files private outside
Git. This adds a small bounded profiling exercise to the GPU batch, not a separate
instance session.

The static direct-server matrix is defined in `benchmarks/gpu_inference/workloads.json`.
It starts with 256/64, 1,024/128, and 4,096/128 input/output token shapes; uses 100
measured prompts after five warm-ups and three repetitions; and holds short-prompt
concurrency 16 behind an explicit operator flag. Check measured GPU memory and actual
tokenizer/context behavior before enabling that level. A separate authenticated
gateway benchmark is still required to measure gateway overhead and tenant admission.

Run deterministic model evaluations only after inference is stable and MLflow/vLLM
health checks pass. Use the one-shot `evaluator` Compose profile to send the versioned
synthetic tasks to vLLM and upload the suite digest, model revision, aggregate gate
metrics, and sanitized report to the private MLflow tracking server. The MLflow
service uses SQLite and a local artifact directory on the encrypted instance volume;
its host port is loopback-only and reachable for review through Session Manager
forwarding. It is disposable, so export the evaluation artifact and run metadata before
teardown. Check that no prompt or completion text was logged. Demonstrate candidate
rejection and sequential known-good rollback. With one L4, do not claim concurrent
zero-downtime canary traffic. Perform incident drills only when their fault and
recovery procedures are staged and reversible. Store each real incident's failure and
recovery evidence separately.

The bounded noisy-tenant check uses exactly three requests. It starts one 1,024-token
research request through gateway 8081 and waits for its active gauge. While that
request remains active, it checks that a second research request through gateway 8082
is rejected by the tenant request-admission limit. It then sends one short
customer-support request through gateway 8082 and samples both tenant gauges while
the support request is in flight. A pass requires both gauges to overlap, real vLLM
HTTP 200 for support before the first research response completes, the expected
research HTTP 429, and zero admission state afterward. The helper has a three-minute
host limit, per-request timeouts, a 45-second overlap bound, and explicit confirmation.
If either gauge is absent, or support only succeeds after research ends, the result is
incomplete. This tests logical scheduling on one shared L4, not physical isolation.

### Bounded retry-amplification drill

`make gpu-ec2-retry-amplification` requires
`GPU_EC2_RETRY_AMPLIFICATION_CONFIRM=run`. The helper checks the expected L4, both
gateway readiness endpoints, vLLM readiness, and clear tenant admission state. It
then stops only the named `vllm` Compose service, sends exactly two authenticated
requests through gateway 8081 as one original client operation plus one retry, and
requires the gateway to return HTTP 502 for both. It records status codes and the
number of distinct request IDs, never the prompt, response body, or token. This gives
a measured 2x client-attempt factor under an explicitly bounded retry; the gateway
adapter itself does not retry inference calls. The helper restores vLLM in a
`finally` block, waits at most four minutes for readiness, runs the authenticated
multi-tenant smoke, and confirms Redis admission state and gateway active gauges are
zero. The host wrapper allows eight minutes for recovery and verification. The test
briefly makes the model backend unavailable on this single-host lab, so schedule it
only within the live instance window and never run it during another GPU operation.

## Evidence export and teardown

Before ending the paid window, copy sanitized outputs to the reviewed evidence
location and update the manifest with date, commit, instance/GPU/software/model
metadata, and what each file proves. Uploading evidence to a paid external service is
not assumed; include storage and transfer in the cap. Confirm no sensitive prompt,
token, IP, account ID, private key, raw Terraform state, or saved plan is public.

Then stop the Compose stack, export logs/metrics/traces, stop or terminate the
instance through the reviewed project teardown wrapper, and use the project-only
read-only cleanup verifier. A termination request is not cleanup proof: verify
instance termination, delete-on-termination volume handling, and scoped project
network, IAM, Scheduler, and address resources. Do not remove the shared backend or
other projects' resources. Record estimated runtime cost and retrieve actual billing
evidence when available. Until billing settles, label it as an estimate.

### Promote and roll back a release (2026-12-02 procedure)

1. Run the candidate evaluation at the **same source commit as the checkout**
   (`GPU_SOURCE_COMMIT` in `.env`). After `restore-active`, the `.env` digest reverts to the
   champion's value, so write the candidate's verified digest into `.env` before the evaluator
   runs. The gate rejects a mismatch with HTTP 409 at plan time.
2. Create the plan with the platform-admin identity, using the **recorded active manifest** as the
   champion (`.local/gpu-release/active-release.json`, field `manifest`). A manifest rebuilt from a
   report carries a new `created_at` and a different hash, and apply refuses it.
3. Approve with a separate release-approver identity, then apply through the controller's
   `apply` command, which reads the admin token at a prompt.
4. Run the authenticated smoke test. For a rollback, the candidate is the earlier champion's
   evaluation at the current source commit, and the champion is the recorded active manifest.

Cross-repository promotion (for example 1.5B to 7B AWQ) is allowed when both manifests serve
the same registry name, `gpu-default`; see PR #194.

## Repeat host configuration with Ansible

Complete the manual NVIDIA driver, CUDA, Docker, Container Toolkit, container, and
PyTorch exercises first. This teaches the layers Ansible will manage. Then follow
[`infrastructure/ansible/README.md`](../../infrastructure/ansible/README.md) from a
root shell on the EC2 host, reached through Session Manager. The playbook uses a
local connection; running it on the Mac would configure the Mac.

Review the dated package pins and check-mode diff before applying. The playbook does
not reboot. If the driver changed, use the documented SSM reboot process, reconnect,
and rerun the play. Record both Ansible outputs. The second run should report zero
changes. Then independently repeat the `nvidia-smi`, `nvcc`, Docker GPU-container,
and PyTorch computation checks. A zero-change Ansible run only shows the configured
packages and files are stable; it does not prove GPU computation works.

After completing that manual pass, the guarded host wrappers documented in the
[manual reproduction guide](MANUAL_REPRODUCTION_GUIDE.md#use-the-guarded-host-operation-wrappers-after-the-manual-lesson)
can repeat configuration, build/deploy Compose, run the bounded tenant smoke,
evaluation and benchmark, execute the Redis outage drill, and capture a private host
snapshot. They are prepared automation, not executed evidence. Each host action checks
the exact EC2 identity and visible L4; workload actions also require a distinct
confirmation variable. Keep their runtime inside the reviewed batch. A confirmation
variable does not grant spending approval.

## Current research set and compatibility decision

The 2026-11-30 research record contains metadata-verified candidates: Ubuntu 24.04 amd64;
NVIDIA driver R580.196.11; CUDA Toolkit 13.0.3; NVIDIA Container Toolkit `1.20.2-1`;
Docker Engine 29.9.3 and Compose plugin 5.8.1; PyTorch `2.14.0+cu130` for CPython
3.12; and the vLLM OpenAI image `v0.34.0` with an AMD64 digest. These are **not final
hardware-validated pins** and no compatibility has been proven on the L4. The vLLM
`v0.34.0` release identifies its default Docker image as CUDA 13.0/PyTorch 2.14.0;
the versioned package-install guide displayed a CUDA 12.9 binary path. This project
uses the pinned Docker image, not the separate vLLM wheel path. NVIDIA CUDA 13.0
release notes require driver 580.65.06 for minor-version compatibility, and the
selected R580.196.11 driver meets that floor. The standalone PyTorch CUDA 13.0 wheel
is isolated from vLLM's bundled stack. The host CUDA Toolkit is needed for
`nvcc`/CUDA C++ labs, but not merely to run the vLLM container. Recheck signed APT
metadata on the host, then treat all package pins as unverified until GPU computation
and inference succeed. See the dated evidence in
[`RESEARCH_NOTES.md`](RESEARCH_NOTES.md#2026-11-30-final-metadata-and-compatibility-refresh-before-the-gpu-plan).

Before launch, recheck these official sources and update the compatibility record:

- [AWS G6 instances](https://aws.amazon.com/ec2/instance-types/g6/) and [EC2 accelerated instance guide](https://docs.aws.amazon.com/ec2/latest/instancetypes/ac.html): L4 model, vCPU/RAM/VRAM, storage/network capabilities, and supported region/AZ.
- [NVIDIA Ubuntu driver installation guide](https://docs.nvidia.com/datacenter/tesla/driver-installation-guide/latest/ubuntu.html): running-kernel headers, signed repository, driver pinning, headless packages, reboot and verification.
- [NVIDIA CUDA Linux installation guide](https://docs.nvidia.com/cuda/cuda-installation-guide-linux/): supported Ubuntu/kernel/compiler matrix and toolkit installation without an unintended driver replacement.
- [NVIDIA Container Toolkit install guide](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html): supported host driver, signed apt repository, pinned packages, Docker runtime setup.
- [PyTorch install selector](https://docs.pytorch.org/get-started/locally/) and [CUDA availability check](https://docs.pytorch.org/docs/stable/generated/torch.cuda.is_available.html): matching wheel and actual device validation.
- [vLLM GPU install guide](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/), [Docker guide](https://docs.vllm.ai/en/latest/deployment/docker/), [engine arguments](https://docs.vllm.ai/en/latest/configuration/engine_args/), and [Qwen2.5-1.5B-Instruct model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct): supported runtime, image and model constraints.
- [NVIDIA DCGM Exporter](https://github.com/NVIDIA/dcgm-exporter) and [Prometheus getting started](https://prometheus.io/docs/prometheus/latest/getting_started/): metric collection and target validation.

## Failure stop conditions

Stop and preserve diagnostics if the AWS account/region differs, applied quota is
below four, the exact plan differs, the price envelope exceeds the cap, the expiry
mechanism is absent, SSM is unavailable, the host image/architecture differs, the L4
is missing, the driver fails to load, Docker cannot see the GPU, model integrity
fails, vLLM reports incompatible kernels, GPU memory approaches exhaustion, prompts
appear in telemetry, shared tenant accounting fails, a reservation leaks, or teardown
verification finds a project resource left behind. Investigate without rerunning
mutations until current state is known.

## Evidence status

This document is static preparation. The owner reports quota approval and the CLI
confirms the applied vCPU value, but this document does not demonstrate live
availability/capacity, infrastructure, installed software, model download, GPU
execution, inference, benchmark measurements, alert behavior, incidents, or teardown.
