# GPU Lab Implementation Status

**Updated:** 2026-11-30 17:08 UTC. PRs #137–#140 are merged; draft PR #141 is open at `2eedae6`, and all six required checks passed in run `46468661057`, including local end-to-end. No PR review has been submitted. The bounded GPU batch is over and the GPU Terraform root has been destroyed. The reviewed plan reported 14 destroys and no creates/changes; the independent scoped verifier and empty remote state list passed. Ubuntu/NVIDIA/CUDA/PyTorch, Ansible idempotency, Qwen/vLLM streaming, authenticated tenant inference, live GPU metrics, the 33-run direct vLLM matrix, and gateway admission comparison passed. The 1.5B v3 evaluation passed six deterministic checks; its subjective summary still needs owner review, so no model release is claimed. The 7B v3 redeployment was refused before Compose by the source-commit guard. A controlled Redis outage caused both gateways to fail closed and triggered the Prometheus `RedisTargetUnavailable` alert; Redis was restored. The reason two gateway containers were stopped before that drill remains unknown. Two L4 lifecycles total 5h 12m 6s (5.2017 hours); at `$0.8048/hour`, GPU compute is estimated at `$4.19`, excluding IPv4, disk, shared bootstrap use, taxes, and billing adjustments. Cost Explorer is estimated: the account-wide total is a little over `$25`, while the project-tag subset is below `$1` and incomplete versus the compute estimate. Settled project cost is unavailable. The 12-hour tracked GPU runtime limit was not exceeded; total project spend against the `$25` ceiling cannot be confirmed from available settled billing. Remaining: owner review, governed release/rejection/rollback, broader failure and quota checks, trace/dashboard and profiler evidence, time-aligned telemetry analysis, clean-room reproduction, final learning/report outputs, and PR #141 review/merge.

**Current deployment implementation:** `make gpu-ec2-configure` and `make gpu-ec2-deploy` invoke `scripts/gpu-ec2-host-action.sh`. After the earlier Compose correction (`f061acd`), the fresh L4 host successfully ran the full profile, including vLLM, MLflow, Redis, two gateways, DCGM Exporter, Node Exporter, Prometheus, Grafana, Alertmanager, OpenTelemetry Collector, and Tempo. The benchmark exposed a separate image portability bug in the runtime-version probe (`python` versus `python3`); commit `e3e348c` fixes it and adds a regression test. See the [GPU batch runbook](GPU_BATCH_RUNBOOK.md), [Ansible host guide](../../infrastructure/ansible/README.md), and [single-GPU profile](../../deployments/single-gpu/README.md).

**Owner direction update (2026-11-29):** finish the project without DavDeploy. The earlier handoff instruction is superseded. `DAVDEPLOY_HANDOFF.md` is deprecated and points to the repository-owned deployment instructions. No AWS infrastructure or GPU phase is claimed complete by this change.

**Non-GPU validation on merged source `21c8b2a` (2026-11-29):** Ruff passed; pytest passed 285 tests with 2 skipped; `pip-audit` found no known vulnerabilities; local and single-GPU Compose configs passed; GPU observability validation passed; benchmark, gateway benchmark, evaluation, CUDA, and Triton dry-runs passed; docs links passed for 54 files; cloud-delivery contract validation passed; bootstrap, existing AWS, and GPU Terraform roots validated, including 12 GPU-root tests. The Ansible command was absent from the workstation environment; the `ansible` CI job in run `46268454308` passed. A first test attempt in the clean worktree failed because generated ONNX fixtures were absent; the fixtures were generated with the repository script and the full test suite then passed. See ticket #105 and the journal for details.

**Package-index refresh (2026-11-29):** exact NVIDIA CUDA, NVIDIA Container Toolkit, Docker, and PyTorch pins remain available in their official indexes, with matching recorded checksums. This is static metadata evidence only; signatures and installation remain unverified on Ubuntu. See ticket #107. PR #107 merge and current handoff gates are recorded in ticket #108.

**Fresh launch preflight (2026-11-29 15:01 UTC):** the configured identity matched the expected account; the pinned Canonical AMI, 4-vCPU quota, `g6.xlarge` offering in `us-east-1c`, and no-active-project-instance guards passed. Preflight stopped with `HeadBucket` 404 for the exact state bucket. Independent exact-name calls confirmed the project lock table and Budget are absent, with zero subscribers. No AWS mutation occurred. See ticket #109. PR #109's merge and non-GPU handoff status are in ticket #110.

**PR #110 merge (2026-11-29 15:39 UTC):** PR #110 merged as `fc0ec1f`; all six CI jobs passed in run `46278993003`, including local end-to-end, and the automated review completed with no findings. The source branch was deleted locally and remotely after GitHub confirmed the merge. A fresh invocation of `make gpu-ec2-preflight` stopped before AWS calls: first the approved expected-account value was unset; after setting it with the existing profile and region, the script required an exact AZ before continuing. No arbitrary expiry was supplied, no AWS request or mutation occurred, and no GPU instance or spend was created. This is a historical tool-discovery record, not a deployment requirement.

**Read-only AWS reconciliation (2026-11-29 15:58 UTC):** the authenticated account matched the configured project account without printing its identifier. The On-Demand G/VT quota remained 4.0 vCPUs, and AWS listed `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. Exact project-tag filters returned zero active GPU instances. Exact-name queries returned zero project state buckets, lock tables, and Budgets. This is scoped inventory and does not rule out untagged resources. The live budget-alert subscriber could not be checked because the Budget is absent. These were read-only calls; no plan, apply, AWS mutation, GPU use, or spend occurred. See ticket #112.

**PR #112 merge (2026-11-29 16:08 UTC):** PR #112 merged as `e4a9444`; all six CI jobs passed in run `46281712756`, including local end-to-end, and automated review found no issues. The source branch was removed locally and remotely after GitHub confirmed the merge. `make gpu-docs-validate` passed for 63 Markdown files and `git diff --check` passed before publication. No AWS action or GPU work occurred. See ticket #113.

**Artifact metadata refresh (2026-11-29):** the current vLLM latest-release API still returns `v0.34.0`; Docker Registry metadata returns the same multi-platform and AMD64 digests already pinned in the host manifest. Hugging Face metadata for the exact Qwen commit still reports Apache-2.0 and the recorded BF16 weight size and SHA-256. These are metadata checks only; no weights or image layers were downloaded and no L4 compatibility was demonstrated. Four observability images pulled for local validation were removed after use; no containers remained. The host filesystem still reports 2.3 GiB free.

**Historical launch gates (resolved for the completed batch):** the earlier first-host lifecycle and migration used reviewed exact plans; the CUDA numerical tolerance was corrected, pricing/capacity were refreshed, expiry controls were set, and current-head CI passed before the second apply. These records are historical; no GPU host currently exists.

**Read-only AWS reconciliation (2026-11-29 12:03 UTC):** the configured CLI identity
matched the expected account without printing its number. The approved quota reads
4.0 vCPUs. Exact project-tag queries found no tagged EC2 instances or resource-group
resources; exact-name queries found no Terraform state bucket, lock table, or project
Budget. No local Terraform state files were found in the primary checkout or isolated
PR worktree. Untagged or differently named resources are not ruled out.

**Cost-input update (2026-11-29 12:30 UTC):** a targeted `AWSDataTransfer` catalog
query matched US East internet egress at `$0.09/GB` for the first tier beyond the
shared free allowance. PR #100 converts the reserved 1 GiB to 1.073741824 decimal GB
and updates the provisional 12-hour estimate to `$18.60`, with about `$6.40` headroom.
The final plan and account-level free-transfer balance and tax treatment remain unverified. AWS’s official EventBridge pricing page lists 14 million Scheduler invocations per month in the Free Tier and `$1` per million above it. The Price List catalog did not expose a separate Scheduler service definition, but the official pricing page was retrieved and checked on 2026-11-29. Keep the `$0.01` reserve because account-wide Free Tier consumption is unknown; this covers 10,000 billed invocations at the published rate.

The detailed phase table below is a historical preparation snapshot; it predates the
final merges through PR #94. Use the current summary above and the linked goal, tickets,
validation entries, and execution journal for present status. Historical incident
details remain in their incident reports; old CI state is not current CI state.

The designated PR #95 local clean-room cycle passed in run `46255752169`: install, local
bootstrap, smoke, flagship demo, verification, and project-scoped cleanup. Routine
updated-head local-e2e CI also passed in runs `46257055057` and `46257728942` after the
Budget code and documentation updates. The live Budget is
absent, so its full alert configuration is covered by mocked preflight tests only.

| Phase | Status | Evidence / next gate |
| --- | --- | --- |
| 1. Audit, research, architecture | Complete | Direct source audit, baseline validation, proposed diagrams, official-source research, risk register, backlog, and evidence records are merged and linked. |
| 2. Single-L4 EC2 Terraform | Provisioned and destroyed; scoped cleanup verified | Two bounded lifecycles used one `g6.xlarge` at a time. Destroy run `20261130T161917Z` reported 14 destroyed, with zero creates/changes. The scoped verifier found project GPU/network/IAM/expiry resources absent, and remote `terraform state list` was empty. Shared backend and Budget remain intentionally outside this root. |
| 3. Ubuntu/NVIDIA/CUDA/Ansible | Manual and automated setup passed on the fresh host | Ubuntu 24.04, driver 580.196.11, CUDA Toolkit 13.0.3, Docker 29.9.3, NVIDIA Container Toolkit 1.20.2, and hash-locked PyTorch 2.14.0+cu130 ran on the L4. A pinned CUDA container and real synchronized PyTorch computation passed. Ansible's second real run reported `changed=0`; repeat idempotency is demonstrated for this host. |
| 4. CUDA performance lab | Real computation measured; profiling and Triton remain | The corrected BF16 and FP16 numerical gates passed for matrix sizes 256, 512, and 1024. The vector-add correctness check passed; CPU, CUDA kernel, H2D, and D2H medians were captured. Nsight profiling and Triton execution have not yet been validated. |
| 5. vLLM and Qwen serving | Manual and Compose inference passed | Pinned Qwen revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` and artifact digests were verified. vLLM 0.34.0 passed health, model listing, real completion, and stream checks; the Compose vLLM service and both gateways became ready on the L4. |
| 6. Multi-tenant GPU gateway | Real tenant inference and fail-closed Redis outage passed; other quota/failure coverage remains | Three signed tenants completed real inference through both gateway replicas; streamed inference passed. Invalid identity returned 401, model denial returned 403, tenant-header spoofing did not override signed identity, and the live Redis outage returned HTTP 503 from both gateways before successful recovery. Explicit cross-replica quota exhaustion, cancellation accounting, and overload remain. |
| 7. GPU/AI observability | Live scrape/metric checks and one Prometheus alert firing passed; dashboard/trace evidence remains | Prometheus reports all six scrape targets healthy; DCGM L4, vLLM, and tenant-labeled gateway metrics are present; Grafana and Prometheus health checks pass. A bounded Redis outage triggered `RedisTargetUnavailable` and Redis recovered. External Alertmanager delivery, dashboard screenshots, and trace correlation remain. |
| 8. Benchmarks and FinOps | Direct and gateway benchmarks executed; cost/telemetry analysis remains | The official vLLM runner completed 33 included runs (3,300 successful requests), replacing one terminal-affected run in isolation. The authenticated gateway comparison completed with 18 concurrent requests, 6 successful and 12 rejected by logical admission. Sanitized aggregates and chart are in `benchmark-results/`; calculate cost per token and correlate telemetry before acceptance. |
| 9. Evaluation and releases | 1.5B v3 deterministic gate passed; human review and release/recovery remain | 1.5B v1 failed two checks; 7B v1 failed JSON; 1.5B v2 passed JSON but failed terminology. 1.5B v3 passed all six deterministic checks on the L4. The summary case still requires owner review and the candidate has not been approved or released. Governed release/rollback remains open. |
| 10. Incidents and recovery | Live Redis outage, Prometheus alert, and recovery passed; other drills remain | The first precheck found stopped gateways; starting the existing containers restored readiness, but why they were stopped is unknown. The bounded Redis drill returned HTTP 503 from both gateways; a 75-second follow-up triggered `RedisTargetUnavailable`; Redis recovered. See `incidents/INCIDENT-GPU-REDIS-001.md`. External alert delivery, dashboard correlation, exact recovery duration, and other incidents remain. |
| 11. Automation and CI | Terraform, Ansible, and Compose host paths used successfully; clean-room proof pending | Terraform applied the reviewed migration; Ansible configured the host idempotently; guarded deployment started the full Compose stack. Static/CI and local validations continue; final repeatable automation and teardown evidence remain. Paid cloud steps are excluded from ordinary PR CI. |
| 12. Clean-room and teardown | Teardown verified; clean-room and final outputs remain | The one fresh Ubuntu L4 lifecycle was manually configured, automated with Ansible, and deployed. The final 14-resource GPU-root destroy and independent absence checks passed. The clean-room reproduction, evidence packaging, final cost reconciliation, and PDF/Word reports remain. |

## Baseline verified directly

- FastAPI gateway with Ed25519 signed identities, tenant/model authorization, Redis-backed request/token/concurrency admission and metering, routing, streaming, telemetry, CPU ONNX and vLLM adapter modules.
- Historical local Compose and clean-room evidence use CPU ONNX. The 2026-11-30 batch now also demonstrated authenticated GPU inference through both gateway replicas for three synthetic tenants; remaining cross-replica quota, failure, and cancellation acceptance checks are still open.
- Existing Terraform root is an EKS and managed-services contract; existing Kubernetes vLLM manifests are not the EC2 deployment.
- Gateway vLLM response accounting and token estimation need direct tests and design review before GPU integration.
- Baseline on `main` reported 84 advisory records across seven transitive packages and failed `make verify`. PR #31 added shared minimum-version constraints and is merged as `17879ae`; local verification, image build, clean-room evidence, and required GitHub checks passed. See ticket #31 and `docs/governance/VALIDATION.md`.
- Historical validation is documented in `docs/governance/VALIDATION.md`; this session's local results are not GPU evidence.
- First L4 batch runtime was about 1.25 instance-hours. The GPU root is destroyed; project-tag billing remains unallocated and estimated.
- The prior CPU baseline has two recorded clean-room cycles. This GPU goal requires one successful end-to-end clean-room reproduction; rerun only to recover from a failure or verify a material fix.

## Authorization and resource tracking

- Initial project ceiling: **USD $25 maximum**. The owner authorized AWS resource
  creation, including the GPU deployment, within this ceiling and the documented
  single-L4, exact-plan, expiry, and teardown controls.
- GPU instance-hours used: **about 1.25 hours** for the first bounded batch (instance lifecycle timestamps; billing may differ).
- AWS resources created by this goal: seven bootstrap resources (state bucket and
  controls, lock table, and notification Budget). Their state is in encrypted S3 at
  `bootstrap/us-east-1/terraform.tfstate`; see ticket #134 for verification evidence.
- Independent GPU inventory after the 2026-11-30 destroy found no active tagged GPU
  instance, project GPU volumes/network resources, or GPU Terraform state. This does
  not rule out unrelated or untagged account resources.
- On-Demand G/VT applied quota: **4.0 vCPUs**. `g6.xlarge` is listed in five
  `us-east-1` zones. Neither quota nor offering guarantees available host capacity.
- The `$10` notification Budget is account-wide and alert-only. Its notices fired
  because the account's estimated total had already crossed the thresholds. The
  project `$25` ceiling is controlled by scope review, runtime limits, and teardown;
  AWS Budget alerts do not stop spend.
- Cost Explorer remains estimated. The latest month-to-date query returns an estimated
  account-wide total a little over `$25`, while the project-tag result is under `$1` and
  incomplete versus the `$4.19` compute estimate. Do not treat either as the settled
  GPU-project bill. Exact account details remain private.
- 2026-11-30 Price List refresh: shared Linux `g6.xlarge` **$0.8048/hour**, in-use
  public IPv4 **$0.005/hour**, gp3 **$0.08/GB-month**. S3, DynamoDB, Scheduler and
  egress terms match the existing estimate; the exact plan and account-level tax remain
  to be checked. See `COST_REPORT.md`.
- Credentials, account identifiers, private contact details, raw state and saved plans
  are not recorded in public documentation.

**GPU batch runbook:** [GPU batch runbook](GPU_BATCH_RUNBOOK.md) groups preflight,
manual driver/CUDA/container/PyTorch setup, vLLM, tenant validation, telemetry,
benchmark/evaluation, evidence export, and teardown. On the terminated fresh host,
manual GPU setup, Ansible idempotency, Compose deployment, real tenant inference, and basic
metrics have passed. The direct vLLM matrix and gateway comparison are complete.
Initial 1.5B and 7B v1 evaluations and 1.5B v2 rejected candidates. The 1.5B v3
deterministic gate passed, with one subjective response pending owner review and no
release. Evaluation/release recovery,
controlled incident drills, full dashboard/alert/trace checks, and evidence export remain.
The Compose profile uses one vLLM service,
two loopback-only gateways, and shared Redis; it is one host and does not provide high
availability or physical tenant isolation.

## Current Next Actions

1. Finish final evidence and cost notes. Two GPU lifecycles totaled 5h 12m 6s; the
   known compute estimate is `$4.19`, while total settled project billing is unavailable.
2. Complete the human review and release/rollback gates if they can be done without
   overstating evidence. Record the subjective summary as unresolved if owner review is
   unavailable. Do not bypass the failed 7B provenance guard.
3. Finish the clean-room reproduction, learning/report documents, PDF/Word artifacts,
   and static validation. Update PR #141, run current-head CI, address review feedback,
   and merge only when gates pass. The GPU root is destroyed; any further L4 work must
   pass a fresh exact cost/resource review under the existing `$25` cap.

Update this table and the detailed goal after each implementation package. A phase is complete only when its acceptance gate has actual evidence.
