# GPU Lab Implementation Status

**Updated:** 2026-11-30 06:57 UTC. PR #135 merged as `dea3ee3` after all six checks and review passed. The first live GPU preflight exposed an AWS Budgets API response compatibility issue: `DescribeNotificationsForBudget` omits `ThresholdType`, although the private Terraform state for this exact alert Budget stores `PERCENTAGE`. AWS's public API model marks that field optional and describes notification thresholds as percentages. The focused guard change in PR #136 accepts an omitted field only with exact actual-cost alert types and the exact 50/80/100 thresholds; it still rejects explicit `ABSOLUTE_VALUE`. The existing $10/month account-wide Budget is alert-only, and Cost Explorer has no tagged rows; neither is proof of zero project spend. Current price, package-index, vLLM image, CUDA driver compatibility, and Qwen metadata checks match the documented candidate matrix; installation and L4 compatibility remain unverified. The 4-vCPU quota and five G6 zone listings do not guarantee capacity. No active project GPU instance exists. After PR #136 passes, rerun the read-only preflight, create and inspect the exact GPU plan and cost, and proceed within the existing $25 ceiling and safeguards. See tickets #135–#136.

**Current deployment implementation:** `make gpu-ec2-configure` and `make gpu-ec2-deploy` invoke `scripts/gpu-ec2-host-action.sh`. That script requires explicit per-action confirmation, verifies the host identity and L4, runs the pinned Ansible playbook, validates deployment configuration, then builds and starts the checked-in Compose profile with bounded timeouts and readiness checks. This is repository code, not evidence that it has run on EC2 or an L4. See the [GPU batch runbook](GPU_BATCH_RUNBOOK.md), [Ansible host guide](../../infrastructure/ansible/README.md), and [single-GPU profile](../../deployments/single-gpu/README.md).

**Owner direction update (2026-11-29):** finish the project without DavDeploy. The earlier handoff instruction is superseded. `DAVDEPLOY_HANDOFF.md` is deprecated and points to the repository-owned deployment instructions. No AWS infrastructure or GPU phase is claimed complete by this change.

**Non-GPU validation on merged source `21c8b2a` (2026-11-29):** Ruff passed; pytest passed 285 tests with 2 skipped; `pip-audit` found no known vulnerabilities; local and single-GPU Compose configs passed; GPU observability validation passed; benchmark, gateway benchmark, evaluation, CUDA, and Triton dry-runs passed; docs links passed for 54 files; cloud-delivery contract validation passed; bootstrap, existing AWS, and GPU Terraform roots validated, including 12 GPU-root tests. The Ansible command was absent from the workstation environment; the `ansible` CI job in run `46268454308` passed. A first test attempt in the clean worktree failed because generated ONNX fixtures were absent; the fixtures were generated with the repository script and the full test suite then passed. See ticket #105 and the journal for details.

**Package-index refresh (2026-11-29):** exact NVIDIA CUDA, NVIDIA Container Toolkit, Docker, and PyTorch pins remain available in their official indexes, with matching recorded checksums. This is static metadata evidence only; signatures and installation remain unverified on Ubuntu. See ticket #107. PR #107 merge and current handoff gates are recorded in ticket #108.

**Fresh launch preflight (2026-11-29 15:01 UTC):** the configured identity matched the expected account; the pinned Canonical AMI, 4-vCPU quota, `g6.xlarge` offering in `us-east-1c`, and no-active-project-instance guards passed. Preflight stopped with `HeadBucket` 404 for the exact state bucket. Independent exact-name calls confirmed the project lock table and Budget are absent, with zero subscribers. No AWS mutation occurred. See ticket #109. PR #109's merge and non-GPU handoff status are in ticket #110.

**PR #110 merge (2026-11-29 15:39 UTC):** PR #110 merged as `fc0ec1f`; all six CI jobs passed in run `46278993003`, including local end-to-end, and the automated review completed with no findings. The source branch was deleted locally and remotely after GitHub confirmed the merge. A fresh invocation of `make gpu-ec2-preflight` stopped before AWS calls: first the approved expected-account value was unset; after setting it with the existing profile and region, the script required an exact AZ before continuing. No arbitrary expiry was supplied, no AWS request or mutation occurred, and no GPU instance or spend was created. This is a historical tool-discovery record, not a deployment requirement.

**Read-only AWS reconciliation (2026-11-29 15:58 UTC):** the authenticated account matched the configured project account without printing its identifier. The On-Demand G/VT quota remained 4.0 vCPUs, and AWS listed `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. Exact project-tag filters returned zero active GPU instances. Exact-name queries returned zero project state buckets, lock tables, and Budgets. This is scoped inventory and does not rule out untagged resources. The live budget-alert subscriber could not be checked because the Budget is absent. These were read-only calls; no plan, apply, AWS mutation, GPU use, or spend occurred. See ticket #112.

**PR #112 merge (2026-11-29 16:08 UTC):** PR #112 merged as `e4a9444`; all six CI jobs passed in run `46281712756`, including local end-to-end, and automated review found no issues. The source branch was removed locally and remotely after GitHub confirmed the merge. `make gpu-docs-validate` passed for 63 Markdown files and `git diff --check` passed before publication. No AWS action or GPU work occurred. See ticket #113.

**Artifact metadata refresh (2026-11-29):** the current vLLM latest-release API still returns `v0.34.0`; Docker Registry metadata returns the same multi-platform and AMD64 digests already pinned in the host manifest. Hugging Face metadata for the exact Qwen commit still reports Apache-2.0 and the recorded BF16 weight size and SHA-256. These are metadata checks only; no weights or image layers were downloaded and no L4 compatibility was demonstrated. Four observability images pulled for local validation were removed after use; no containers remained. The host filesystem still reports 2.3 GiB free.

**Current launch gates:** Phase 2 bootstrap resources exist, and their state is
migrated to encrypted S3 with locking. No GPU host has been created. The applied
4.0-vCPU quota is enough on paper for one `g6.xlarge`, and the type is listed in five
zones; neither guarantees capacity. The refreshed AWS price inputs match the existing
`$18.60` 12-hour planning envelope, but the exact GPU plan and cost are not yet reviewed.
Project-tag Cost Explorer results are still empty, so project-attributed settled spend
is unknown. Finish the compatibility review, create and inspect the exact plan, confirm
both expiry controls and scoped teardown, and proceed only if the total estimate stays
below `$25`.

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
| 2. Single-L4 EC2 Terraform | In progress — bootstrap is live, GPU root not yet planned/applied | Seven bootstrap resources are verified in the encrypted S3 backend with dual locking; the alert Budget and its subscriber exist. Current quota and AZ offerings support one `g6.xlarge` on paper, but live capacity is not reserved. Official package, image, and model metadata is refreshed; installation and L4 compatibility remain unverified. Next: run the fresh exact preflight/plan, review cost, verify guest and Scheduler expiry plus scoped teardown, then apply within the owner's existing authorization if below $25. |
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

- Initial project ceiling: **USD $25 maximum**. The owner authorized AWS resource
  creation, including the GPU deployment, within this ceiling and the documented
  single-L4, exact-plan, expiry, and teardown controls.
- GPU instance-hours used: **0 verified in this goal**.
- AWS resources created by this goal: seven bootstrap resources (state bucket and
  controls, lock table, and notification Budget). Their state is in encrypted S3 at
  `bootstrap/us-east-1/terraform.tfstate`; see ticket #134 for verification evidence.
- Independent GPU inventory on 2026-11-30 found no GPU state or GPU resources. This
  does not rule out unrelated or untagged account resources.
- On-Demand G/VT applied quota: **4.0 vCPUs**. `g6.xlarge` is listed in five
  `us-east-1` zones. Neither quota nor offering guarantees available host capacity.
- The `$10` notification Budget is account-wide and alert-only. Its notices fired
  because the account's estimated total had already crossed the thresholds. The
  project `$25` ceiling is controlled by scope review, runtime limits, and teardown;
  AWS Budget alerts do not stop spend.
- Cost Explorer is marked estimated and the project-tag query has no rows. Do not treat
  this as zero project spend or as settled billing. Exact account totals remain private.
- 2026-11-30 Price List refresh: shared Linux `g6.xlarge` **$0.8048/hour**, in-use
  public IPv4 **$0.005/hour**, gp3 **$0.08/GB-month**. S3, DynamoDB, Scheduler and
  egress terms match the existing estimate; the exact plan and account-level tax remain
  to be checked. See `COST_REPORT.md`.
- Credentials, account identifiers, private contact details, raw state and saved plans
  are not recorded in public documentation.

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

1. Finish official compatibility checks for the Ubuntu image/kernel, NVIDIA driver,
   CUDA toolkit, NVIDIA Container Toolkit, Docker, PyTorch, vLLM image and Qwen model.
   Refresh package signatures, artifact digests and model revision; update the runbook.
2. Generate a saved plan against the migrated S3 backend. Review its digest, exact
   resource count and scope, live zone offering, budget configuration, expiry schedule,
   host shutdown timer, complete cost estimate and remaining room under `$25`.
3. If every existing authorization and safety condition passes, apply the plan. Start
   the consolidated bounded GPU batch promptly, using the manual host
   steps first, then Ansible and the Compose profile. The actual L4, CUDA, vLLM, tenant,
   observability, benchmark, evaluation, incident, recovery, and teardown evidence
   remains unexecuted. Do not mark those phases complete based on source or CI alone.
4. Export sanitized evidence, stop the paid work, destroy only the GPU root resources,
   and independently verify absence. Continue all later report writing without GPU
   infrastructure. Do not repeat the designated local CPU clean-room run unless a
   failed or materially changed implementation requires it.

Update this table and the detailed goal after each implementation package. A phase is complete only when its acceptance gate has actual evidence.
