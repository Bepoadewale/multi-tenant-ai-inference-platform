# Single-L4 GPU Infrastructure Goal

**Latest execution update (2026-12-01 21:37 UTC):** PR #184 merged as `acd10f24` and PR #185 merged as `f40bbb9`; each passed all six required CI checks. The first live retry drill (`caac7f6e-3ca8-4c9b-bfa7-666c37f8f113`, 21:32:33–21:33:12 UTC) exited with a generic `RuntimeError`; its `finally` recovery ran. Independent read-only check `ac9db870-2c84-470c-9d38-5d3d799d0738` confirmed the L4, all 13 services, all three readiness endpoints, 18,471 MiB used / 4,094 MiB free at 0% GPU utilization, and zero Redis/gateway admission state. Gateway research `backend_error` metric remained at zero, so the failure point is not yet known and retry amplification is not accepted as complete. A follow-up change adds safe stage diagnostics and confirms the Compose service state before requests; do not rerun until that change passes CI. Current runtime extrapolates to about 25.65/30 hours, with 4.35 hours remaining; compute-only arithmetic is about `$20.65`, not settled billing. The $40 cap, 30-hour ceiling, and 2026-12-02 01:58 UTC expiry remain binding. The objective remains active and incomplete.

**Historical execution update (2026-12-01 20:50 UTC):** PR #183 merged as `fe953f01fd223c564d3e07dc1297829186e3686e`; all six required checks passed. Two more bounded failures were observed on the same L4. A disposable PyTorch process requested 4,157 MiB with 3,901 MiB available and raised `CUDAOutOfMemoryError`; a disposable container filled a 16 MiB `tmpfs` while copying from a read-only 3,811 MiB cached model artifact and raised `ENOSPC`. Both containers were removed. The champion, persistent cache volume, all 13 services, tenant smoke, and independent Redis/gateway cleanup checks passed. Sanitized private host snapshots use directory mode 0700 and file mode 0600. PR #184 is being prepared to record both incidents. At 20:50 UTC, cumulative GPU runtime extrapolates to about 24.87/30 hours, leaving about 5.13 hours; compute-only arithmetic is approximately `$20.02`, not settled billing. The `$40` cap, 30-hour runtime ceiling, and 2026-12-02 01:58 UTC expiry remain binding. Retry amplification is the only remaining prioritized incident category. The goal remains active and incomplete.

**Latest execution update (2026-12-01 20:27 UTC):** PR #182 merged as `81ee8895e9db9890974a6d2f4fdbbd894dbaf0e9` after all six required checks passed. A separate live L4 drill started a disposable, network-disabled vLLM candidate for a deliberately missing model. It exited in 12 seconds with `LocalEntryNotFoundError`; the temporary container was removed. The active Qwen 1.5B champion and all 13 Compose services stayed healthy. Three signed tenant inferences and a stream succeeded; invalid identity was denied with 401, unauthorized model access with 403, and tenant-header spoofing remained scoped. An independent check confirmed zero Redis leases, reservations, and queued requests for all three tenants, zero active/queue gauges on both gateways, and a private sanitized host snapshot with restrictive permissions. The same `g6.xlarge` remains in `us-east-1b` under the guest timer, EC2 tag, and enabled Scheduler deadline `2026-12-02T01:58:00Z`. The latest runtime arithmetic extrapolates the 20:04 checkpoint to about 24.48/30 cumulative hours (roughly 5.52 hours left); compute-only arithmetic is about `$19.71`, not settled billing. The `$40` cap and 30-hour ceiling remain binding. PR #183 is being prepared to record the incident. The goal remains active and incomplete.

**Latest execution update (2026-12-01 20:04 UTC):** PR #181 merged as `4e79cfb` after all six required checks passed. A planned reboot of the same EC2 L4 host completed; the kernel boot time advanced to 19:55:13 UTC. After reboot, NVIDIA L4 discovery, Docker, vLLM, both gateways, all 13 Compose services, all six Prometheus targets, and Grafana health were verified. Authenticated checks passed for four tenant inferences, one stream, identity rejection, model authorization, and tenant-header protection; all Redis counters and gateway active gauges returned to zero. The active 1.5B champion and mode-0600 private configuration still match. The guest expiry timer, EC2 expiry tag, and enabled EventBridge Scheduler remain aligned at `2026-12-02T01:58:00Z`. At 20:04 UTC, cumulative tracked GPU runtime is approximately 24.10/30 hours, leaving about 5.90 hours; compute-only arithmetic is about `$19.40`, not settled billing. The `$40` cap remains binding. The reboot watcher missed the short offline interval, so actual inference downtime is unmeasured. The goal remains active and incomplete.

**Latest execution update (2026-12-01 19:43 UTC):** the live failed-candidate release gate is complete. On the real L4, the pinned Qwen 7B AWQ v1 suite (SHA-256 `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`) produced five passes and one deterministic failure on MLflow run `b51819ee46d24fc1b72160341bac0799`. The separate guarded API helper returned HTTP 422, `candidate did not pass deterministic evaluation`, with result `rejected_before_plan_creation`. A read-only SQLite check found zero release plans. The active 1.5B champion was restored; an independent check verified the private environment and active manifest match, both gateways and vLLM returned HTTP 200, and all 13 Compose services were running. The same `g6.xlarge` remains in `us-east-1b`, IMDSv2 is required, and its EC2 expiry tag and enabled Scheduler target still agree at `2026-12-02T01:58:00Z`. At 19:43 UTC, cumulative tracked runtime is approximately 23h45m of the 30-hour ceiling, with about 6h15m remaining; compute-only arithmetic is about `$19.12`, not settled billing. The `$40` cap and automatic expiry remain in force. PR #180 is merged; a focused evidence/status PR is being prepared. The goal remains active and incomplete.

**Latest execution update (2026-12-01 18:37 UTC):** repeated the pinned 7B AWQ evaluation on the L4 to obtain the short-summary output for human review. All six deterministic checks passed and the MLflow replay is `4cb70e7caf4b4648b4a3657d805c552a`. The model response was shown directly and not retained in the repository; human assessment is pending. The release controller restored the recorded 1.5B champion. Authenticated checks passed for both gateways, tenant inference, policy rejection, and streaming; a separate SSM check confirmed champion readiness and all 13 services healthy. No release or promotion was executed. The cumulative runtime estimate is about 22.7 hours of the current 30-hour ceiling; approximately 7.3 hours remain, and the `$40` cap remains binding. See the evidence manifest and current implementation status/backlog for all remaining gates.

**Latest execution update (2026-12-01 18:10 UTC):** PR #177 merged as `4287e1f` after all six required checks passed. The tracked gateway replica recovery helper passed on the single L4, with a second independent health/inference/admission-state check. Read-only AWS checks verified the one `g6.xlarge` is running, SSM is Online, IMDSv2 is required, and EC2 plus the enabled EventBridge Scheduler agree on expiry at 2026-12-02 01:58 UTC. Approximate tracked GPU runtime is 22.2 hours; the compute-only estimate is about `$17.9`, not settled billing. The `$40` cap and 30-hour cumulative runtime ceiling remain binding; approximately 7.8 GPU hours remain. The goal is active and incomplete. No open PRs remain. Outstanding work is listed in the current implementation status/backlog, including subjective model review, governed release rejection/approval/rollback, five failure categories, observability evidence, GPU clean-room, evidence export, scoped teardown, final cost, and educational deliverables.

**Earlier update (2026-12-01 17:56 UTC; superseded by the 18:10 update above):** the single-host gateway replica drill and the committed failover helper both completed real L4 inference through gateway 1 while gateway 2 was unavailable, then recovered gateway 2 and served another L4 request. The helper passed in 4.656 seconds; an independent post-check confirmed gateway 2 healthy, both gateways/vLLM ready, and all Redis/gateway admission state zero. At that time PR #177 was awaiting CI and final merge. The scheduled L4 expiry remains 2026-12-02 01:58 UTC; the $40 cap and 30 cumulative GPU-hour ceiling remain binding. Five other controlled incident categories, release/rollback gates, dashboards/traces, GPU clean-room, teardown, final billing, and educational deliverables remain.

**Latest repository and AWS update (2026-12-01 17:08 UTC):** PR #175 merged as `7d856fa`. The existing L4 expiry was renewed in place to 2026-12-02 01:58 UTC; Terraform changed 11 expiry fields, with zero creates or destroys and no instance replacement. EC2 tag, Scheduler target, and guest timer independently agree. At 17:08:48, tracked runtime was 21.1775 cumulative hours and compute-only arithmetic was $17.04. The 30-hour total estimate is $37.09 under the $40 ceiling; 40 hours is $47.36 and exceeds it. Cost Explorer has not provided settled December billing. This does not authorize runtime beyond 30 hours; scheduled termination remains enabled. See ticket #176 and its sanitized evidence.

**Latest repository and AWS update (2026-12-01 16:40 UTC):** PR #174 merged as `da29a2d` after six required checks passed in run [46691779368](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46691779368). No PRs are open. Read-only AWS inventory at 16:39 UTC verified the expected account and found one project-tagged `g6.xlarge` running in `us-east-1b`, with the existing `19:40 UTC` expiry; the applied G/VT quota is 4.0 vCPUs. No AWS mutation occurred. The latest cost arithmetic remains the 16:09 estimate of approximately 20.18 cumulative L4 hours and `$16.24` compute-only; it is not settled billing. The `$40` ceiling and 30-hour planning limit remain binding. The active host must be reconciled before any further cloud action.

**Latest repository update (2026-12-01 16:27 UTC):** documentation PR #173 merged as `0fb30b2` after all six required CI jobs passed in run [46689968676](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46689968676). It records the live noisy-tenant test, independent cleanup verification, and refreshed cost estimate. No pull requests are currently open. The active goal remains incomplete; the remaining release, observability, incident, GPU clean-room, teardown, final-cost, and educational deliverable gates are listed below.

**Live execution (2026-12-01 16:04–16:09 UTC):** PR #172 merged as `71964c4`. Its bounded L4 noisy-tenant test passed: one research request returned HTTP 200 with 655 tokens; a competing research request was rejected by tenant admission with HTTP 429; customer-support returned HTTP 200 with 77 tokens while the research request remained active. An independent SSM check found all 10 Redis counters and all four gateway gauges at zero, 13 Compose services healthy, and the host source pin at the merged commit. The failure and recovery evidence is in ticket #172 and the linked report/JSON.

**Historical PR #172 CI result (2026-12-01 15:40 UTC):** head `74822f43d00791f234fb8d927d3eb59a986477fa` passed all six checks, including local-e2e, in run [46680518866](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46680518866). The latest review correction seeds configured tenant active/queue gauges to zero at gateway startup; 22 focused tests pass. The live noisy-tenant run remains pending, and a fresh review on the current head is required before live validation. No AWS action was taken for this code change.

**Status: ACTIVE — PR #184 merged as `acd10f2` and PR #185 merged as `f40bbb9`; all six required checks passed for each. PR #183 is also merged as `fe953f0`. Live L4 evidence includes the missing-model startup, bounded CUDA memory, and bounded model-cache failures with recovery, as well as the failed release candidate and host reboot. The 1.5B champion is active and independently healthy. The `$40` spending cap, 30-hour runtime ceiling, and 2026-12-02 01:58 UTC expiry remain in force. Human review, independent approval/promotion/rollback, retry-amplification drill, observability exports, GPU clean-room, teardown, final costs, and educational deliverables remain.**
**Source of truth:** this document, the linked execution journal, pull requests, and evidence records.  
**Last updated:** 2026-12-01, 21:37 UTC
**Current phase / next action:** Phase 10 retry-amplification troubleshooting, ticket #186. PR #184 recorded bounded CUDA OOM and model-cache `ENOSPC` drills; PR #185 added the guarded retry helper. Its first L4 attempt failed with an undiagnosed `RuntimeError`, but independent checks verified service recovery and zero admission state. Review the new diagnostics and exact Compose-state check, pass CI, then retry within the remaining 30-hour/$40 window. Continue with release, observability, clean-room, teardown, cost, and learning gates.
**Prior PR and cost snapshot (2026-11-30 23:05 UTC; PR #154 later merged; superseded by the launch reconciliation below):** PR #152 merged as `f55a4fd`; PR #153 merged as `d362602` after all six required CI jobs passed in run `46529632371`; both source branches were removed after merge verification. PR #154 is open with a revised cost scenario and GPU batch allowance; local validation passed and PR checks are pending. PR #150 added three planned drills: container-only GPU visibility failure, bounded model-cache storage pressure, and retry amplification; none has been executed. The 20-hour cumulative runtime target is documented, but the `$26.82` conservative full-duration estimate exceeds the unchanged `$25` project ceiling. The proposed 11-hour remaining batch models `$23.7489` total with `$1.2511` headroom at 17h 00m 38s cumulative; task duration, especially the extra incident allowance, is unvalidated. Tracked L4 runtime remains 6h 00m 38s across four lifecycles; compute-only estimate `$4.84`; settled project billing is unavailable. The remote GPU state has zero managed resources and no active tagged EC2 instance was returned in `us-east-1`. A Resource Groups Tagging API result still contains two EC2 instance ARNs that direct EC2 lookups do not return; a 22:26 UTC follow-up got empty instance lists for both; the tag-index root cause remains unknown. The November Cost Explorer project-tag estimate is `$0.94` and marked estimated, far below the `$4.84` compute-only estimate. The account-wide estimate is about `$25.02` and includes unrelated services. Neither amount proves settled project spend. The fresh host verified NVIDIA driver `580.196.11`, CUDA Toolkit `13.0.3`/`nvcc 13.0.88`, CUDA container access, CUDA vector addition, PyTorch matrix multiplication, and Ansible idempotency. Earlier L4 work verified vLLM, tenant inference, metrics, benchmarks, deterministic evaluation, and Redis outage recovery. Owner review, governed releases, remaining platform evidence, eleven GPU incident drills, clean-room run, and final learning deliverables remain. DavDeploy is not used.
**Registration PR:** [#30 — docs: register single-L4 GPU infrastructure goal](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/30) merged as `2800181`. **Phase 2 PR:** [#32 — guarded single-L4 EC2 foundation](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/32) merged as `e59d198`.
**Baseline repair PR:** [#31 — fix: apply audited dependency constraints](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/31) merged as `17879ae`.
**GPU quota:** the latest read-only CLI check confirms the existing request is `CASE_CLOSED` with desired value 4.0 and applied On-Demand G/VT quota is 4.0 vCPUs in `us-east-1`, sufficient numerically for one `g6.xlarge`. This does not reserve AZ capacity or authorize provisioning. Do not submit another quota request.
**Pre-apply infrastructure snapshot (2026-11-30 19:27 UTC; superseded by the launch reconciliation below):** the 14-resource GPU root's last destroy plan had exactly 14 deletes and zero creates or updates. Terraform run `20261130T192711Z-gpu-destroy-phase3` completed with 14 destroyed. The remote GPU state object currently contains zero managed resources; no active project-tagged EC2 instance was returned in `us-east-1`, and no GPU expiry schedule group was returned. The state bucket, active DynamoDB lock table, and `$10` monthly account notification Budget remain. Resource Groups Tagging API still returns two EC2 instance ARNs that EC2 `DescribeInstances` and `DescribeTags` do not return; record this mismatch rather than claiming every inventory source agrees.
**Current next gates (2026-12-01 16:09 UTC):** the PR #172 live noisy-tenant acceptance gate is now complete and its evidence PR is in progress. Obtain human review of the 7B v3 subjective case and independent release approval; reject a distinct failing candidate through the live release API; then perform sequential promotion and verified rollback. Finish dashboard/trace evidence, remaining failure drills, and the cost/telemetry join. Then complete the GPU clean-room reproduction, export evidence, destroy only the exact GPU Terraform root, and independently verify absence and final costs. At 16:09 UTC the AWS identity matched the session-prompt account, one L4 ran in `us-east-1b`, SSM was Online, and the enabled expiry remained 19:40 UTC. Tracked runtime was approximately 20.18 hours and compute-only arithmetic about `$16.24`; billing is unsettled. Keep the $40 cap and 30-hour/$37.09 plan. The 40-hour estimate ($49.45) exceeds the cap. The original goal lists 29 possible failure scenarios; six other controlled drill categories remain.

**Latest launch reconciliation (2026-12-01 02:06 UTC):** Terraform run
`20261130T233040Z-gpu-apply-batch1` failed after 49m31s and 25 EC2 launch attempts
with `InsufficientInstanceCapacity` for `g6.xlarge` in `us-east-1a`. AWS listed
`us-east-1b`, `1c`, `1d`, and `1f` as current alternatives. The account and region were
verified; the four alternatives still listed the instance type when queried, and an
exact tag query returned no active project instance. Terraform remote state contains
11 created project resources (VPC, subnet, routing, security group, scoped IAM, and
Scheduler group); no EC2 instance, EBS volume, expiry policy, or expiry schedule was
created. Tracked successful GPU runtime remains 6h 00m 38s. This capacity error is not
a quota denial and an AZ offering does not reserve host capacity. Do not retry in
`1a`. PR #155 adds a strict retry mode that permits five creates, up to eight in-place
expiry-tag-only updates on retained resources, and replacement of the project subnet
and route association. The next step is to validate,
review, and merge that PR, then refresh the plan and select a currently viable AZ under
the same `$25` cost cap and 20-hour cumulative runtime target.

**Capacity-retry apply started (2026-12-01 01:58 UTC):** PR #155 merged as `c32b446`
after all six checks passed and both review threads were resolved. A fresh, reviewed
plan for `us-east-1b` passed identity, quota, AMI, availability, Budget, and partial
remote-state checks. It contains 5 creates, 8 in-place updates that change only the
reviewed `expires_at` tags, and 2 replacements limited to the prior subnet and its
route association. The private run record stores the plan digest. Terraform apply
`20261201T0155Z-gpu-capacity-retry` is running under the PID monitor; no outcome is
claimed until the monitor reaches a terminal state. The deadline is
`2026-12-01T12:50:00Z`, within the single-instance 12-hour guard and the 11-hour
additional runtime allowance. The conservative estimate remains `$23.7489` at 17h
cumulative, with `$1.2511` modeled headroom; this is not settled billing or a hard AWS
stop. December Cost Explorer has no project-tag rows yet, so actual project billing
remains unverified.

**Latest progress (2026-11-29 11:03 UTC):** PR #94 merged as `061ad28` at 10:57:11 UTC; all six required checks passed in run `46254295684`. It closes a saved-plan validator bug where `int(50.5)` could pass as an approved Budget threshold and adds tests for alert, storage, lock-table, and teardown boundaries. The focused bootstrap test file passed 29 tests; Ruff passed. Read-only AWS CLI reconciliation verified the configured identity without printing it, 4.0 On-Demand G/VT vCPUs, no project-tagged EC2 instances/resources, no named state bucket, no lock table, and no project Budget. No local Terraform state files were found in either the primary checkout or this worktree. Phase 2 remains static-only, with no project AWS resources, GPU hours, or spend. A further Phase 2 package now makes the EC2 preflight verify the live monthly cost Budget, 50/80/100 actual-cost alerts, and one valid email subscriber per alert without printing the address. No AWS plan or mutation was run. The $25 ceiling and apply-authorization gate remain.

**PR #95 completion (2026-11-29 11:40 UTC):** review found that a named Budget could be filtered to exclude GPU charges and requested project-scoped clean-room evidence. The guard rejects cost filters, filter expressions/parameters, and custom billing views; three negative fixtures cover those cases. The successful local clean bootstrap, smoke, flagship demo, verification, and scoped cleanup commands are recorded in `docs/governance/VALIDATION.md`. The final PR head passed all six jobs in run `46257728942`, the focused suite passed 27 tests, and both review threads were resolved before squash merge `e66a6cf`. No AWS mutation or GPU execution occurred.

**Readiness reconciliation (2026-11-29 11:53 UTC):** a fresh read-only AWS CLI check matched the configured identity to the expected account without printing its identifier and confirmed the 4.0 On-Demand G/VT vCPU quota in `us-east-1`. Exact project-tag EC2 inventory found zero active instances; the project state-bucket prefix, named GPU lock table, and named project Budget were absent. These scoped checks do not prove absence of untagged resources. No AWS mutation, GPU execution, or project spend occurred. PRs #95 and #96 are merged; the source branches were removed and the worktrees retained detached at their merge commits.

## Project objective

Extend `Bepoadewale/multi-tenant-ai-inference-platform` into a reproducible, production-oriented learning lab for a logically multi-tenant language-model service backed by exactly one NVIDIA L4 GPU on AWS EC2. Carry the work from source audit and official research through isolated Terraform infrastructure, manual then automated Ubuntu/NVIDIA/CUDA setup, GPU experiments, vLLM model serving, gateway integration, observability, benchmarks, evaluation and governed releases, incident response, CI, clean-room reproduction, evidence export, and verified teardown.

The project is also a hands-on learning resource. Its documentation must explain the concepts, decisions, commands, expected results, failure modes, diagnosis, recovery, and larger-production implications in plain English so an engineer can reproduce the system without an AI coding agent. Do not create another repository. **Owner direction changed on 2026-11-29:** continue and complete the project using the repository-managed Terraform, Ansible, AWS Systems Manager Session Manager, and Docker Compose workflow. Do not use DavDeploy or make it a prerequisite. The prior DavDeploy handoff direction is superseded; its checklist is deprecated and retained only as historical context. On 2026-12-01 the owner raised the total AWS ceiling to $40; exact-plan, expiry, cleanup, and bounded-runtime safeguards remain in force.

## Current repository baseline

The audited starting revision is `c8f02ed` (`docs: explain the flagship in plain English (#29)`) on a clean `main` tracking `origin/main`. The repository guide requires small PRs, no direct pushes to `main`, honest hardware claims, and executed clean-room evidence before an implementation PR is called ready for human review.

Direct source inspection confirms; see the [repository audit](../gpu-lab/REPOSITORY_AUDIT.md) for the file-by-file evidence and gaps:

- `gateway/` contains FastAPI APIs, Ed25519 identity verification, server-derived tenant and role, model authorization, Redis Lua-backed shared admission/metering, routing, streaming, OpenTelemetry, and ONNX and vLLM backend adapters.
- `GatewayService` selects vLLM when a routed target has a `backend_url`; the existing catalog and executed local service use CPU ONNX fixtures. The existing vLLM adapter is a boundary, not evidence that vLLM has run.
- The current gateway uses vLLM's chat `/tokenize` route for bounded prompt/context checks and reserves prompt tokens plus the requested output cap before vLLM generation. It uses backend-reported usage when available, measures streaming time to first content, and records cancellation/error outcomes. Non-vLLM CPU/mock paths still use a whitespace-word estimate, which is not model-token-accurate. PR #114 preserves backend finish reasons and final stream ordering. These local/CI-tested paths still require verification against the pinned live vLLM server and L4; see tickets #33, #35, and #114.
- Tests cover authentication, tenant isolation, quotas, ONNX, API streaming, and other local controls. Existing validation records two clean-room local CPU cycles and static/authenticated read-only AWS plan evidence, not GPU execution.
- **Clean-room run count:** the two CPU cycles above are historical evidence, not a requirement to repeat them. For this GPU goal, one successful end-to-end clean-room reproduction is sufficient; repeat only after a failed run or a material fix that needs revalidation.
- `infrastructure/terraform/environments/aws/` is the separate planned EKS/managed-services contract. Its optional GPU node module is not the requested EC2 environment. `platform/kubernetes/vllm-gpu-deployment.yaml` uses a mutable `latest` image and a different model. Preserve this future EKS contract; do not deploy it or reuse it as the EC2 implementation.
- Docker Compose, Prometheus, Grafana, Tempo, and local gateway dashboards exist. A GPU dashboard file and Kubernetes GPU manifests are contracts, not live GPU telemetry.
- Existing local scope is reported complete; GPU/vLLM, DCGM, cloud model hosting, and EKS execution remain unexecuted.

**Initial AWS resource inventory (2026-11-26):** read-only calls using the designated key profile confirmed the configured account and returned no exact-project-tag matches in Resource Groups Tagging API or EC2 in `us-east-1`. This did not rule out untagged or differently tagged resources. A later read-only check on 2026-11-28 also found the named project backend, lock table, Budget, and tagged EC2 resources absent; see the cost report and journal. No AWS mutation occurred.

**Quota request history:** AWS initially denied the user's 4-vCPU On-Demand G/VT quota
request, and the user manually appealed through the existing case. The user later
reported quota approval. A subsequent read-only CLI result, recorded in the
2026-11-28 journal and refreshed in ticket88, showed 4.0 applied vCPUs and
`CASE_CLOSED`. The earlier denial, zero-quota reads, and failed Support API attempt
are historical events, not current quota status. The approved quota is not a capacity
reservation and does not authorize provisioning. No duplicate request or case was
created.

**Initial GitHub snapshot:** the audit recorded PRs #30–#40 as open at that time. That snapshot is historical. At 2026-11-29 09:00 UTC, GitHub showed PRs #30–#90 merged and no open PRs; the current state is tracked near the top of this document and in the execution journal.

The current package sequence and spending/authorization gates are in the [GPU lab
implementation backlog](../gpu-lab/IMPLEMENTATION_BACKLOG.md), with the current
provisional price envelope in the [cost report](../gpu-lab/COST_REPORT.md) and
evidence classification in the [evidence manifest](../gpu-lab/EVIDENCE_MANIFEST.md).
The execution journal retains failed attempts and session history; this goal remains
the durable status page.

## Scope and architectural constraints

- AWS only for cloud infrastructure; preferred region `us-east-1`. Use a standard Ubuntu AMI and learn/install the NVIDIA stack manually before writing idempotent Ansible automation.
- One NVIDIA L4 GPU EC2 instance at a time; start at `g6.xlarge`, consider `g6.2xlarge` only with measured CPU or system-memory justification. No T4, A10G, A100, H100, other accelerator, EKS, self-managed Kubernetes, multi-GPU, RDS, ElastiCache, NAT Gateway, persistent load balancer, or expensive managed monitoring in this project.
- Keep the local CPU ONNX inference path, its evidence, and the existing EKS contract intact. Add an isolated EC2 GPU profile and adapt shared gateway components only through narrow interfaces.
- Target model begins with `Qwen/Qwen2.5-1.5B-Instruct`; verify official license, revision, artifact integrity, compatibility, and memory needs before deployment. Try larger/quantized variants only after the first model is stable and within budget.
- Use Terraform for AWS create/destroy; Ansible for repeatable host configuration after manual learning; Docker Compose for the single-host application stack. Prefer Systems Manager Session Manager and no public inbound service ports. Enforce IMDSv2, encryption, project tags, account/region/instance guards, exact reviewed plans, and independent teardown verification.
- Tenant identity remains server-side. Redis quotas are logical admission controls, not physical GPU isolation. Never claim GPU partitioning, high availability, distributed computing, zero-downtime releases, bare-metal administration, or production reliability without corresponding evidence.
- No prompts, completions, credentials, keys, session tokens, raw state, saved plans, or unreviewed environment dumps in public Git. Keep model artifacts and large/raw evidence outside the repository when necessary; publish sanitized summaries and references.
- Use the repository's guarded Terraform, Ansible, Session Manager, and Docker Compose path for the complete GPU lifecycle. No third-party deployment service is required. Follow the GPU batch runbook and preserve all existing AWS cost and authorization gates.

## Phases and acceptance gates

Each phase remains incomplete until its execution evidence is recorded. Static code or a diagram alone does not satisfy an execution gate.

1. **Repository audit, research, architecture:** inspect source, tests, Compose, Terraform, runtime abstractions, gateway, admission, identity, registry, telemetry, CI, docs, and historical evidence; run existing validation and record baseline failures; research current official documentation; produce proposed topology, data-flow/security/release/teardown diagrams, risk register, and actionable backlog. Gate: baseline and gaps evidenced; references and decisions recorded.
2. **Isolated AWS EC2 infrastructure:** separate Terraform root for one L4, minimum VPC/subnet/routes/security/IAM/instance profile, encrypted gp3, IMDSv2, tags, SSM, expiry guard, reviewed exact saved plan, and account/region/instance/one-GPU guards. Gate: within approved spend/time boundary, one authorized L4 is reachable privately through SSM and its exact resources can be destroyed and independently checked.
3. **Ubuntu, drivers, CUDA, containers:** manually install and verify compatible pinned Ubuntu/kernel/driver/CUDA/Docker/NVIDIA Container Toolkit/PyTorch versions; run a real CUDA container and synchronized PyTorch GPU computation; then implement and repeat Ansible for idempotency. Gate: L4 is visible and real host/container GPU computation succeeds; versions and troubleshooting are recorded.
4. **GPU performance lab:** repeatable CPU/GPU vector and matrix workloads, transfer/memory/precision/batch experiments, synchronization-correct timing and profiling; Triton/Nsight only if compatible and useful. Gate: actual measurements and profiler evidence, no fabricated numbers.
5. **vLLM model serving:** pin vLLM and model revision; manually fetch/verify and serve Qwen 1.5B first, then make Docker deployment reproducible; validate real API, stream, health/readiness, startup, GPU telemetry, shutdown and cache behavior. Gate: real L4 inference and evidence.
6. **Multi-tenant integration:** preserve ONNX; integrate vLLM with authenticated gateway, tenant model grants, shared Redis request/token/concurrency/queue limits, reservation/reconciliation, timeout/cancellation/failure cleanup, privacy-safe metering, and synthetic customer-support/engineering/research tenants. Gate: real GPU requests and cross-tenant/security/failure behaviors proven across replicas.
7. **GPU and AI observability:** collect available DCGM, node, vLLM, gateway, Redis, Prometheus, Grafana, Alertmanager, OpenTelemetry, and Tempo signals; correlate requests safely and exercise alerts. Gate: live workload data, controlled alert behavior, metric definitions/limits documented.
8. **Benchmarking and FinOps:** prebuild controlled benchmark scripts; measure latency, throughput, memory, concurrency, startup, contention, overload, model and precision trade-offs; record runtime metadata and raw result references; explain cost formulas and distinguish estimates from settled billing. Gate: reproducible real-GPU report with charts and evidence.
9. **Evaluation and governed model releases:** version a synthetic evaluation set; use deterministic checks where possible; bind model revision/digest and evaluation to immutable release plans, independent approval, sequential release/reject/rollback for one GPU. Gate: real evaluation, a rejected candidate, and verified rollback; no concurrent canary claim without proof.
10. **Incident and recovery exercises:** safely inject reversible GPU/driver/container/model/queue/Redis/gateway/metrics failures; preserve real logs and evidence; report diagnosis, root cause, fix, recovery duration and limits. Gate: representative real incidents and independently checked recovery.
11. **Automation and CI:** Terraform/Ansible/Compose/Make orchestration, local/static CI, security and dependency checks, cloud actions gated and never run on ordinary PRs, repeatable configuration. Gate: clean automation tests and preserved existing validation.
12. **Clean-room and teardown:** reproduce from clean project state, capture evidence, destroy only authorized project resources, independently verify absence and report estimated/settled costs. Gate: all required lifecycle evidence and no unintended remaining billable project resources.

## Required documentation and evidence

Write documentation with every implementation package. Maintain the goal, PR-numbered tickets (`docs/tickets/pr-<number>.md`), execution journal (`docs/gpu-lab/EXECUTION_JOURNAL.md`), implementation status, validation, architecture diagrams, risk register, sanitized evidence manifest, benchmark/incident/cost records, and phase-specific runbooks as work proceeds.

Final deliverables, when the evidence exists: `FINAL_PROJECT_REPORT.md`, `MANUAL_REPRODUCTION_GUIDE.md`, `AI_INFRASTRUCTURE_HANDBOOK.md`, `BENCHMARK_REPORT.md`, `INCIDENT_RESPONSE_HANDBOOK.md`, `INTERVIEW_PREPARATION.md` (at least 100 substantive Q&As with follow-ups and evidence-based STAR examples), `COST_REPORT.md`, and a searchable, professionally rendered PDF report; editable Word output where practical. These must explain the real implementation and label every proposed, static, simulated, local, AWS-planned, AWS-executed, measured, estimated, or billed claim accurately.

Evidence manifest entries identify filename, capture date, phase, PR, commit, what is and is not demonstrated, and whether evidence is local/simulated/static/real AWS. Use genuine screenshots or genuine sanitized command output. Never synthesize console screenshots or measurement results.

## Research requirements

Before each relevant implementation, consult current official sources for AWS G6, EC2 drivers, SSM, service quotas, budgets/pricing, Terraform/AWS provider, Ubuntu, NVIDIA driver/CUDA/container toolkit/DCGM/Nsight, Docker, PyTorch/Profiler, Triton, vLLM, Qwen licensing/model card, Prometheus, Grafana, Alertmanager, OpenTelemetry/GenAI conventions, Redis, MLflow, evaluation, and GitHub Actions. Record the exact version/date and how the source affected a decision. Do not add a tool merely because it was researched.

## Cost, approval, and resource boundaries

The user first set a maximum project AWS budget of USD $25, then raised the total ceiling to USD $40 on 2026-12-01. The $40 limit covers all project AWS usage; it is not a target or a hard AWS billing stop. Refresh the full cost estimate, attribution, runtime, resource scope, expiry/cleanup, exact plan, and teardown review before further paid work.

Owner direction on 2026-12-01 raised the total project AWS spending ceiling from `$25` to `$40` and asked to extend the active L4 runtime until GPU work is complete. The previous conservative 20-hour estimate is `$26.82`; extending the dated model to 30 cumulative L4 hours is about `$37.09`, including the existing general reserve, leaving about `$2.91` modeled headroom. This is an estimate, not settled billing or a hard AWS stop. Treat 30 cumulative GPU hours as a planning ceiling under the `$40` limit; stop earlier if refreshed project costs or attribution make the ceiling uncertain. Renew each expiry by at most 12 hours, through reviewed Terraform plans that cannot replace the active instance, and update the guest timer with Ansible. Keep one L4 only. Budget alerts are notifications, not hard caps. Record instance-hours and retrieve actual billing data when available. Keep credentials private.

## Current project state

**Latest repository/AWS update (2026-12-01 12:49 UTC; AWS inventory checked at 12:46 UTC):** PR #166 merged as `84f44b1`, PR #167 as `6bf6383`, and PR #168 as `6f2965c`; no pull requests are currently open. PR #168 passed all six CI checks and review. Its real L4 container visibility drill used merged source `6f2965c` and returned a recognized no-device diagnostic with exit 6 when GPU visibility was disabled, then exactly one NVIDIA L4 with `--gpus all`. The helper removed both temporary containers, left all 13 serving Compose containers unchanged, restored the host checkout to `7162f42`, and an independent SSM check found gateway, vLLM, Redis, and MLflow healthy. See the incident report and evidence manifest. Read-only AWS reconciliation at 12:46 found one running `g6.xlarge` in `us-east-1b`, SSM Online, and matching tag/Scheduler expiry at 19:40 UTC; the isolated Terraform state contains 14 managed resources plus two data-source records. Tracked cumulative runtime at 12:49 is about 16h51m and compute-only arithmetic about `$13.56`; neither is settled billing. The `$40` cap and 30-hour / `$37.09` planning estimate remain current; a 40-hour estimate is about `$49.45`. No resource or expiry mutation occurred. Remaining gates include human review and independent approval/release/rollback, separate request-concurrency and noisy-tenant proof, dashboard/trace and cost evidence, other incident drills, GPU clean-room reproduction, evidence export, scoped teardown, cost reconciliation, and educational deliverables.

**Repository follow-up (2026-12-01 13:05 UTC; AWS state last checked at 12:46 UTC):** while preparing the separate request-concurrency drill, source review found that the helper accepted GPU-slot rejection as proof of the tenant request ledger. No live request-concurrency result had been claimed. Ticket #170 moves request admission before GPU capacity and tightens the result classifier; 17 focused tests plus the full Python suite passed. The live drill remains outstanding pending PR CI and review. No AWS call or mutation occurred for this source change.

**Latest repository/AWS update (2026-12-01 13:48 UTC):** PR #170 merged at 13:35:49 UTC as `3bad66f9bcf7b8b94eeb85c0425ac697e56da0f1`; all six required checks passed on final head `024aca6`, including the recorded fresh-runner local clean-room cycle. The guarded host deployment advanced the clean SSM checkout and private provenance pin to `3bad66f`; a first attempt stopped before Compose because the pin still named `7162f42`, then succeeded after only that private pin was corrected. The refreshed short-lived synthetic research token used the existing key pair (unchanged) and remained mode 0600. Real L4 trial `d4276805-4817-409c-bfa1-0c4a70ec8573` ran two concurrent requests through gateways 8081/8082: one HTTP 200 vLLM response with 294 total tokens, and one HTTP 429 from `tenant_request_admission` with `tenant queue wait exceeded`. Independent SSM check `93794839-ecbb-48bf-960c-741233b6ae36` confirmed all request/GPU Redis counters and both gateway active gauges at zero, all 13 Compose services running, gateway/vLLM readiness HTTP 200, clean source, one L4, and matching 19:40 UTC guest timer. See ticket #170 and the evidence manifest. This proves one bounded logical request-concurrency case, not sustained capacity or physical isolation. Noisy-tenant behavior remains open. No Terraform resource or expiry was changed.

**Latest repository update (2026-12-01 14:41 UTC):** PR #171 merged as `f76addd`; PR #172 is ready for review on `codex/noisy-tenant-saturation-drill`. Its three-request helper passed all six required jobs on initial code head `72c4a089`, including clean-room run `46666467346`. After recording that evidence, current head `8b5fe9bb2344ffb06cf6d5ba62493146bf98da7c` also passed all six jobs, including a second fresh-runner clean-room run `46668274457`; both runs are listed in the governance validation file and evidence manifest. The CI record update is being completed in the ticket and journal. Focused tests (15), Ruff, shell syntax, docs links (165 files), and whitespace checks passed. Full `make verify` passed Ruff and 357 tests (2 skipped), but local dependency auditing could not run because the preserved Python 3.14 `.venv` lacks `pip_audit`; fresh-runner supply-chain checks passed. No AWS test or deployment has run for #172 and no noisy-tenant result is claimed. No PR review exists yet; an additional push-event workflow ended failed with no jobs or downloadable log, while the required PR-event workflow passed all six jobs. Next: finish and validate the record, pass updated PR checks and resolve any review feedback, merge only under repository rules, then refresh AWS/host/token/cost/expiry state before any bounded run. Last verified cloud snapshot remains 13:48 UTC: about 17h50m cumulative runtime, about `$14.36` compute-only, and expiry at 19:40 UTC; `$40`/30-hour limits remain unchanged.

**Code-review corrections (2026-12-01 14:50 UTC):** first, source review found `_active_count` treated a missing gateway active-request metric as zero. The pushed fix on `47a0a69` now fails closed; all six PR checks passed in run `46672463185`. A second automated review found that simultaneous client starts did not establish that customer-support succeeded while research was active. The current local revision waits for the research gauge, checks the competing research rejection, samples both tenant gauges while support is in flight, and requires support to finish before research. Twenty-one focused tests pass, but this overlap correction is not yet pushed or CI-validated. No AWS test was run.

**Latest local update (2026-12-01 15:08 UTC):** the PR review's temporal-overlap issue is now addressed in the worktree: a 1,024-token research request must be observed active; a competing research request must be rejected while it remains active; and customer-support must return HTTP 200 while both tenant gauges overlap and before research finishes. The 21 focused tests and Ruff/format checks pass. This code and its updated docs have not yet been pushed or CI-tested. PR #172 remains unmerged; no live noisy-tenant result exists.

**Latest PR update (2026-12-01 15:17 UTC):** the temporal-overlap change is pushed as `0b6f05f529db0d928376b5345ca930d0c3bd904c`; all six checks, including the fresh-runner clean-room job, passed in run `46675904491`. The P2 review thread has been resolved with the code change. Governance validation, ticket, journal, and evidence manifest now record the exact run. The live AWS test remains pending; refresh host, instance, SSM, source pin, token, Redis, expiry, runtime, and cost state before it.

**Latest review update (2026-12-01 15:31 UTC):** a second review found that active-request tenant metric series do not exist on an idle gateway until a request uses that tenant. The current local revision initializes active and queue gauges to zero for every configured tenant when each gateway starts, with a registry test. The focused suite passes 22 tests and Ruff/format checks pass; this change still awaits push and CI. The live test remains unrun.

**Pre-drill snapshot (2026-12-01 12:34 UTC; superseded by the latest update):** PR #168 head `1557816` passed its first six-job CI run, including the local CPU clean-room sequence. At that point the actual L4 container visibility drill had not run; its later outcome is recorded above and in the incident report.

**Historical AWS execution snapshot (2026-12-01 05:14 UTC; refresh before any action):** PR #157 merged as `1929e93` after all six merge-commit checks passed. No PR is open. AWS identity is valid in the designated profile; the one `g6.xlarge` in `us-east-1b` is running and SSM Online, the remote GPU state has 14 managed resources, the 4-vCPU quota is applied, and the one-time termination remains enabled for `12:50 UTC`. The host checkout is clean at the merged commit. Two Ansible runs completed with `ok=34, changed=0, failed=0, unreachable=0, skipped=7`; `python3.12-dev` was already present from the earlier manual repair, so these runs prove convergence/idempotency but not the absent-to-installed transition. The post-merge Triton run passed exact PyTorch comparison and recorded `g6.xlarge`, `us-east-1`, NVIDIA L4, driver `580.196.11`, CUDA `13.0`, PyTorch `2.14.0+cu130`, Triton `3.8.0`, and source `1929e93`. It reported median `0.066 ms` and cache-sensitive effective rate `177.5568 GiB/s`; this small run does not establish a performance improvement or LLM throughput. NumPy remains absent from the standalone venv and produced a warning, but the kernel passed.

- **Active phases:** finish the remaining Phase 9–12 acceptance gates and final learning deliverables.
- **Next:** fix and rerun the bounded retry drill through PR #186 only after validation. Run the bounded retry-amplification drill, then finish human assessment, independent release approval and sequential promotion/rollback, observability export and cost join, GPU clean-room, evidence export, scoped Terraform teardown, independent absence and final cost checks, and the report/guide/handbook/PDF/Word deliverables. Keep the 2026-12-02 01:58 UTC expiry and $40/30-hour limits in force.
- **Completed:** baseline audit/research; one-L4 provisioning; manual NVIDIA/CUDA/PyTorch setup; Docker GPU access; Qwen/vLLM inference; signed tenant inference; direct and gateway benchmarks; deterministic v3 evaluation; Redis/DCGM alert recovery; CUDA, Triton, Nsight Systems; Ansible convergence/idempotency; expiry renewal; PR #168 container-visibility failure/recovery; PR #170 request-concurrency rejection; PR #172 noisy-tenant rejection plus cross-tenant serviceability; PR #177 gateway replica recovery; PR #180 live rejection of a distinct failed 7B candidate; PR #182 host reboot/recovery; PR #183 missing-model startup failure/recovery; and bounded CUDA-memory and model-cache-pressure failures with independent recovery checks, documented in ticket #184 in progress.
- **Still outstanding:** human assessment of the 7B v3 subjective case; independent release approval, sequential promotion, and verified rollback; retry amplification; dashboard/trace exports and telemetry join; GPU clean-room; evidence export; scoped teardown and independent absence/cost checks; final report, manual guide, handbook, incident handbook, 100-question interview guide, and PDF/Word exports.
- **Open PRs (2026-12-01 21:37 UTC):** PR #186 will record the retry-drill diagnosis and safe retry result if it passes. PR #183 merged as `fe953f0`; PR #182 merged as `81ee889`; PR #181 merged as `4e79cfb`; earlier PRs are recorded in the implementation status and GitHub history.
- **AWS resources:** 14 managed resources plus two data-source entries remain in the isolated GPU Terraform state, including one running L4 host in `us-east-1b`. At 17:08 UTC SSM was Online and the enabled one-time expiry was renewed to `2026-12-02T01:58:00Z`; EC2 tag, Scheduler, and guest timer agree. Shared state, lock table, and notification Budget are outside the GPU root. Final teardown and independent absence checks remain outstanding.
- **Cost/runtime:** at 21:37 UTC cumulative L4 runtime extrapolates to approximately 25.65 hours and compute-only arithmetic approximately `$20.65` at `$0.8048/hour`. The project-tag Cost Explorer query has no settled December result. The `$40` total ceiling and 30-hour plan remain binding; the 30-hour estimate is `$37.09`, while 40 hours estimates `$47.36` and exceeds the cap.
- **Validation:** PR #180 merged as `34aff70`; all six required checks passed. Live MLflow run `b51819ee46d24fc1b72160341bac0799` records one deterministic failure in the distinct 7B AWQ v1 candidate; the live API returned the expected 422 before plan creation. PR #181 merged the sanitized rejection evidence. PR #182 merged as `81ee889` after all six checks passed and records the planned host reboot and recovery. The live isolated missing-model startup failed as expected and the champion recovered; PR #184 merged the memory/cache evidence and PR #185 merged the guarded retry helper. The first live retry attempt failed with a generic `RuntimeError`; independent service and admission recovery passed, while the precise assertion failure remains unknown. This does not prove approval, promotion, sequential rollback, host HA, or physical GPU isolation.
- **Definition of done:** mark this goal complete only after every essential phase has genuine evidence; local CPU and EKS contracts remain intact; GPU inference, tenant controls, telemetry, benchmarks, evaluation, release, incidents, clean-room reproduction, teardown, costs, and educational deliverables are verified; all PRs are resolved; and no project GPU resources remain after authorized teardown.

## Change log

- 2026-12-01 09:12 UTC: PR #163 merged as `7a5a8ce`; all six checks passed after one
  local-e2e retry. The guarded deployment rebuilt both gateways and MLflow, readiness
  passed, and four real cancellations were recorded and released across both replicas.
  A normal inference then returned HTTP 200. Sanitized live evidence was added. The
  user requested 40 runtime hours; raising the existing 30-hour/$40 ceiling to 40
  hours projects about $49.45, and clarification of a $50 cap is pending. No expiry
  extension beyond 19:40 UTC has been applied.
- 2026-12-01 10:18 UTC: PR #165 merged as `7162f42`; the guarded host was updated to
  merged main. A real champion restore preserved the platform source pin. The 7B AWQ
  v3 evaluation passed six deterministic checks and was exported from MLflow; its
  subjective summary remains for human review. The 1.5B champion was restored and the
  authenticated post-restore smoke passed. The current expiry and $40/30-hour boundary
  were unchanged.
- 2026-12-01 11:19 UTC: a bounded real-L4 two-gateway test admitted one research
  request and rejected the other through the shared Redis GPU-slot capacity quota.
  Both gateways and all six Redis counters returned to idle. The separate request
  concurrency ledger remains unproven. PR #167 records the helper, first failed
  attempts, and sanitized success evidence; the host source was restored to `7162f42`.
- 2026-12-01 11:39 UTC: PR #167 merged as `6bf6383` after all six CI jobs passed.
  A read-only AWS reconciliation confirmed the same running L4 and 19:40 UTC expiry.
  Prepared ticket #168 for a bounded cached-container GPU visibility incident drill;
  local tests pass, but its live negative and positive observations remain outstanding.
- 2026-12-01 12:34 UTC: PR #168 head `1557816` passed all six CI jobs, including a
  fresh Ubuntu local CPU end-to-end cycle in run `46646499787`; the exact command list
  is recorded in `docs/governance/VALIDATION.md`. Nine focused tests passed, and the
  latest review found no major issues. The helper still has not run on the L4. The
  latest AWS inventory remains the 11:39 UTC read-only check; no AWS mutation or
  expiry extension occurred during this repository work. Publish the validation
  record, complete PR checks/review, then run the bounded host drill under the current
  cost and expiry controls.
- 2026-12-01 12:49 UTC: PR #168 merged as `6f2965c` after its clean-room record was
  published, all six checks passed, and the latest review found no major issues. The
  real L4 drill observed the expected no-device diagnostic with exit 6, then exactly
  one L4 with explicit GPU access. Both temporary containers were removed; serving
  containers stayed unchanged and healthy; the host checkout was restored and checked
  independently. See ticket #168 and the incident report. AWS remained under the
  previously verified 19:40 UTC expiry with no resource or expiry mutation. The next
  work is separate tenant concurrency/noisy-tenant proof, governed model releases,
  remaining observability and incident gates, GPU clean-room reproduction, evidence,
  teardown, final cost reconciliation, and learning deliverables.
- 2026-12-01 13:05 UTC: source review of the request-concurrency helper found it could
  accept shared GPU-slot rejection as proof of the separate Redis request ledger. No
  live result had been claimed. Prepared ticket #170 to perform request/token
  admission before GPU-capacity allocation, release reservations on capacity failure,
  and require request-ledger-specific rejection evidence. Seventeen focused tests and
  the full Python suite passed; the existing local audit step could not run because
  `pip_audit` is absent from the retained Python 3.14 environment. No AWS call or GPU
  action occurred. Live concurrency proof remains open.
- 2026-12-01: PR #166 opened with the sanitized 7B evaluation, cost/runtime update,
  and exact champion-recovery evidence. Current-head CI and review are pending.

- 2026-12-01 08:40 UTC: refreshed short-lived synthetic identities and authenticated
  smoke passed. A live 512-token cancellation probe returned HTTP 200 and a content
  event but no request-outcome delta; active gauge and Redis lease returned to zero.
  This failure led to the merged PR #163 fix and its successful live retest.

- 2026-12-01 08:15 UTC: PR #161 merged; applied its reviewed expiry-only Terraform plan
  and renewed the guest timer through SSM. Both independent expiry controls now read
  19:40 UTC with the same L4 still running. Updated current cost/runtime and acceptance
  gates; added sanitized execution evidence.

- 2026-12-01 06:08 UTC: PR #159 merged as `11e2a40` after six checks and its GitHub clean-room passed. Live cancellation helper confirmed cleanup but no request outcome counter delta; its post-cancel inference did not run. Added an unmerged fallback in gateway finalization and a regression test; 32 focused tests and Ruff pass locally. The host remains under its fixed expiry, with about 10h10m tracked L4 runtime and `$8.18` compute-only arithmetic.
- 2026-12-01 05:25 UTC: Diagnosed the cancellation helper failure as a fixed-order Prometheus-label match, added label-order-independent parsing and regression cases, and passed seven focused tests plus Ruff. Live rerun remains outstanding. PR #158 contains the preceding docs-only AWS/status reconciliation and its CI was queued at capture.
- 2026-12-01 05:14 UTC: Reconciled PR #157 merge, post-merge Ansible and Triton results,
  active GPU instance/state/expiry, runtime and cost limits across the goal, backlog,
  status, cost/risk records, benchmark report, evidence manifest, journal, and ticket
  #157. Added ticket #158 for the documentation-only follow-up. The current tracker has
  eight remaining failure-drill categories out of 29 original candidate scenarios. The
  docs-only PR has not yet been opened; validation was rerun locally.

- 2026-12-01 04:57–05:14 UTC: PR #157 merged as `1929e93` and all six merge-commit
  checks passed. The live L4 identity, state count, quota, SSM, and fixed expiry were
  read-only verified. Two Ansible runs reported `changed=0`; the package had been
  installed manually earlier, so package installation from an absent state remains
  unobserved. A post-merge Triton run passed exact PyTorch comparison and recorded
  complete host and source metadata. Its 0.066 ms median is a separate short sample,
  not a performance trend. The `$25` ceiling and `12:50 UTC` expiry remain unchanged.
- 2026-11-30 22:50 UTC: PR #153 merged as `d362602`; all six CI jobs passed in run
  `46529632371`, its review summary found no issues, and both source branches were
  removed. The stale PR #95 Budget absence was relabeled historical; current inventory
  says the `$10` account notification Budget is retained. A 23:02 UTC read-only check
  confirmed its 50/80/100% actual-cost notifications and one owner-matching email
  subscriber per threshold; the private address was not recorded. All three alerts
  were in `ALARM` state, and the Budget remains notification-only.
- 2026-11-30 22:52 UTC: refreshed the remaining GPU-work cost scenario. Eleven more
  instance-hours model `$23.7489` all-in and 17h 00m 38s cumulative runtime under the
  current assumptions. The added one-hour incident allowance is unvalidated; this
  estimate is not a settled bill or apply authorization. PR #154 is being prepared.
- 2026-11-30 23:02 UTC: read-only Cost Explorer still returned `Estimated=true` and
  `$0.942552` under the project tag. Read-only Budget calls confirmed the `$10` account
  Budget's actual 50/80/100% thresholds and one owner-matching email subscriber per
  threshold without recording the address. All notifications were `ALARM`; no hard
  spend stop exists. PR #154 records the sanitized evidence; no AWS mutation occurred.
- 2026-12-01 02:24–03:01 UTC: the new L4 host passed direct and Compose Qwen inference,
  three-tenant gateway smoke, six deterministic evaluation checks, four stream
  cancellations with zero remaining Redis leases, and a 75-second DCGM scrape outage
  that fired its alert and recovered. A live model-registration check exposed the
  vLLM positional-argument compatibility bug; no release state changed. Added a
  regression-tested source fix, reusable cancellation helper, sanitized evidence, and
  two incident reports. Focused tests passed 19 cases; PR CI and review remain pending.
  Tracked GPU use is about 7h03m33s, with the `$25` hard cap and 20-hour target still
  binding and actual project billing unavailable.

- 2026-11-30 22:04–22:12 UTC: refreshed AWS identity, quota, EC2, remote GPU state,
  expiry schedule, retained bootstrap resources, and Cost Explorer using read-only CLI
  calls. The quota is 4.0 vCPUs and `CASE_CLOSED`; GPU remote state has zero managed
  resources. Cost Explorer is estimated and mismatched (`$0.94` project-tag view vs
  `$4.84` tracked compute-only; about `$25.02` account-wide including unrelated use).
  Resource Groups Tagging API still returns two EC2 ARNs that EC2 describe APIs do not
  return. No AWS mutation or GPU runtime occurred. PR #152 records the evidence and
  blocks further apply until cost and inventory uncertainty are resolved.

- 2026-11-30 21:36 UTC: PR #149 merged as `4b27fce`; all six required CI checks
  passed and the source branch was deleted. Prepared PR #150 to add three
  interview-focused controlled drills: GPU device visibility inside containers,
  bounded model-cache storage pressure, and retry amplification. These are procedures
  only, not executed incidents. The earlier 10-hour GPU batch estimate does not
  include validated time for the new drills and must be refreshed before launch.
- 2026-11-30 21:39 UTC: PR #150 opened at `523021a` after documentation validation for
  145 Markdown files and a clean whitespace check. CI and review are pending; no AWS
  resources or GPU runtime were used.
- 2026-11-30 21:47 UTC: PR #150 merged as `eade3a6` after all six required checks
  passed in run `46519178357`; automated review found no issues and the source branch
  was deleted. The three added scenarios remain planned only; no fault was executed.
  PR #151 is recording this merge and current status.
- 2026-11-30 21:50 UTC: Opened PR #151 at `c63800f` after documentation link and
  whitespace validation. Required CI and review are pending; no AWS action occurred.

- 2026-11-30 18:23 UTC: PR #141 merged as `aecc98e`. A fresh one-L4 root was
  applied in `us-east-1c`; the pinned NVIDIA driver and CUDA Toolkit were manually
  installed and `nvidia-smi` identified the L4. The exact instance was stopped before
  non-GPU documentation work; the 14-resource Terraform root remains. Tracked
  cumulative runtime is 5h 30m 56s, about `$4.44` compute-only. Expanded Phase 10 with
  bounded noisy-tenant/queue pressure, one gateway replica loss/recovery, and EC2
  reboot/recovery. These three are planned, not executed. One real GPU Redis outage is
  complete; eight GPU-backed incident checks remain. Ticket #142 records this package.
  Opened PR #142 at `3e00d44` for the documentation and evidence updates.

- 2026-11-30 16:30 UTC: PR #141's published head `9ec8fd1` passed all six checks in run
  `46456711097`. The exact destroy plan `20261130T161917Z` removed 14 GPU-root
  resources; the scoped AWS verifier and empty remote state list passed. The two L4
  lifecycles totaled 5h 12m 6s, with a `$4.19` compute-only estimate. Updated status,
  architecture, benchmark/FinOps, incident, runbook, and report drafts. Current local
  docs validation passed for 136 Markdown files before the last edits and will be
  rerun. Human review, release/rollback, clean-room reproduction, remaining evidence,
  final documents/PDF/Word, and PR #141 current-head CI remain open.

- 2026-11-30: PR #131 merged as `7a8fb31`; all six checks passed in run
  `46330674074`, automated review found no issues, and the source branch was removed.
  It records PR #130's merge, the latest `g6.xlarge` price check, and the exact
  non-GPU bootstrap plan awaiting separate apply authorization. No AWS mutation, GPU
  execution, or spend occurred. Ticket #132 records this merge and current gate.

- 2026-11-30: PR #130 merged as `456bf3a`; all six checks passed in run
  `46329302071`, and automated review found no issues on final head `fc84e04`. Its
  private Budget-recipient input and validated seven-create bootstrap plan are recorded
  without committing the address or saved plan. The plan was not applied. No AWS
  mutation, GPU execution, or spend occurred. The source branch was removed. Ticket
  #131 records the merge, current CLI price check, and remaining owner authorization.

- 2026-11-29: PR #128 merged as `cf78523`; all six checks passed in run
  `46323397056`, automated review found no issues, and the source branch was removed.
  It records PR #127's merge. No AWS mutation, GPU execution, or spend occurred.
  Ticket #129.

- 2026-11-29: PR #127 merged as `0193df9`; all six CI jobs passed in run
  `46322662079`, automated review found no issues, and the source branch was removed.
  It records PR #126's merge and existing AWS gates. No AWS mutation, GPU execution,
  or spend occurred. Ticket #128.

- 2026-11-29: PR #126 merged as `8953ad2`; six CI jobs passed in run `46321782887`,
  automated review found no issues, and the source branch was removed. It records PR
  #125's merge and the still-missing launch inputs. No AWS mutation, GPU execution, or
  spend occurred. Ticket #127.

- 2026-11-29: PR #125 merged as `d4c257e`; all six CI jobs passed in run
  `46320915356`, automated review found no issues, and the source branch was removed.
  It records PR #124's merge and confirms the required private Budget recipient remains
  absent from the execution environment. No AWS mutation, GPU execution, or spend.
  Ticket #126.

- 2026-11-29: PR #124 merged as `9408cca`; six CI jobs passed in run `46320125348`,
  automated review found no issues, and the source branch was removed. It records PR
  #123's merge and the missing private Budget-recipient input. No AWS mutation, GPU
  execution, or spend occurred. Ticket #125.

- 2026-11-29: PR #123 merged as `e07394d`; all six CI jobs passed in run
  `46319014778`, automated review found no issues, and the source branch was removed.
  It records PR #122's merge and the latest known AWS state. No AWS mutation, GPU
  execution, or spend occurred. Ticket #124.

- 2026-11-29: PR #122 merged as `c971533`; all six checks passed in run
  `46318247027`, automated review found no issues, and the source branch was removed.
  The merge reconciliation records PR #121's merge and the same scoped AWS evidence.
  No AWS mutation, GPU execution, or spend occurred. Ticket #123.

- 2026-11-29: PR #121 merged as `8bd34f0`; all six CI jobs passed in run
  `46317487721`, automated review found no issues, and the source branch was removed.
  It records PR #120's merge and the latest scoped AWS inventory. No AWS mutation,
  GPU execution, or spend occurred. Ticket #122.

- 2026-11-29: PR #120 merged as `a62d7ad` after six CI jobs passed in run
  `46316459065`; automated review found no issues and the source branch was removed.
  This records PR #119's merge and keeps the current repo-managed deployment direction
  and AWS gates explicit. No AWS mutation, GPU execution, or spend occurred. Ticket #121.

- 2026-11-29: PR #119 merged as `4d718b7` after six CI jobs passed in run
  `46315448007`; the automated review found no issues and the source branch was
  removed. Current deployment instructions no longer require DavDeploy. No AWS
  mutation, GPU execution, or spend occurred. Ticket #120 records reconciliation.

- 2026-11-29: Owner directed the project to continue without DavDeploy. Active project
  instructions and navigation now point to the repository's guarded Terraform,
  Ansible, Session Manager, and Compose path. The prior handoff checklist is marked
  deprecated without rewriting historical journal entries. This source-only change
  does not satisfy any AWS/GPU acceptance criterion. Ticket #119.

- 2026-11-29: PR #105 merged as `adbf7ed`. It reconciles PR #104's merge, closes the Node.js warning ticket, and records static readiness results. A fresh CLI check confirms the Qwen revision, Apache-2.0 license, weight size/hash metadata, vLLM v0.34.0 latest release, and unchanged AMD64 image digest. No model or image layers were downloaded; no AWS/GPU operation occurred. Four local observability images were removed after use; host-reported free space stayed at 2.3 GiB.

- 2026-11-29: PR #99 merged as `5abaad1`; all six checks passed in run `46261891889`. A targeted `AWSDataTransfer` query matched the US East internet-egress product. Converting the reserved 1 GiB to decimal GB updates the provisional envelope to `$18.602286602` (rounded `$18.60`) with `$6.397713398` headroom under the `$25` cap. No AWS resource or GPU action occurred.

- 2026-11-29: PR #98 merged as `9fb9f4f`; all six jobs passed in run `46260773682`. A targeted S3 API request query matched Tier 1 and Tier 2 prices, correcting a stale no-match claim and separating request SKUs from the storage SKU. No AWS mutation or GPU operation occurred.

- 2026-11-29: PR #97 merged as `fbc0b34`; all six checks passed in run `46259586889`. Fresh read-only AWS inventory found no active tagged project instance or named bootstrap resources. A targeted AWS Price List API lookup matched the current DynamoDB On-Demand read/write rates and corrects a stale no-match statement in the cost report. No mutation or GPU operation occurred.

- 2026-11-29: read-only AWS reconciliation at 11:52 UTC reconfirmed expected account identity, 4.0 G/VT vCPU quota, no active EC2 instances tagged for this project, and absence of the named project state bucket, lock table, and Budget. PR #96 merged as `ab6e537`; its six required checks passed in run `46258606831`. No AWS mutations or GPU operations occurred.

- 2026-11-29: opened PR #96 to record PR #95's verified merge and update current status. PR #95 merged as `e66a6cf`; final head `d9e7032` passed all six jobs in run `46257728942`, and both review threads were resolved. No cloud/GPU operation occurred.

- 2026-11-29: PR #95 merged as `e66a6cf` at 11:39:04 UTC after all six required jobs passed on final head `d9e7032` in run `46257728942`. Its two review threads were resolved. The Budget preflight rejects filters and custom billing views; no AWS resource, GPU execution, or spend resulted.

- 2026-11-29: PR #94 merged as `061ad28` at 10:57:11 UTC; all six required checks passed in run `46254295684`. A read-only AWS inventory reconfirmed quota and project resource absence without exposing account identity. A Phase 2 preflight gap was found: checking only that a Budget name exists does not establish its amount, alert thresholds, or subscribers. The new preflight guard validates those details while keeping email addresses out of output.

- 2026-11-29: PR #93 merged as `575c1a6` at 10:44:04 UTC; all six required jobs passed in run `46253239603`. Documentation now reflects PR #92 and the docs-link target includes ticket93. Static testing found a numeric threshold coercion gap in the bootstrap saved-plan validator; a focused fix and additional tests are prepared for PR #94. No AWS/GPU action or spend occurred.

- 2026-11-29: PR #92 merged as `95567bc` at 10:17:50 UTC; all six required checks passed in run `46251075930`. The documentation records PR #91's full backend-disabled Terraform validation and confirms the goal remains in Phase 2 static readiness. No AWS plan, mutation, GPU use, or spend occurred.

- 2026-11-29: PR #91 merged as `d79c610`; all six required checks passed in run `46249906071`, with no review findings. `make terraform-validate` also passed the bootstrap root, the existing EKS contract, and all 12 GPU Terraform mock tests using backend-disabled initialization. No AWS plan, mutation, GPU use, or spend occurred.

- 2026-11-29: PR #90 merged as `9c9a7a4`; six required CI jobs passed in run `46244732794`; review found no issues and no unresolved threads remained. Its local and remote source branches were removed after confirming merge. No AWS mutation or spend occurred.

- 2026-11-29: PR #89 merged as `5aaf421`; six required CI jobs passed and review reported no findings. Its local and remote source branches were removed after GitHub confirmed the merge. No AWS mutation or spend occurred.

- 2026-11-29: Opened documentation-only PR #90 at `fdc88ce` to reconcile PR #89's merge. Local documentation validation passed; current-head CI/review are pending. No AWS mutation or spend occurred.

- 2026-11-29: PR #88 merged as `87d5e04`; six required CI jobs passed and the review bot reported no findings. Its local and remote source branches were removed after GitHub confirmed the merge. No AWS mutation or spend occurred.

- 2026-11-29: Opened documentation-only PR #89 at `efe099a` to reconcile PR #88's merge and retain the current Phase 2 gates. Local docs/link validation passed; final-head CI and review are pending. No AWS mutation or spend.

- 2026-11-29: PR #87 merged as `e808c2d`. A read-only AWS Price List refresh confirmed the `g6.xlarge` `$0.8048/hour`, in-use public IPv4 `$0.005/hour`, gp3 `$0.08/GB-month`, and S3 Standard `$0.023/GB-month` catalog rows; DynamoDB and internet egress filters had no matching result, so prior conservative allowances remain provisional. Quota is 4.0 vCPUs and five AZ offerings were returned. No AWS resource or spend.

- 2026-11-29: Opened documentation-only PR #88 at `f6257bf` to refresh cost inputs, reconcile current status, and capture read-only evidence. Local docs/link validation passed; current-head GitHub CI and review are pending. No AWS mutation or spend.

- 2026-11-29: Opened docs-only PR #87 (`e4cf607`) to reconcile PR #86 merge status and current Phase 2 gates. No AWS operation or spend.

- 2026-11-29: PR #86 merged as `c5e4259`; all six checks passed in run `46240405266`. The three P1 teardown findings were resolved and documented. Source branch refs were removed after GitHub confirmed the merge; the isolated worktree remains. No AWS operation occurred. PR #87 records this state and the next Phase 2 gates.

- 2026-11-29: PR #85 merged as `612c650`; run `46236510098` passed all six required checks. Opened PR #86 for exact-key, version-aware bootstrap-state teardown after focused local validation. No AWS mutation or GPU spend.

- 2026-11-29: PR #84 merged as `efc71dd` after current-head CI run `46235630097` passed all six required jobs. Its pinned-provider route expression fix closes the remaining topology finding; all reviewed threads on #81, #83, and #84 were then checked and resolved. PRs #30–#84 are merged and no PR is open. Phase 2 remains static-only and the state/Budget/recipient/plan/expiry/capacity/apply gates remain. No AWS write or GPU use.
- 2026-11-26: Registered the persistent goal and began the source audit. No AWS resource was changed.
- 2026-11-26: Recorded direct audit, read-only AWS findings, dependency-audit repair, clean-room evidence, and current GPU runtime/state/cost research. PRs #30 and #31 are ready for review; checks passed at their recorded commits, and the latest PR #30 research update still requires CI. No AWS resource was changed.
- 2026-11-27: PR #30 checks completed successfully at `336c1b4`. Completed detailed request/stream/Redis failure-path review, researched an independently scheduled expiry design, and recorded a provisional full-resource cost envelope. The $25 ceiling remains a hard cap; no AWS mutation or quota request occurred.
- 2026-11-27: Phase 1 audit/research package reached its documentation gate; Phase 2 begins with static-only Terraform and expiry preparation. The preliminary estimate is not an apply authorization. No AWS mutation or quota request occurred.
- 2026-11-27: Added the repository-required DynamoDB table to the proposed independent state-lock design and cost estimate. The current rounded planning envelope is `$18.35`; PR #30 head `80ca94e` is under its existing CI watcher. No AWS mutation or quota request occurred.
- 2026-11-27: Corrected the state design after re-reading `AGENTS.md`: the existing repository bootstrap already supplies one repository-scoped bucket/table, so the GPU root reuses it with a unique state key. PR #30 commit `04cb564` passed its displayed required checks. No AWS mutation or quota request occurred.
- 2026-11-27: Researched and recorded an official-doc candidate stack for Ubuntu 24.04, NVIDIA R580.196.11/CUDA 13.0, vLLM 0.34.0, and a pinned Qwen 1.5B artifact with its published LFS SHA-256. This is compatibility research only; the model and image were not downloaded or run. The model config/tokenizer context-length mismatch is recorded for investigation. No GPU or AWS resources were created.
- 2026-11-27: Resolved two automated PR #32 findings: plan/apply now pass the same AWS profile to Terraform that preflight uses, and clean verification skips Scheduler schedule enumeration if the group is already absent. Added two fake-CLI subprocess tests. `make verify` passed Ruff, 52 tests, audit, and Compose configuration; script syntax and `git diff --check` passed. AWS request remains `CASE_OPENED`, applied quota remains zero, and no cloud resource or cost was created. PR publication and CI are pending.
- 2026-11-27: PR #36 head `b2339df` passed all four required checks in run `45938690893`. No AWS or GPU resources were used.
- 2026-11-27: PR #37 head `8d9e3dd` passed all four required jobs in run `45940787583`. The documentation records current NVIDIA package and image/model metadata but still does not claim a successful L4 run. No AWS resource or GPU was used.
- 2026-11-27: PR #37 documentation update head `1c1e922` passed all four required jobs in run `45941524263`. Added a local-only verifier for the pinned Qwen artifact on a new PR #38 branch; `make verify` passed Ruff, 66 tests, pip-audit, and Compose config. Synthetic fixture tests do not verify downloaded weights. No AWS resource, model artifact, or GPU was used.
- 2026-11-27: PR #38 opened at `0b8ff60` against PR #37. Added CLI tests proving output excludes the cache directory on both success and failure; `make verify` passed Ruff, 68 tests, pip-audit after a registry retry, and Compose config. The initial PR check run is still in progress; the two latest tests and goal-status corrections await publication. No AWS resource or model weights were downloaded.
- 2026-11-27: PR #38 follow-up `b027a18` publishes the CLI tests and updated state records. The latest workflow run `45942740229` has manifests, Python, and supply-chain passed with local-e2e pending. `make terraform-validate` and `terraform fmt -check` passed for the bootstrap, existing EKS environment, and isolated GPU EC2 root. No AWS call or mutation occurred.
- 2026-11-27: The owner supplied an AWS email reporting denial of the 4-vCPU G/VT quota request. A fresh read-only Service Quotas query still shows `CASE_OPENED`; applied quota is `0.0`. `us-east-2` and `us-west-2` also have zero applied quota, although G6 is offered in both. AWS Support `describe-cases` returned `SubscriptionRequiredException`; no case was reopened and no duplicate quota request was submitted. Prepared a sanitized, unsent appeal draft and recorded the status conflict. No AWS resources or spend.
- 2026-11-27: Opened PR #39 at `fe4a58f` against PR #38 for the quota-denial evidence and unsent appeal draft. PR #39's required checks are pending. No additional quota request or appeal was submitted.
- 2026-11-27: PR #38 head `5256060` passed all four required checks in run `45946331836`; PR #39 head `7605b0b` passed all four in run `45947503606`. Began PR #40 to pin the reviewed Canonical Ubuntu AMI and make preflight reject the wrong owner, image family, architecture, or unavailable image. `make verify`, Terraform validation, shell syntax checks, and `git diff --check` passed locally. No cloud mutation or GPU run occurred. The owner supplied the AWS denial email; no appeal was submitted.
- 2026-11-27: Opened PR #40 at `f580217` against PR #39. All four required checks passed in run `45949421928`, including local end-to-end (5m14s). No cloud mutation, GPU hours, or spend occurred. Continue the non-billable Phase 2 backlog; quota remains denied by email with the API status unreconciled.
- 2026-11-27: The owner authorized reopening the existing AWS quota case and said to use the CLI. Verified the caller account, recovered the existing case reference from the AWS email and Service Quotas record, then tried `aws support add-communication-to-case` with the prepared appeal. AWS rejected the call with `SubscriptionRequiredException`; no communication was sent. The AWS CLI has no `support reopen-case` command; the Service Quotas `create-support-case` operation only applies to `PENDING` requests, while this one is `CASE_OPENED`, so it was not called. A post-attempt read confirmed the request status and applied quota were unchanged (`CASE_OPENED`, 0 vCPUs). No duplicate request or support case was created.
- 2026-11-27: The owner reports manually submitting the prepared appeal through the existing AWS Support Center case. A fresh read-only Service Quotas check still returns `CASE_OPENED` with applied quota `0.0`; Gmail currently shows only the earlier denial and initial case acknowledgement. No AWS decision is recorded yet. No duplicate request or case was created.
- 2026-11-27: After the CLI attempt failed due to the account's Support plan, recorded the exact entitlement blocker and the documented Support Center alternative in ticket #41 preparation. No message was sent and no AWS state changed. Continue all non-billable work; do not launch until the quota is applied.
- 2026-11-27: Ran `scripts/gpu-ec2-preview-plan.sh` with the reviewed pinned AMI, `g6.xlarge`, `us-east-1c`, and a six-hour expiry. The AWS-backed local-state preview proposes 14 creates, zero changes, and zero destroys. Filtered plan JSON verified one L4 instance, IMDSv2 required, 100-GiB encrypted gp3 with delete-on-termination, no security-group ingress, and outbound TCP 80/443 only. The plan is not remote-state locked, does not check quota, and is not approved for apply. Raw plan remains ignored under `.local/`; its digest and limitations are in ticket42. No resource or spend.
- 2026-11-27: PR #41 at `e837919` passed `python`, `manifests`, `supply-chain`, and `local-e2e` in run `45976696129`. It records the failed CLI communication attempt; no support message was sent and no quota state changed.
- 2026-11-27: PR #42 head `b9f85a4` passed all four required checks in run `45977824955`. This PR #43 follow-up adds fake-command tests for both Terraform lock arguments and records the owner's manual appeal report without claiming AWS receipt. Full local `make verify` passed using the already-installed project virtual environment and locally generated CPU fixtures. Official NVIDIA driver/container, PyTorch, and vLLM documentation was rechecked to prepare the next GPU batch runbook. No AWS mutation, GPU hour, or spend occurred.
- 2026-11-27: Opened PR #43 at `d550bee` against PR #42. It contains dual-lock init argument tests and owner-reported quota appeal status; CI is pending. No AWS mutation, GPU hour, or spend occurred.
- 2026-11-27: Rechecked the key-profile account identity, zero applied quota, and exact project-tag EC2/Tagging API inventory using read-only AWS calls. Researched official NVIDIA Ubuntu driver/CUDA/Container Toolkit, PyTorch, and vLLM installation guides and drafted a ten-hour consolidated GPU batch runbook. No cloud write, GPU hour, or spend occurred.
- 2026-11-27: PR #43 head `4e62876` passed all four required checks in run `45979618437`; PR #44 head `02247c8` passed all four in run `45980633787`. Both remain open for human review; neither provisions cloud resources.
- 2026-11-27: Added a separate single-L4 Compose profile and opt-in catalog routing to the vLLM backend; the existing CPU ONNX catalog remains the default. Gateway readiness now checks the selected backend and capacity dependency. Full `make verify` passed Ruff, 76 tests, dependency audit, both Compose parses, and `git diff --check` locally. No GPU service was started and no AWS resource or spend was created.
- 2026-11-27: PR #32 head `d67ec3a` passed Python, manifests, supply-chain, and local-e2e in two identical workflows (`45928736210`, `45928742151`), triggered once by branch push and once by PR update. Restricted branch-push CI to `main` while retaining all pull-request checks; parsed the workflow YAML locally. The CI change is unpushed pending the new head update.
- 2026-11-27: PR #32 head `528b52c` passed all four required jobs in the single PR-triggered workflow `45929546262`. The two wrapper review findings are fixed with local regression coverage; the duplicate push trigger is disabled for feature branches. Quota remains open and applied quota is zero; no AWS resources or costs were created.
- 2026-11-27: PR #32 documentation/evidence head `d3cee0f` passed all four jobs in the single PR-triggered workflow `45930498661`. Updated the quota source status, one-time Scheduler quota behavior, resource-tag rationale, and current journal/backlog state. Human review remains open; AWS mutation remains prohibited.
- 2026-11-27: Added four fake-CLI fail-closed tests at local commit `7988b8f`; `make verify` passed Ruff, 56 tests, audit, and Compose configuration. Rechecked AWS inventory: expected account confirmed, no project-tagged resources/EC2 instance, state bucket returned 404, lock table was not found, and the project budget query was empty. The 4-vCPU quota case remains open and no AWS mutation occurred; the test commit and its documentation await PR publication.
- 2026-11-27: Added destroy authorization and destroy-only planning tests at local commit `ca3706b`. `make verify` passed Ruff, 60 tests, audit, and Compose configuration; all six GPU EC2 scripts passed Bash syntax checks. Tests use fake executables and do not perform a real destroy. The local commits and evidence await PR publication and CI.
- 2026-11-27: Corrected the cleanup verifier's success text so it does not claim shared state, locks, and budget resources were retained when it does not inspect them. The real read-only baseline verifier exited 0 for all scoped GPU resources; separate queries confirmed shared backend/budget resources are absent. Recorded this as pre-provision evidence, not teardown evidence.
- 2026-11-27: PR #46 prepared static GPU metrics, traces, alerts, and dashboards. PR #45 capacity-demo root cause was fixed and all four required checks passed on `31348c3` (`45990929878`). No AWS or GPU resources were used.
- 2026-11-27: Opened PR #47 for the static vLLM benchmark matrix, capped runner, and cleanup-name regression test. PR #46 and #47 required checks passed after rebasing (`45992409372`, `45993312156`). No real benchmark, AWS resource, GPU hour, or spend has occurred.
- 2026-11-27: Opened PR #48 with a deterministic seven-case LLM evaluation suite and metadata-safe report runner. Local dry-run and five focused tests passed; all five required CI jobs passed on head `71637d7` (`45997259460`). No model or AWS resource was used.
- 2026-11-27: Opened PR #49 with a bounded CUDA C++ vector-add and synchronized PyTorch matrix/transfer preparation. Local plan/tests passed; CI is pending. The workstation lacks `nvcc`, so the CUDA source is uncompiled and no GPU result is claimed.
- 2026-11-27: PR #49 code head `ce8bbba` passed all five required CI jobs in run `45998860857`. The workflow used CPU validation only; it does not compile CUDA or validate an L4. Updated the appeal record to reflect the owner's report that the existing appeal was manually submitted. No AWS resource or spend.
- 2026-11-27: PR #49 documentation head `a7afcdf` passed all five required CI jobs in run `45999972463`. Began the focused Phase 3 host-install manifest package on `codex/gpu-host-install-manifest`; no packages or AWS resources were used.
- 2026-11-27: Opened PR #50 at `1097acb`, stacked on PR #49, for the ordered Ubuntu/L4 host installation manifest. Local Markdown links and whitespace checks passed. CI is pending; no package or AWS resource was used.
- 2026-11-27: Added the 29-package hash-locked PyTorch CUDA 13.0 environment and Docker package metadata to PR #50 at `fef4951`. Run `46012380712` is in progress; four required jobs have passed and local E2E is pending. No package was installed on EC2.
- 2026-11-27: Opened PR #51 at `b205929`, stacked on PR #50, with a design for MLflow-backed sequential LLM release and rollback. Static source/link review passed; no LLM release was executed.
- 2026-11-27: PR #50 head `fef4951` passed all five required checks in run `46012380712`. Rechecked official vLLM release and installation documentation: v0.34.0 publishes a CUDA 13.0 OpenAI server image, while current GPU docs list L4 support (compute capability 7.5+), Python 3.11–3.14, and require a compatible NVIDIA driver. PR #51 run `46013204318` has four checks passed and local end-to-end still running at the time of this entry. No image, model, AWS resource, or GPU was used.
- 2026-11-27: PR #51 head `b205929` passed all five required checks, including local end-to-end, in run `46013204318`. Re-read the live `v0.34.0` image manifest; its AMD64 child digest still matches the candidate configured in `.env.example`. Recorded the release's Hugging Face Hub 2.0+ requirement and KV-cache sizing change in the host manifest and deployment notes. The digest query transferred registry metadata only; no image layers or model weights were pulled. No AWS resources or GPU hours were used.
- 2026-11-27: Found that GPU PRs #37–#51 did not include the separate, CI-tested gateway correctness stack #33–#36. Restacked #37 on #36 and rebased each child PR through #51, preserving focused PR boundaries and the individual implementation commits. Updated branches were pushed with `--force-with-lease`; no PR was merged. Fresh CI is required for the changed heads.
- 2026-11-27: Prepared the next Phase 9 package on `codex/gpu-llm-release-api` (PR #55 not yet opened). Added role-protected plan/read/approval routes, finished-run and sanitized-report checks in MLflow, model ID/revision/runtime/source/image/evaluation provenance checks, manifest persistence in a shared single-host SQLite volume, and upgrade handling for the new manifest table. The evaluator now records underlying model ID separately from its served alias. An initial pytest import error led to adding the repository root to Makefile and pytest paths; a focused assertion fixture was corrected after it first failed on an earlier revision check. Focused tests: 18 passed. Full `make verify`: Ruff passed; 128 tests passed, 2 skipped; pip-audit found no known vulnerabilities; base/GPU Compose and monitoring configs validated; benchmark/evaluation/CUDA commands were dry runs only. `git diff --check` passed. A non-root default SQLite path and explicitly documented live-champion/model-file verification gaps were addressed. No PR was merged, and no AWS resource, GPU hour, model download, or cloud spend occurred. Next: open PR #55 and monitor its CI, then implement the host-side live-state verification/controller as a separate package.
- 2026-11-27: Published PR #55 at `f16c5194c9a7c674078e21cfb7a665c65ef33076`, stacked on PR #54. It records the authenticated planning/approval API and its clear limits: the champion and model digest are caller-supplied; no live process/file verification or deployment is implemented. Initial GitHub CI is pending. No AWS or GPU operation occurred.
- 2026-11-27: PR #55 follow-up head `b94fc27` passed all five required CI jobs in run `46033196309`, including local end-to-end. The PR remains open and unmerged. No AWS or GPU operation occurred.
- 2026-11-27: PR #55 documentation head `de4c6e7` passed all five required jobs in run `46034523863`. Prepared PR #56's host-side sequential release controller: it checks active champion state, the live container image/arguments/cache volume, the full pinned model snapshot digest, and vLLM plus both loopback gateway readiness ports; it writes a private transaction journal and attempts to restore the prior model on failure. Wiring review found and fixed a mismatch between host checks and Compose ports; vLLM is mapped to loopback only. Fifteen focused tests passed; full `make verify` passed Ruff, 143 tests (2 skipped), dependency audit, Compose/monitoring validation, and benchmark/evaluation/CUDA dry runs. Relative Markdown links and `git diff --check` passed. PR #56 CI remains pending publication. No AWS resource, model/image pull, GPU hour, or cost occurred. The owner has manually submitted the existing quota appeal; AWS confirmation is still absent and applied quota remains zero. Next: publish the controller through PR #56 and run one CI clean-room cycle.
- 2026-11-27: Published draft PR #56 at `70a0227`, stacked on PR #55. All local verification is complete; the single required GitHub check workflow, including its local end-to-end clean-room job, is pending. No cloud mutation occurred.
- 2026-11-27: PR #56 initial head `ad10699` passed all five required jobs, including one fresh-runner clean-room local end-to-end cycle, in run `46039778508`. A subsequent source review caught that `tensor_parallel_size: 1.0` passed numeric equality despite the vLLM command requiring an integer. Added strict integer validation and a regression test, then reran full local validation: Ruff passed, 144 tests passed, 2 skipped, audit was clean, Compose and monitoring files validated, and GPU benchmark/evaluation/CUDA targets remained dry runs. The host runbook now explains root access for Docker through Session Manager. This material follow-up requires CI revalidation; no AWS, GPU, model download, or cost occurred.

## Latest non-billable progress (2026-11-28)

The report-learning package expands the pre-GPU report's teaching sections for AI
fundamentals, GPU/CUDA layers, request admission, vLLM KV cache, logical tenancy,
observability, and reliability; it adds a glossary and ticket72. See the execution
journal for the branch, validation, and evidence limits. This does not change the
quota or cloud authorization gates. The report remains a pre-GPU draft. The next
action is to review the docs-only PR #72, then continue other independently useful
non-billable readiness work while the existing AWS appeal is pending. Do not repeat
the designated local clean-room run.

PR #72 initial head `c01fbca` passed all six required GitHub CI jobs in run
`46123579368`; the routine PR local end-to-end job is not a second project-level
clean-room run. The PR remains open and unmerged for owner review.

- 2026-11-29: PR #100 merged as `b55afad`; all six checks passed in run `46263304085`. Read-only Price List service discovery did not expose EventBridge Scheduler among 273 returned service definitions. The `$0.01` Scheduler reserve remains provisional; no zero-cost claim is made. No AWS resource or GPU action occurred.

- 2026-11-29: PR #101 merged as `00121bb` at 12:56:24 UTC; all six checks passed. AWS’s official EventBridge pricing page lists the 14-million monthly Scheduler Free Tier and `$1` per million above it. The account’s usage of the shared allowance remains unknown; retain the `$0.01` reserve. No AWS resource or GPU action occurred.
- 2026-11-29: PR #102 merged as `eb7c446`; all six checks passed. A read-only AWS preflight accepted identity, AMI, quota, AZ offering, and the no-existing-instance guard, then stopped because the remote-state bucket was absent. Exact-name read-only queries found no bucket, lock table, or project Budget. The owner directed that non-GPU readiness be completed before a later DavDeploy GPU handoff. No AWS mutation or GPU action occurred.

- 2026-11-29: PR #103 merged as `d5571e8` at 13:23:54 UTC after all six checks passed in run `46266609652`. Read-only preflight and exact-name inventory findings are recorded; no AWS mutation occurred. The user-directed DavDeploy GPU handoff boundary is recorded. The run surfaced GitHub Actions Node.js 20 deprecation warnings, prompting PR #104 to pin current Node.js 24 action releases.

## Current session handoff — 2026-12-01

The 22:00 UTC handoff recorded two failed/inconclusive retry attempts and the diagnostic PR in progress. As of the 22:37 UTC owner-directed stop below, a third attempt has also failed at the expected-502 assertion and recovered vLLM. The full phase map and correct current state are in [`docs/gpu-lab/SESSION_HANDOFF_2026-12-01.md`](../gpu-lab/SESSION_HANDOFF_2026-12-01.md); the goal remains incomplete and paused.

The 2026-12-01 session's phase-by-phase checkpoint and estimated billing snapshot are in [`docs/gpu-lab/PROJECT_CHECKPOINT_AND_BILLING_REPORT.md`](../gpu-lab/PROJECT_CHECKPOINT_AND_BILLING_REPORT.md). This is session closeout documentation; it does not satisfy the still-open final completion criteria.

### Owner-directed stop — 2026-12-01 22:37 UTC

The user requested stopping at the current checkpoint. The latest third retry attempt is recorded in [`docs/gpu-lab/incidents/INCIDENT-GPU-RETRY-DRILL-ATTEMPT-001.md`](../gpu-lab/incidents/INCIDENT-GPU-RETRY-DRILL-ATTEMPT-001.md). The retry drill remains incomplete; the source-level gateway 503 path appears to differ from the helper's 502 assumption, and its exact live response was not retained. The full goal remains incomplete and paused, not done. See [`docs/gpu-lab/SESSION_HANDOFF_2026-12-01.md`](../gpu-lab/SESSION_HANDOFF_2026-12-01.md).
