# GPU Lab Implementation Status

**Updated:** 2026-11-30 05:47 UTC. PR #132 merged as `c3e2131`; PR #133 corrects the bootstrap post-apply verifier and records current AWS and billing evidence. The owner authorized all AWS resource creation, including GPU work, within the existing $25 project ceiling and safety controls. The authorized seven-resource bootstrap apply completed; private state contains seven managed resources plus one Terraform data source. S3 encryption, versioning, ownership controls, and public-access block are live; the lock table is ACTIVE and pay-per-request. The $10/month account-wide Budget has 50%, 80%, and 100% actual-cost notifications, and AWS delivered all three messages to its configured subscriber. Cost Explorer reports non-zero account-wide month-to-date costs, marked estimated. At the time of the first tag-filtered query, the `project` and `cost_scope` cost-allocation tags were inactive; both are now active, but tagged data may take time to appear. Exact account billing detail is held in a mode-600 local note, not this public repository. No active project GPU instance exists. Next: merge the state-verifier fix, migrate bootstrap state to the S3 backend, refresh the full GPU cost/capacity inputs, and build a fresh one-L4 plan with verified expiry safeguards.

**Current deployment implementation:** `make gpu-ec2-configure` and `make gpu-ec2-deploy` invoke `scripts/gpu-ec2-host-action.sh`. That script requires explicit per-action confirmation, verifies the host identity and L4, runs the pinned Ansible playbook, validates deployment configuration, then builds and starts the checked-in Compose profile with bounded timeouts and readiness checks. This is repository code, not evidence that it has run on EC2 or an L4. See the [GPU batch runbook](GPU_BATCH_RUNBOOK.md), [Ansible host guide](../../infrastructure/ansible/README.md), and [single-GPU profile](../../deployments/single-gpu/README.md).

**Owner direction update (2026-11-29):** finish the project without DavDeploy. The earlier handoff instruction is superseded. `DAVDEPLOY_HANDOFF.md` is deprecated and points to the repository-owned deployment instructions. No AWS infrastructure or GPU phase is claimed complete by this change.

**Non-GPU validation on merged source `21c8b2a` (2026-11-29):** Ruff passed; pytest passed 285 tests with 2 skipped; `pip-audit` found no known vulnerabilities; local and single-GPU Compose configs passed; GPU observability validation passed; benchmark, gateway benchmark, evaluation, CUDA, and Triton dry-runs passed; docs links passed for 54 files; cloud-delivery contract validation passed; bootstrap, existing AWS, and GPU Terraform roots validated, including 12 GPU-root tests. The Ansible command was absent from the workstation environment; the `ansible` CI job in run `46268454308` passed. A first test attempt in the clean worktree failed because generated ONNX fixtures were absent; the fixtures were generated with the repository script and the full test suite then passed. See ticket #105 and the journal for details.

**Package-index refresh (2026-11-29):** exact NVIDIA CUDA, NVIDIA Container Toolkit, Docker, and PyTorch pins remain available in their official indexes, with matching recorded checksums. This is static metadata evidence only; signatures and installation remain unverified on Ubuntu. See ticket #107. PR #107 merge and current handoff gates are recorded in ticket #108.

**Fresh launch preflight (2026-11-29 15:01 UTC):** the configured identity matched the expected account; the pinned Canonical AMI, 4-vCPU quota, `g6.xlarge` offering in `us-east-1c`, and no-active-project-instance guards passed. Preflight stopped with `HeadBucket` 404 for the exact state bucket. Independent exact-name calls confirmed the project lock table and Budget are absent, with zero subscribers. No AWS mutation occurred. See ticket #109. PR #109's merge and non-GPU handoff status are in ticket #110.

**PR #110 merge (2026-11-29 15:39 UTC):** PR #110 merged as `fc0ec1f`; all six CI jobs passed in run `46278993003`, including local end-to-end, and the automated review completed with no findings. The source branch was deleted locally and remotely after GitHub confirmed the merge. A fresh invocation of `make gpu-ec2-preflight` stopped before AWS calls: first the approved expected-account value was unset; after setting it with the existing profile and region, the script required an exact AZ before continuing. No arbitrary expiry was supplied, no AWS request or mutation occurred, and no GPU instance or spend was created. This is a historical tool-discovery record, not a deployment requirement.

**Read-only AWS reconciliation (2026-11-29 15:58 UTC):** the authenticated account matched the configured project account without printing its identifier. The On-Demand G/VT quota remained 4.0 vCPUs, and AWS listed `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. Exact project-tag filters returned zero active GPU instances. Exact-name queries returned zero project state buckets, lock tables, and Budgets. This is scoped inventory and does not rule out untagged resources. The live budget-alert subscriber could not be checked because the Budget is absent. These were read-only calls; no plan, apply, AWS mutation, GPU use, or spend occurred. See ticket #112.

**PR #112 merge (2026-11-29 16:08 UTC):** PR #112 merged as `e4a9444`; all six CI jobs passed in run `46281712756`, including local end-to-end, and automated review found no issues. The source branch was removed locally and remotely after GitHub confirmed the merge. `make gpu-docs-validate` passed for 63 Markdown files and `git diff --check` passed before publication. No AWS action or GPU work occurred. See ticket #113.

**Artifact metadata refresh (2026-11-29):** the current vLLM latest-release API still returns `v0.34.0`; Docker Registry metadata returns the same multi-platform and AMD64 digests already pinned in the host manifest. Hugging Face metadata for the exact Qwen commit still reports Apache-2.0 and the recorded BF16 weight size and SHA-256. These are metadata checks only; no weights or image layers were downloaded and no L4 compatibility was demonstrated. Four observability images pulled for local validation were removed after use; no containers remained. The host filesystem still reports 2.3 GiB free.

**Current launch gates:** Phase 2 has created the backend/Budget resources but has not
created or run a GPU host. The approved 4.0 On-Demand G/VT quota is enough by quota for
one `g6.xlarge`; it does not reserve capacity. The bootstrap state is still local and
must be migrated to the encrypted S3 backend with locking. Refresh every Price List
input and AZ offering, calculate the exact GPU plan cost against the `$25` project
ceiling, and verify both independent expiry controls before launch. The `$18.60`
envelope is an estimate, not settled project billing. Account-wide Cost Explorer spend
is not an attribution source for this project. The current user authorization covers
the planned AWS resource creation; stop if a fresh exact plan exceeds the existing
ceiling or any scope guard fails.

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
| 2. Single-L4 EC2 Terraform | In progress — static only; live launch gates absent | Dedicated guarded Terraform root and static tests are merged. The latest read-only reconciliation confirmed identity, 4.0-vCPU quota, five AZ offerings, and zero exact-tag project instances; exact-name state bucket, lock table, and project Budget counts were zero. The budget recipient, remote backend, fresh exact preflight, exact saved plan, current capacity, independent expiry/cleanup verification, and separate apply authorization remain. |
| 3. Ubuntu/NVIDIA/CUDA/Ansible | Prepared — host execution pending | Pinned manual-install sequence, package locks, and Ansible roles are in the repository; all relevant CI/static checks pass. No EC2 host, NVIDIA driver, CUDA compute, Docker GPU access, PyTorch GPU run, or Ansible idempotency run has been executed. |
| 4. CUDA performance lab | Prepared — GPU execution pending | CUDA vector-add, synchronized PyTorch experiments, and bounded benchmark scripts are present and statically validated. The CUDA source has not been compiled; no L4 measurements or profiler evidence exists. |
| 5. vLLM and Qwen serving | Prepared — GPU execution pending | Pinned vLLM/model configuration, single-GPU Compose profile, and manual deployment guidance are present. No model weights were downloaded and no L4 load, inference, health, or streaming result exists. |
| 6. Multi-tenant GPU gateway | Code and local integration prepared — L4 validation pending | Gateway tenant identity, shared Redis admission, quotas, streaming and runtime adapters are implemented and covered by local/CI evidence. Real GPU-backed requests, vLLM token reconciliation, and L4 cancellation/overload have not been tested. |
| 7. GPU/AI observability | Prepared — live telemetry pending | Exporter, Prometheus, Grafana, Alertmanager, OpenTelemetry, Tempo, rules, and dashboards are configured and statically validated. No live device metrics, alert, dashboard, or GPU trace has been observed. |
| 8. Benchmarks and FinOps | Prepared — measured results pending | Direct and gateway benchmark tools and a corrected provisional cost report are present. No L4 benchmark, measured inference cost, or token-throughput measurement exists. |
| 9. Evaluation and releases | Code and synthetic evaluation prepared — model execution pending | Evaluation cases, MLflow reporting, immutable release plans, approval, and sequential rollout controls are implemented/static-tested. No real LLM evaluation, governed model release, candidate rejection, or model rollback has been executed. |
| 10. Incidents and recovery | Local incident evidence exists — GPU drills pending | A real local Redis-related CI failure and recovery investigation are documented. No GPU host, driver, vLLM, memory-pressure, GPU observability, or cloud recovery drill has run. |
| 11. Automation and CI | Static automation prepared — cloud and host execution pending | Terraform, Ansible, Docker, Make targets, safeguards, and CI checks are present. CI does not apply paid cloud resources. No live bootstrap, instance configuration, deployment, or cleanup has executed. |
| 12. Clean-room and teardown | GPU reproduction and provider-side teardown not started | One designated local clean-room run is sufficient and already recorded. No clean-room L4 deployment, evidence export from GPU, Terraform destroy, or independent AWS resource-absence verification exists. |

## Baseline verified directly

- FastAPI gateway with Ed25519 signed identities, tenant/model authorization, Redis-backed request/token/concurrency admission and metering, routing, streaming, telemetry, CPU ONNX and vLLM adapter modules.
- Local Compose and historical clean-room evidence use CPU ONNX. The current repository does not demonstrate GPU execution.
- Existing Terraform root is an EKS and managed-services contract; existing Kubernetes vLLM manifests are not the EC2 deployment.
- Gateway vLLM response accounting and token estimation need direct tests and design review before GPU integration.
- Baseline on `main` reported 84 advisory records across seven transitive packages and failed `make verify`. PR #31 added shared minimum-version constraints and is merged as `17879ae`; local verification, image build, clean-room evidence, and required GitHub checks passed. See ticket #31 and `docs/governance/VALIDATION.md`.
- Historical validation is documented in `docs/governance/VALIDATION.md`; this session's local results are not GPU evidence.
- The prior CPU baseline has two recorded clean-room cycles. This GPU goal requires one successful end-to-end clean-room reproduction; rerun only to recover from a failure or verify a material fix.

## Authorization and resource tracking

- Initial project ceiling: **USD $25 maximum**. No billable apply is authorized until the full bounded execution estimate and exact resource plan fit under that ceiling and the expiry/teardown controls are ready.
- GPU instance-hours used: **0 verified in this goal**.
- AWS resources created by this goal: **none**.
- Exact-name read-only checks on 2026-11-26 found the planned repository state bucket,
  DynamoDB lock table, and `$10` budget were all absent. They appear as creates in the
  7-resource bootstrap preview; no bootstrap apply has occurred.
- Read-only `us-east-1` resource-group tag and EC2 instance lookups for the exact project tag: **no matches**. Untagged or differently tagged leftovers are not excluded.
- EC2 instance type offerings list G6 in multiple `us-east-1` AZs; this is not a capacity reservation.
- On-Demand G and VT applied quota (`L-DB2E81BA`): **4.0 vCPUs** in `us-east-1`; read-only history reports `CASE_CLOSED`. No new request is needed. This quota does not reserve instance capacity or permit an apply.
- Price List API on 2026-11-26: Linux shared On-Demand `g6.xlarge` **$0.8048/hour**. An 8–12 hour instance window costs **$6.44–$9.66** before all other charges. A provisional 12-hour envelope including IPv4, gp3, repository S3/DynamoDB state requests, expiry, egress, tax contingency, and reserve is about **$18.35**; see `COST_REPORT.md` for assumptions and exclusions. This is not a final quote or authorization.
- Credentials are never recorded here.

**GPU preparation:** [GPU batch runbook](GPU_BATCH_RUNBOOK.md) groups preflight,
manual driver/CUDA/container/PyTorch setup, vLLM, tenant validation, telemetry,
benchmark/evaluation, evidence export, and teardown. It is a static procedure only;
all package candidates must be rechecked and no L4 command has run. A fresh
read-only AWS check on 2026-11-28 confirmed the applied G/VT quota is 4.0 vCPUs;
exact-name state bucket, lock table, and project Budget checks returned absent, and
project-tag EC2/resource-group queries returned no resources in `us-east-1`. A separate EC2
Compose profile now statically configures one vLLM GPU service, two loopback-only
gateway replicas, and shared Redis. Catalog routing and health checks are opt-in and
unit-tested; the profile has not run on an L4.

## Current Next Actions

1. Continue Phase 2 launch readiness using the repository-managed AWS path. The owner
   has configured the private Budget recipient locally; the exact seven-create
   bootstrap plan is saved privately and recorded in ticket #130. The owner must review
   its resource list and estimated ongoing cost, then explicitly authorize that exact
   apply. The project state bucket, lock table, and Budget have not been created.
2. After bootstrap is authorized and applied, verify the live Budget subscriber and
   migrate state. Refresh prices and capacity, prepare the exact remote-state GPU plan,
   verify expiry/teardown safeguards, then request separate authorization for that GPU
   apply. Select the per-instance stop deadline at that time; it is not a calendar
   appointment. The $25 ceiling and approved quota are not apply authorization.
3. Once those gates are satisfied, run one bounded GPU batch using the manual host
   steps first, then Ansible and the Compose profile. The actual L4, CUDA, vLLM, tenant,
   observability, benchmark, evaluation, incident, recovery, and teardown evidence
   remains unexecuted. Do not mark those phases complete based on source or CI alone.
4. Do not repeat the designated local CPU clean-room run unless a failed or materially
   changed implementation requires it.

Update this table and the detailed goal after each implementation package. A phase is complete only when its acceptance gate has actual evidence.
