# GPU Lab Implementation Status

**Updated:** 2026-11-29 12:59 UTC. PRs #30–#101 are merged. PR #101 merged as `00121bb` at 12:56:24 UTC; all six jobs passed, and its source branch was deleted. PR #100 merged as `b55afad` at 12:44:35 UTC; all six jobs passed in run `46263304085`, and its source branch was deleted. PRs #30–#99 are merged. PR #99 merged as
`5abaad1`; all six jobs passed in run `46261891889`. PR #98 merged as `9fb9f4f`;
all six jobs passed in run `46260773682`. PR #97 merged as `fbc0b34`; all six jobs
passed in run `46259586889`. PR #96 merged as `ab6e537`; all six jobs
passed in run `46258606831`. PR #95 merged as `e66a6cf`; its final head
`d9e7032` passed all six jobs in run `46257728942` and both review threads were resolved.
PR #94 merged
as `061ad28` at 10:57:11 UTC after all six
required checks passed in run `46254295684`. PR #93
merged as `575c1a6` at 10:44:04 UTC after all six required checks passed in run
`46253239603`. PR #92 merged as `95567bc` at 10:17:50 UTC after all six required checks passed in run
`46251075930`. PR #91's full backend-disabled Terraform validation passed all
three roots and 12 GPU-root mock tests. Phase 2 remains
static-only; the bootstrap teardown guard
has not been run against AWS. No AWS resource, GPU host, or project spend exists.

**Current launch gates:** Phase 2 remains static-only. The approved 4.0 On-Demand G/VT
quota is enough by quota for one `g6.xlarge`, and AWS lists the type in five us-east-1
zones, but this is not reserved capacity. Project state/locking and the project Budget
do not exist; a private Budget recipient is not verified. The current `$18.60` cost
envelope is still a provisional estimate, not an exact plan or apply approval. Exact
remote-state plan review, independent expiry/cleanup verification, and separate apply
authorization remain. The $25 ceiling remains.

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
| 1. Audit, research, architecture | Complete | Baseline, direct request/admission audit, proposed diagrams, official-source research notes, risk register, cost estimate, backlog, evidence manifest, and passing PR checks are recorded. PR human review/merge remains open; exact package versions and cost inputs are rechecked before implementation/apply. |
| 2. Single-L4 EC2 Terraform | In progress — static only; launch controls pending | Dedicated Terraform root, one-instance/account/region/AMI guards, encrypted gp3, IMDSv2, SSM, one-time expiry, plan digest checks, destroy safeguards, and read-only cleanup verification are prepared. The pinned-AMI local-state preview proposes 14 creates for one `g6.xlarge`; it is not a remote-state or apply-ready plan. Real state locking, SSM registration, expiry, provisioning, and teardown remain untested. On 2026-11-28, read-only AWS CLI checks confirmed `CASE_CLOSED` and 4.0 applied On-Demand G/VT vCPUs; this is enough by quota for one `g6.xlarge`, but does not reserve AZ capacity or authorize an apply. |
| 3. Ubuntu/NVIDIA/CUDA/Ansible | Prepared — static host automation | PR #50 provides an ordered host-install manifest and 29-package hashed PyTorch lock. PR #57 adds the hash-locked Ansible 2.21.6 controller and host role for pinned Ubuntu/NVIDIA/CUDA/Docker packages, signed repositories, runtime configuration, PyTorch, and post-reboot verification. All six refreshed CI jobs passed on head `fcc5651` in run `46161064613`; no package has been installed on an EC2 host. No package has been installed on an EC2 host. The manual learning pass and second-run idempotency check remain open. |
| 4. CUDA performance lab | Prepared — static PR #49 | Bounded CUDA vector-add, synchronized PyTorch experiments, and no-GPU planning are prepared. All five required jobs pass on the current restacked head. The `.cu` source is not compiled and there are no L4 measurements or profiler results. |
| 5. vLLM and Qwen serving | Prepared — static only | The isolated Compose profile and immutable image/model candidates are prepared. The profile is now stacked after the gateway stream, admission, tokenizer, and cleanup work in PRs #33–#36. No image layer or model weights were downloaded; no L4 load, inference, or streaming result exists. |
| 6. Multi-tenant GPU gateway | Local integration fix verified; fresh stacked CI pending; L4 unverified | PR #58's signed customer-support API denial test passed in run `46065078837`. Run `46066808334` proved ten cancellations release active gauges and shared Redis leases, then found rollout-state lookup returned HTTP 500 during Redis outage. The local fix maps Redis rollout read/write errors to 503 and avoids partial local writes; 10 focused tests pass. The corrected outage/recovery drill has passed on the prior PR #58 head; the current restacked head requires fresh CI. No real GPU request, token reconciliation against vLLM, or live GPU cancellation has been verified. |
| 7. GPU/AI observability | Prepared — static only | PR #46 configures pinned exporters, Prometheus, Grafana, Alertmanager, OpenTelemetry, Tempo, rules, and dashboards. All five required jobs pass on the current restacked head. No live device metrics, alert, dashboard, or trace has been observed. |
| 8. Benchmarks and FinOps | Prepared — static only | PR #47 includes a bounded direct vLLM serving matrix. PR #60 adds authenticated gateway benchmarking; follow-up fixes preserve samples after truncated reads and compare successful inference samples only. Its previous head has focused local validation; refreshed CI is pending after restacking. No L4 benchmark or measured inference cost exists. |
| 9. Evaluation and releases | In progress — static implementation | PR #48 has seven synthetic evaluation cases and a privacy-safe dry-run. PR #51 designs sequential LLM release. PR #52 adds private MLflow tracking and report publication. PR #54 adds local manifest/plan controls. PR #55 adds authenticated plan/read/approval routes, checks candidate metadata against a finished MLflow run and sanitized report, and stores manifests in shared single-host SQLite. Latest five-check run `46034523863` passed. PR #56 head `852c873` passed all five checks in `46040861818`, including the required clean-room cycle. Live host/inference/recovery checks remain open. No real LLM evaluation or release has occurred. |
| 10. Incidents and recovery | First local incident recorded; GPU drills pending | `INCIDENT-LOCAL-REDIS-001.md` records the real CI 500, root cause, and incomplete recovery verification. The cancellation drill passed; the outage drill fix awaits CI. No controlled L4 failure/recovery report exists yet. |
| 11. Automation and CI | In progress — local integration | PR #53 adds a hash-locked container build and lock coverage check; its Linux image build passed. PR #57's Ansible hash-lock and syntax job passed. The `6f73e42` workflow's five static jobs passed; local E2E exposed the rollout-store error, and the focused fix is waiting for the next PR run. Terraform apply, Ansible host execution, and cloud execution remain unrun. |
| 12. Clean-room and teardown | Not started | Independent recreation, export and provider-side absence checks. |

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

1. Continue non-billable Phase 2 work while awaiting the private Budget-recipient
   handoff. Do not record the address in Git.
2. Finish local/static checks of the bootstrap and GPU roots, including the exact
   saved-plan validator and independently scoped expiry/cleanup paths.
3. When the recipient and remote state are available, recheck identity, permissions,
   quota, live AZ capacity, full prices, the exact saved plan, expiry behavior, and
   teardown. A separate apply authorization is still required.
4. Keep GPU work unstarted until all launch gates pass. The 4-vCPU quota does not
   reserve capacity or authorize spend; no project AWS resource, GPU hour, or spend
   has been recorded.

Update this table and the detailed goal after each implementation package. A phase is complete only when its acceptance gate has actual evidence.
