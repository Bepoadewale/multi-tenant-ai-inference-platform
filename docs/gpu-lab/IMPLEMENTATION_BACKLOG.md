# Single-L4 GPU Lab Implementation Backlog

**Latest incident update (2026-12-01 21:37 UTC):** PR #184 and #185 merged after six passing checks each. The first live retry-helper run failed with a generic `RuntimeError`; independent recovery confirmed the expected L4, all 13 services, all readiness endpoints, and zero Redis/gateway admission state. The backend-error counter remained zero, so root cause is not established. PR #186 will add stage diagnostics and precise Compose-state verification before a bounded retry. Runtime extrapolates to 25.65/30h and `$20.65` compute-only; neither is settled billing.

**Historical incident update (2026-12-01 20:50 UTC):** PR #183 merged as `fe953f0`; subsequent bounded real-L4 CUDA allocation and model-cache tmpfs drills raised `CUDAOutOfMemoryError` and `ENOSPC`, respectively. Both disposable containers were removed; tenant inference/stream smoke and independent Redis/gateway counter checks passed; the champion and persistent cache remained intact. Only retry amplification remains among the prioritized drills. See ticket #184 and its incident reports.

**Historical execution update (2026-12-01 19:43 UTC):** PR #180's live distinct-candidate rejection acceptance criterion completed. The current recovery and runtime snapshot is at the top of this file.

**Latest recovery update (2026-12-01 20:04 UTC):** PR #181 merged as `4e79cfb` after all six required checks passed. A planned SSM reboot of the same L4 host completed: the kernel boot time advanced to 19:55:13 UTC, and the post-reboot smoke passed four signed tenant inferences plus streaming and authorization checks. Both gateways/vLLM were healthy, all 13 services ran, all 10 Redis counters and four gateway gauges returned to zero, all six Prometheus targets were up, and Grafana health was `ok`. The guest timer, EC2 expiry tag, and enabled Scheduler still agree at 2026-12-02 01:58 UTC. The SSM watcher did not capture the brief offline interval, so exact service downtime remains unmeasured. At 20:04 UTC, tracked runtime is approximately 24.10/30 hours, leaving about 5.90 hours; compute-only arithmetic is approximately `$19.40`, not settled billing. Four planned incident categories remain: invalid candidate startup, bounded GPU memory pressure, bounded cache pressure, and retry amplification.

**Latest execution update (2026-12-01 18:37 UTC):** a second sequential Qwen 7B AWQ v3 evaluation ran on the real L4. The six deterministic checks passed with no failures; the short-summary answer is awaiting human assessment. The recorded 1.5B champion was restored, authenticated inference/streaming passed across both gateways, and independent SSM verification confirmed both gateways/vLLM healthy and the champion active. MLflow run `4cb70e7caf4b4648b4a3657d805c552a` is recorded without storing the generated summary text. No model release was created. Current remaining work includes API rejection of a distinct failing candidate, independent approval and sequential promotion/rollback, telemetry joins, five failure categories, GPU clean-room, evidence export, Terraform teardown, final billing, and final educational outputs. Runtime is approximately 22.7/30 cumulative GPU hours; retain the `$40` cap and existing expiry.

**Latest execution update (2026-12-01 18:10 UTC):** PR #177 merged as `4287e1f`; all six CI checks passed in run `46710066955`. The tracked gateway failover helper passed against the live L4 and an independent post-check verified both gateways/vLLM ready and all Redis/gateway admission state at zero. The one `g6.xlarge` remains running in `us-east-1b`, SSM Online, with IMDSv2 and EC2/EventBridge expiry aligned at 2026-12-02 01:58 UTC. Approximate cumulative runtime is 22.2 hours and compute-only arithmetic `$17.9`; these are not settled billing. Continue within the existing `$40` cost cap and 30-hour runtime ceiling (approximately 7.8 hours remaining). Five failure categories remain; release governance, dashboard/trace and cost joins, GPU clean-room, evidence export, scoped Terraform teardown, independent absence checks, final billing, and final educational documents are also outstanding. No PR is open.

**Latest execution update (2026-12-01 17:08 UTC):** ticket #176 records the in-place renewal of the same L4, with zero creates/destroys and independent agreement between EC2 tag, Scheduler, and guest timer at 2026-12-02 01:58 UTC. Runtime was 21.1775 cumulative hours at 17:08:48. The 30-hour estimate is `$37.09` under the `$40` cap; 40 hours is `$47.36` and outside the cap. Remaining work and evidence gates are listed below.

**Gateway drill update (2026-12-01 18:10 UTC):** PR #177 merged as `4287e1f` after all six checks passed. Its tracked helper passed in 4.656 seconds against the live L4, and independent post-checking confirmed both gateways and vLLM ready with all admission state at zero. Five other planned incident categories remain.

**Prior repository snapshot (2026-12-01 16:40 UTC; superseded by the 17:08 update above):** PRs #173 and #174 were merged and no PRs were open. The noisy-tenant serviceability test had completed. Its AWS expiry and cost figures are historical.

**Historical PR #172 review snapshot (2026-12-01 15:40 UTC; superseded by the live result below):** head `74822f43d00791f234fb8d927d3eb59a986477fa` passed all six jobs in run `46680518866`, including clean-room. The gauge-startup review finding is fixed in source and tested (22 focused tests); the finding is fixed and the thread is resolved; obtain a fresh review. Noisy-tenant live validation remains unrun. Refresh AWS, host, expiry, runtime, and cost state before a bounded trial.

This is the ordered work plan for the single-L4 goal. Package status is tracked in the
current-state section below; older PR notes are retained as historical records. Every
package uses a focused branch and pull request. Review and required CI checks must pass
before merge; implementation pull requests must include the repository's clean-room
evidence.

**Historical execution update (2026-12-01 15:31 UTC; superseded):** PR #170 is merged, and its real
L4 cross-gateway request-concurrency test passed with one admitted research request,
one tenant-ledger rejection, and independently verified zero cleanup counters. PR #172
has passed CI and is ready for review, but automated review found that simultaneous
client starts did not prove the customer-support response overlapped the active
research request. The helper is being revised to observe research admission, require a
second research rejection while it remains active, and sample both tenant gauges while
support inference is in flight. A separate review correction also makes a missing
active-request metric fail closed. The overlap revision now also requires the support
response to complete before the long research request and observes both tenant gauges
while support is in flight. Twenty-one focused tests pass locally; revision `0b6f05f`
is pushed and all six CI jobs, including clean-room, passed in run `46675904491`. The
P2 review thread is resolved. A second review found idle tenant gauge series missing
on startup; the current local change seeds them to zero for every catalog tenant and
adds a registry scrape test. Twenty-two focused tests pass, but this follow-up has not
been pushed or CI-validated. The helper has not run on AWS. The L4 remains under its
19:40 UTC expiry and the `$40` cap / 30-hour plan; verify current
state and remaining cost before any next host operation. Remaining gates include
noisy-tenant proof, release review/approval and rollback, observability/incident
evidence, GPU clean-room, teardown, final cost reconciliation, and educational
deliverables.

**Historical readiness update (2026-11-30 18:23 UTC):** the latest PR #141 merged as
`aecc98e`. A fresh GPU Terraform root is applied in `us-east-1c`; one `g6.xlarge` is
stopped between work sessions, while its 14-resource state and support resources
remain. The manual NVIDIA driver `580.196.11` and CUDA Toolkit `13.0.3` are installed;
DKMS and `nvidia-smi` identify the L4. Compiler PATH, CUDA compute, container GPU
access, Ansible repeat, and fresh-host application checks remain. Tracked cumulative
GPU runtime is 5h 30m 56s and the compute-only estimate is `$4.44`; exact settled
project billing is unknown. The full-project ceiling remains `$25`. Next: publish the
documentation package that adds three controlled incident scenarios, then resume only
after rechecking identity, expiry, state, runtime, and total estimated cost.

**Earlier PR and validation state (2026-11-29):** PR #131 merged as `7a8fb31`; all six checks passed in run `46330674074`, and automated review found no issues on final head `55211c5`. This paragraph records the prior read-only inventory and the state before bootstrap creation; those older findings are not the current AWS state. See tickets #118–#132.

**Historical PR and validation state (2026-11-30):** PR #134 merged as `7dc5562`; all six CI jobs passed in run `46365998829`, automated review found no findings, and the source branches were deleted after GitHub confirmed the merge. At that time seven bootstrap resources were verified and the project GPU root was empty. That was a prior state; see the current-state block below for the latest GPU inventory. DavDeploy is not used. See tickets #133–#134 and the [persistent goal](../goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md).

**Historical PR state (10:25 UTC):** PR #92 merged as `95567bc` at 10:17:50
UTC; all six required checks passed in run `46251075930`. PR #93 was then open; an earlier
revision passed all six checks in run `46252350610`, while the final docs update was pending. PR #91's full backend-disabled Terraform validation passed all three roots and
12 GPU-root mocked cases. No AWS plan or mutation was performed. No cloud/GPU behavior
is proven by these checks.

**Historical PR state (2026-11-29 10:07 UTC):** PR #86 merged as `c5e4259`; all six
required checks passed and all three review threads were resolved. PR #87 merged as
`e808c2d`; all six required checks passed. PR #88 merged as `87d5e04` after all six
required checks passed and the review bot reported no findings. PR #89 merged as
`5aaf421`; its six required checks passed and review reported no findings. PR #90
merged as `9c9a7a4` after all six required checks passed in run `46244732794` and review
reported no issues. PR #91 merged as `d79c610`; six required checks passed in run
`46249906071`, and review found no issues. GitHub currently shows no open PRs. The full
backend-disabled Terraform validation now passes the bootstrap root, EKS contract, and
GPU root with all 12 mocked cases. No AWS plan or mutation was performed. No cloud/GPU
behavior is proven by these checks.

## Current state

**Historical execution update (2026-12-01 16:09 UTC):** PR #172 merged as `71964c4`; all six CI checks passed on head `c606b25` in run `46682511851`. The live L4 noisy-tenant trial passed in 12.613 seconds: one research inference returned HTTP 200, a competing request was rejected by tenant admission with HTTP 429, and customer-support returned HTTP 200 while research remained active. Independent verification found all Redis counters and gateway active gauges at zero with all 13 services healthy. One bounded logical fairness check is complete; physical isolation and sustained-load guarantees are not demonstrated. This is a historical runtime snapshot; current infrastructure status is at the top of this file.


**Historical execution reconciliation (2026-12-01 07:27 UTC):** PRs #157–#160 are
merged, all six required CI jobs passed, and the PR #159 GitHub clean-room cycle
passed. The cancellation outcome was not yet recorded at that point; later PR #163
fixed it and four live cancellations passed. PR #161 subsequently renewed the expiry.

Earlier PR #157 merged as
`1929e93` after all six checks passed. The exact project L4 `g6.xlarge` is running in
`us-east-1b`; SSM is online and its existing one-time termination schedule is enabled
for 12:50 UTC. The remote GPU Terraform state contains 14 managed resources. No local
Terraform mutation was active at the last check. Do not reuse an old saved plan. Any
extension must fit the new cap and use a no-replacement Terraform plan plus Ansible
guest-timer reconciliation.

- **Latest execution reconciliation (2026-12-01 11:19 UTC):** PR #165 merged as
  `7162f42` after all six checks passed. The host checkout/source pin match the merge.
  The 7B AWQ v3 evaluation passed six deterministic cases, zero failed, and is stored
  in current MLflow run `0fd7a88766d246f89b6afed6c3f15da6`; its subjective summary
  still requires human review. The recorded 1.5B champion was restored and the
  authenticated tenant smoke passed. A current-store 1.5B v1 evaluation then failed
  two deterministic checks; the current candidate-manifest builder rejected the
  report. Because it tested the active champion artifact, this proves the gate but
  not distinct-candidate or live release-API rejection. A bounded two-gateway live
  request then passed the shared Redis GPU-slot quota check: one research-tenant call
  was rejected at gateway 8081 and the other completed real L4 inference at 8082.
  All six Redis counters and both active-request gauges returned to zero. The
  separate tenant request-concurrency ledger remains unproven. See tickets #166/#167
  and the evidence manifest.
- **Active work:** PRs #177–#181 have merged, and the live distinct-failed-candidate API rejection and host reboot recovery are complete. PR #182 records the reboot evidence. Complete the subjective 7B v3 review, independent release approval and sequential promotion/rollback; finish observability and remaining incident gates; reproduce the GPU stack cleanly; export evidence and perform scoped teardown. The persistent goal remains active.
- **Earlier tenant validation (2026-12-01 14:26 UTC; superseded):** PR #170 proved request-admission concurrency on the live L4; PR #172 then added the three-request cross-tenant check. Its later live result is recorded in the 16:09 UTC update above and in ticket #172.
- **Latest host validation:** two Ansible runs completed with `ok=34 changed=0
  unreachable=0 failed=0 skipped=7`. This demonstrates convergence/idempotency on the
  configured host; it does not demonstrate that Ansible installed `python3.12-dev`
  from an absent state because that package was installed manually beforehand.
  A post-merge Triton vector-add check also passed against PyTorch on the L4. The
  sanitized result records a 0.066 ms median for 1,048,576 FP32 values, but this
  cache-sensitive small workload does not measure DRAM bandwidth or LLM performance.
- **Previous AWS/cost snapshot (2026-12-01 16:39 UTC; superseded):** one running L4 with a 19:40 UTC expiry, about 20.18 cumulative hours and `$16.24` compute-only estimate. The current 17:08 state and corrected estimate are at the top of this file; cost is not settled billing.
- **Previously demonstrated:** Ubuntu/NVIDIA/CUDA setup, real CUDA and PyTorch
  computation, Docker GPU access, Ansible repeat, vLLM serving, authenticated
  multi-tenant inference, direct and gateway benchmarks, deterministic evaluation,
  Redis outage/alert/recovery, and selected streaming/timeout/metrics checks. See the
  evidence manifest and goal for exact scope and limitations.
- **Remaining failure drills:** retry amplification is the only prioritized category not yet run after the bounded memory and cache failures, gateway recovery, host reboot, and invalid-model startup checks. No tracked retry helper has yet been validated live. The original Phase 10 catalogue has 29 possible scenarios; it does not require running every scenario when unsafe, redundant, or outside the cost envelope.
- **Other remaining work:** human assessment of the 7B v3 subjective case; independent release approval, sequential promotion and rollback; dashboard/trace evidence and cost telemetry join; one prioritized incident drill; GPU clean-room reproduction; evidence export; authorized teardown and independent absence checks; final reports, learning guides, 100-question interview guide, and downloadable PDF/Word outputs.
- **Next:** fix the retry drill and execute it only after review and a fresh preflight; do not treat the failed run as acceptance evidence. Consider another bounded retry-amplification run only after the failure stage is known and a fresh preflight passes; continue release approval/promotion/rollback, observability export and cost join, GPU clean-room, evidence export, scoped teardown, independent cleanup and final cost reconciliation.
  Recheck identity, state, locks, expiry, and cost before each cloud mutation.
  Reconcile the two project-tag EC2 ARNs that the Tagging API returned but direct EC2
  queries did not; do not delete or claim absence based only on one API.


**Historical note — PR #95's initial preflight state:** the Budget preflight is merged as `e66a6cf`. It rejects Budget filters,
filter expressions/parameters, and custom billing views that could omit GPU charges;
27 focused tests and the final six-job PR workflow passed. This verifies mocked
guard behavior only. At that time the project Budget was absent, so live configuration
was not verified and the bootstrap plan could not proceed without the private recipient.
The later PR #152 read-only inventory found the `$10` monthly account notification
Budget present. That inventory did not verify its recipient. A follow-up for PR #154
confirmed its 50/80/100% actual-cost notifications and one owner-matching email
subscriber per threshold without recording the private address; all three were in
`ALARM` state. The Budget remains notification-only.

**Saved-plan validator follow-up:** the bootstrap validator already had tests in
`gateway/tests/test_gpu_ec2_bootstrap_scripts.py`; a review found its numeric conversion
accepted `50.5` as `50`. PR #94 tightens the accepted Budget thresholds and adds tests for
alert, S3, lock-table, and teardown-plan boundaries. These remain local/static checks.

**Historical static follow-up (before bootstrap resources were created):** read-only AWS checks reconfirmed the 4-vCPU quota and
absence of the project state bucket, lock table, Budget, and tagged resources. The
read-only EC2 preflight previously checked only for a Budget name; PR #95 prepares a
check of the monthly USD amount, exact actual-cost alert thresholds, and one valid email
subscriber per threshold without exposing addresses.

PR #95 review also identified Budget filters that could omit GPU spending. The helper
now refuses all `CostFilters`, `FilterExpression`, `FilterParameters`, and custom
`BillingViewArn` values. Three negative fixtures cover those cases. The prior PR run
provides the single project-scoped local clean-room cycle, documented in governance
validation.

## Ordered implementation packages

### Cross-cutting package — repeatable gateway image inputs

**Status:** PR #53 adds a pinned Python base-image digest and 124-package
hash-locked runtime requirements. Local lock coverage passes; Linux amd64 image build
and CPU end-to-end validation passed in CI run `46023306230`. The Python 3.12 CUDA
learning lock and pinned vLLM image remain separate.

- [x] Pin the multi-platform official Python slim Bookworm base image by OCI index
  digest.
- [x] Generate universal runtime dependency hashes and require them during image
  installation.
- [x] Add a CI/local lock coverage check.
- [x] Confirm the Docker image builds on Linux amd64 and local CPU flows remain healthy.

**Exit gate:** CI builds the shared gateway image from the pinned base and hash-locked
Python dependencies.

**Evidence:** PR #53 run `46023306230` passed all five required jobs. The Linux amd64
image build, dependency audit, and existing CPU local end-to-end flow passed.

### Package — immutable single-L4 LLM release records

**Status:** PR #54 adds local manifest/plan digest validation, stale-input protection,
and independent-approver state in SQLite. PR #55 adds the authenticated plan and
approval API, MLflow evaluation checks, and shared single-host manifest storage; all
five checks passed on latest head `de4c6e7` in run `46034523863`. PR #56 prepares a
host-only deployment controller and has 16 focused local tests passing; updated head
`852c873` passed all five checks in `46040861818`.
Historical note: PR #55 and [PR #56](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/56)
were open at the time this package snapshot was written; both have since merged. Initial head `ad10699` passed all five required
checks in run `46039778508`, including one clean-room local end-to-end cycle. The
material tensor-parallel integer type-safety follow-up is head `852c873`; all five
required checks passed in run `46040861818`, including the one workflow clean-room cycle.

- [x] Bind full model revision, artifact digest, license, serving image/configuration,
  evaluation suite/report digests, and source commit.
- [x] Reject deterministic failures, unpinned image tags, multi-GPU configuration,
  tampered manifests/plans, stale manifests, and self-approval.
- [x] Connect plan approval and request identity to existing signed role dependencies.
- [x] Link the candidate to a finished MLflow run, sanitized report, and declared
  model/runtime/source provenance.
- [x] Implement local checks for active champion state, running container image,
  command, model-cache mount, readiness, and full model snapshot digest.
- [x] Implement the host-only sequential restart, private transaction journal, and
  simulated success/failure rollback tests.
- [x] Complete full repository validation for the controller package: `make verify`
  passes Ruff, 144 tests (2 skipped), audit, Compose/monitoring validation, and
  benchmark/evaluation/CUDA dry runs.
- [x] Complete one CI clean-room cycle on the first validated controller head.
- [x] Rerun required CI after the material tensor-parallel type-safety fix; all five
  jobs passed on head `852c873` in run `46040861818`.
- [ ] Verify active champion, model bytes, sequential restart, inference, rollback,
  and interrupted-transaction recovery on the authorized L4 host.

**Exit gate:** an authenticated independent approval binds to the exact candidate and
runtime; the host controller verifies live state and model bytes, then deploys, checks
real gateway inference, or restores the known-good model on one L4. Local fake tests
do not satisfy the live exit gate.

### Package — authenticated LLM release planning and approval API

**Status:** [PR #55](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/55)
is open; focused tests and full `make verify` pass. All five required CI jobs passed
on head `b94fc27` in run `46033196309`. No AWS or GPU operation is involved.

- [x] Require `platform.admin` to create/read plans and `release.approve` to approve.
- [x] Reject a candidate unless its finished MLflow run and sanitized report match the
  model ID/revision, source commit, declared artifact digest, immutable serving image,
  runtime configuration, evaluation suite, and deterministic gate.
- [x] Persist the plan and both manifests in a shared SQLite volume for the two gateway
  containers on one host; enable WAL and a bounded busy wait.
- [x] Keep the API unable to access Docker or restart vLLM.
- [x] Add host-side verification of current live champion and model file digests in
  the dependent host controller (PR #56). Its 16 fake-based tests and CI pass prove
  local control flow only; checking actual host state and model files remains open.
- [x] Implement sequential deployment, readiness checks, transaction recovery, and
  rollback in the dependent host controller (PR #56). Real vLLM rollout, gateway
  inference, rollback, and interrupted-host recovery remain pending L4 execution.

**Limit:** the champion and model artifact digest are still caller-supplied. This API
records and checks them against evaluation metadata; it does not prove running state or
model bytes. The SQLite volume is single-host storage, not a distributed or highly
available database.

**Evidence:** see `docs/tickets/ticket55.md` and the updated evidence manifest.

### Package 0 — Goal charter and baseline gates

**Status:** complete; PRs #30 and #31 merged.

- [x] Register the persistent objective, scope, financial boundary, acceptance gates,
  initial source audit, and open AWS blocker.
- [x] Repair local/container package resolution for the known dependency audit.
- [x] Run local install, clean bootstrap, smoke, full CPU/local demo, tests, audit,
  container build, and project-scoped cleanup.
- [x] Obtain review and merge through the PR workflow; do not push to `main` directly.

### Package 1 — Complete Phase 1 source and cost audit

**Status:** complete as a research/documentation gate; PR review is complete; no AWS mutation.

- [x] Inspect the gateway, identity, model catalog, Redis admission, CPU ONNX, vLLM
  adapter, Terraform roots, Compose, observability, model lifecycle, tests, CI, and
  historical validation records.
- [x] Record the vLLM token/stream accounting gaps and zero-quota/cost boundaries.
- [x] Review API request schemas, cancellation/error paths, Redis reservation expiry,
  tenant label cardinality, image/model pins, and existing EKS controls in source.
- [x] Research current official Docker, NVIDIA Container Toolkit, Ubuntu, DCGM,
  Prometheus, Grafana, OpenTelemetry, MLflow, Redis, model-license, and evaluation
  sources before implementation packages use them.
- [x] Prepare a provisional full resource/runtime cost model including state, expiry,
  egress, logging policy, and contingency; recheck rates and actual tax treatment
  immediately before any apply.
- [x] Finish the Phase 1 risk register, evidence manifest scheme, and independent
  shutdown/termination test design.

**Exit gate:** met for the Phase 1 design gate: audit and architecture explain what
exists, what is proposed, known failure gaps, and what the first bounded run must
validate. Exact runtime pins and refreshed cost inputs remain later apply gates. This
phase exit does not authorize payment.

### Package 2 — Isolated EC2 Terraform and expiry controls

**Status:** static Terraform and guardrail implementation is merged in PR #32 and
follow-up PRs. The owner-provided Budget recipient is configured locally, and a
non-mutating bootstrap plan validates exactly seven creates. Billable resources remain
gated by applying the remote state/Budget, current total-cost review, GPU-root exact
plan, expiry verification, and separate authorization.

- [x] Create a separate Terraform root with account, region, type, project-tag, and
  IMDSv2 guards. One `aws_instance` resource and a quota/resource preflight limit the
  first package to one GPU host.
- [x] Keep the resource set to a VPC, subnet, route/IGW, minimal security group,
  scoped IAM instance role/profile, one `g6.xlarge`, and encrypted gp3 storage.
- [x] Reuse the repository's private, versioned, encrypted S3 state bucket and
  pay-per-request DynamoDB lock table, with a unique `gpu-ec2/` state-key namespace.
  Add S3-native lock files if supported by the selected Terraform release, and test
  both locks together. Do not delete shared repository guardrails during GPU teardown
  or commit state or saved plans.
- [x] Prefer SSM with no inbound ports. Limit outbound access to TCP 80/443 for
  package/model retrieval; do not add NAT Gateway or endpoints without a demonstrated
  need and priced approval.
- [x] Add an independent EventBridge Scheduler one-time `ec2:TerminateInstances`
  call with an exact UTC deadline and instance/tag-scoped execution role; use a
  guest-side systemd shutdown timer as a second control. The schedule has no repeat
  rule and Terraform destroy removes it; the current pinned provider lacks an
  after-completion delete setting. EC2 guest shutdown must terminate; encrypted gp3
  storage must delete on termination.
- [x] Validate statically and prepare AWS-backed local-state previews: 7 bootstrap
  creates and 14 GPU-root creates. The previews are not remote-state or apply-ready
  plans. Keep plans outside Git.
- [x] Enforce the expected AWS account through the provider and fail an instance
  launch when the selected AZ does not offer the approved type.
- [x] Render and parse the cloud-init YAML; actual host behavior remains unverified.
- [x] Pin the exact Canonical Ubuntu 24.04 amd64 AMI and reject an untrusted or
  unavailable image before plan/apply; keep destroy planning independent of AMI lookup.
- [x] Refresh and inspect a pinned-AMI local-state preview. Its plan contains 14
  creates for one `g6.xlarge`; it is ignored locally and is not suitable for apply.
- [x] Generate and validate a private-local bootstrap plan with exactly seven create
  actions; record its digest without committing the plan or recipient.
- [ ] Review its exact resources and cost, then obtain separate authorization before
  applying. After backend creation, generate the final GPU-root remote-state plan and
  confirm the total cost. The quota is approved at 4.0 vCPUs, but do not apply the GPU
  plan until the $25 ceiling, exact plan, expiry, cleanup, and separate authorization
  gates are cleared.

**Exit gate:** exact plan creates one authorized L4 and only enumerated project
resources, estimated total remains below $25 with safety margin, expiry is tested,
and teardown/absence commands are ready.

### Package 3 — Manual Linux, NVIDIA, CUDA, Docker, and Ansible

**Status:** the ordered install manifest, hash-locked PyTorch environment, and Ansible
controller/host role are merged. PR #107 rechecked exact package-index availability;
all configured pins remain listed. No package signature or installation has been
verified on Ubuntu, and no GPU host has been configured.

- [x] Select and pin a candidate standard Ubuntu 24.04 x86_64 AMI, R580.196.11 host
  driver, CUDA Toolkit 13.0.3, Docker Engine 29.9.3, NVIDIA Container Toolkit 1.20.2,
  Python 3.12, standalone PyTorch 2.14.0+cu130, vLLM 0.34.0, and the pinned Qwen
  revision using official release and artifact metadata. Version-family compatibility
  is researched on paper; live kernel, signed-index, package-install, model-license,
  artifact, and runtime verification remain mandatory before or during the L4 batch.
- [x] Record ordered host/container components, candidate versions, verification
  points, stop conditions, and items deliberately kept off the host in
  `GPU_HOST_INSTALL_MANIFEST.md`.
- [x] Resolve and hash-lock the standalone PyTorch 2.14.0 CUDA 13.0 dependencies for
  CPython 3.12 / Linux x86_64; keep the install separate from the vLLM image.
- [x] Recheck exact candidate package pins in official indexes and retain checksums
  (PR #107 / ticket #107). Signed metadata, resolved dependencies, and exact kernel
  compatibility still require verification on the actual Ubuntu host.
- [x] Prepare install automation, CUDA/PyTorch/Triton experiments, bounded host
  commands, output capture, and recovery steps before paid compute; the commands are
  recorded in the host manifest, manual guide, and batch runbook.
- [ ] Manually install the driver and run `nvidia-smi`, a CUDA container, and a
  synchronized PyTorch computation on the L4.
- [x] Prepare the Ansible role, signed-repository configuration, version pins, and
  CI syntax check before the GPU session. Do not run it until the manual learning pass.
- [ ] Run the playbook twice on the approved host and verify the second run has no
  configuration changes.
- [x] Add a private MLflow tracking service to the dedicated GPU Compose profile and
  publish only sanitized evaluation metadata/reports to it. PR #52 implements the
  static/local path; the optional operator UI/API port binds only to loopback. Live
  artifact upload on the L4 remains unverified.

**Exit gate:** real GPU and container computation passes, exact versions and raw
sanitized output are retained, and a repeated Ansible run makes no unintended changes.

### Package 4 — CUDA performance laboratory

**Status:** PR #64 merged as `57ef2be`; PR #65 head `17e6a17` passed all six checks
in run `46191038500` and merged as `e56c007`. PR #66 reconciles quota, model, and
public-evidence records and is restacked on current `main`; fresh CI is pending. The
single integrated local CPU clean-room acceptance record remains in
`docs/governance/VALIDATION.md`; no additional cycle was run for these packages. No
Triton kernel has been compiled on a GPU and no real measurements exist.

- [x] Prepare bounded CPU/GPU vector and matrix operations, separate host/device
  copies, supported precision checks, and warmup/repeat controls.
- [x] Use CUDA events plus explicit synchronization for GPU timings; test the dry-run
  without importing PyTorch or touching a GPU.
- [x] Prepare an optional Triton vector-add experiment using the existing hash-locked
  Triton dependency, with a no-GPU plan, L4/host guard, result verification, runtime
  cap, and private output. Document short Nsight Systems/Compute samples, counter
  permission limits, package-availability checks, and separation from normal timings.
- [ ] Compile and execute the experiments on the real single L4.
- [ ] Record design, warm-up, repetitions, hardware/software context, raw values, and
  profiler availability before interpreting results.

**Exit gate:** measured GPU results and truthful limitations are documented; no
numbers are fabricated or inferred from CPU fixtures.

### Package 5 — Manual and containerized vLLM/Qwen serving

**Status:** statically prepared in PR #45 and research/runbook updates through PRs
#47/#50/#57. The current candidate is vLLM 0.34.0 at its reviewed image digest,
Qwen2.5-1.5B-Instruct at a pinned revision, Ubuntu 24.04 amd64, an R580 host-driver
candidate, and CUDA 13.0/13.0.3 candidates. The manual guide now uses one named model
cache volume for the first vLLM launch and later Compose service. This matrix still
requires live package/license/artifact/runtime verification before use.

- [x] Research the dated vLLM image, model revision/license, candidate CUDA/driver
  versions, model/cache workflow, and host/runtime health checks.
- [x] Prepare manual and Compose commands for download, cache, launch,
  health/readiness, inference, streaming, and teardown in the manual guide and GPU
  batch runbook. Commands are prospective, not executed.
- [x] Refresh the image digest, model license/revision, architecture, and package pins
  from official metadata (PRs #106–#107). Before loading on L4, verify downloaded
  snapshot bytes and measure memory/context fit; metadata is not runtime evidence.
- [ ] Start manually, verify real L4 inference and streaming, then reproduce with
  Docker Compose without publishing the endpoint or internal services.

**Exit gate:** actual model output is attributable to the L4 and versioned artifacts;
startup, readiness, streaming, and clean shutdown are proven.

### Package 6 — Multi-tenant GPU gateway integration

**Status:** gateway correctness and local failure-path work is merged in PRs #33–#35
and #58. The pinned live vLLM contract and GPU-backed request behavior still require
L4 execution.

- [x] Cover final streaming usage, in-band errors, gateway estimates, and local
  cancellation/error accounting (mock/local backends only).
- [x] Add shared request reservations, measured usage reconciliation, idempotent
  release, crash-expiring leases, renewal deadlines, and stale metadata cleanup; test
  Redis scripts against a local Redis 7.4 service.
- [x] Add tokenizer-based reservation and model context bounds; renew the admission
  lease during slow tokenizer preflight and release it on rejection.
- [x] Add local failure-path coverage for preflight cancellation, unavailable Redis
  admission, and bounded tokenizer HTTP timeout.
- [x] Run `make demo-gateway-cancellation` through the local flagship flow. CI run
  `46066808334` cancelled ten streams across both CPU gateway processes and verified
  each active gauge and the shared Redis lease hash returned to zero.
- [x] Rerun the Redis outage drill after the shared rollout-store fix. CI run
  `46068015904` verified both replicas return 503 while Redis is stopped, Redis
  recovers, and both gateway readiness checks pass. The original HTTP 500 and its
  investigation remain in `INCIDENT-LOCAL-REDIS-001.md` and ticket #58.
- [ ] Verify the stream/admission contract against the pinned live vLLM runtime and
  route real GPU-backed requests.
- [x] Preserve ONNX defaults and add vLLM as a separately configured single-target
  runtime in the isolated Compose profile; GPU catalog and CPU-default regression
  tests exist in PR #45.
- [x] Prepare customer-support, internal-engineering, and research catalog profiles
  with different model grants, request/token limits, and concurrency, plus signed
  identity fixtures. Ticket #58 tests application authentication; no physical GPU
  isolation is claimed.
- [ ] Demonstrate the named tenants against real vLLM through both gateway replicas,
  verify shared Redis accounting, model denials, overload, and failure cleanup on the
  approved L4 host.

**Exit gate:** real gateway-routed GPU calls, policy denials, shared state, failure
cleanup, and CPU ONNX regression all have evidence.

### Package 7 — Metrics, traces, dashboards, and alerting

**Status:** PR #46's rebased static configuration passed all five required checks in
run `45992409372`; live L4 validation remains outstanding.

- [x] Prepare pinned single-host exporters, vLLM/Gateway/Redis scrapes, Prometheus,
  Grafana, Alertmanager, profile-specific OpenTelemetry with sensitive-attribute
  deletion, and Tempo configuration. Pinned config-validator images were pulled
  locally; no profile service or GPU image was started.
- [ ] Validate exporter/device access, every metric name and unit, rule expressions,
  dashboard panels, and trace propagation against the real L4 batch.
- [ ] Set alert thresholds from measured behavior; do not publish prompts, completions,
  credentials, or raw tenant identifiers in telemetry.

**Exit gate:** live workload data and one controlled alert/trace correlation are
captured and described with units and limits.

### Package 8 — Benchmarking, FinOps, evaluation, release, and rollback

**Status:** static benchmarking, evaluation, private MLflow evidence, sequential-release
design, and the authenticated gateway benchmark are merged and CI-validated. Actual GPU
performance, live model evaluation, and release/rollback behavior remain outstanding.

The legacy `/release/v1` API continues to manage the existing ONNX canary flow. A
separate `/gpu-release/v1` API handles authenticated vLLM release planning and
independent approval, and the host-only controller implements sequential deployment,
readiness checks, and rollback. These components have static and mocked local test
coverage; they have not yet been exercised against live MLflow, a running L4 model, or
real model artifacts. The remaining release gate is an actual evaluated candidate,
approval, rejection, and verified rollback on the single L4.

- [x] Prepare the official `vllm bench serve` runner, context-bounded synthetic
  workloads, gated high concurrency, repeated aggregates, and hardware/software
  metadata capture. Static dry-run only; no inference request was sent.
- [x] Prepare an authenticated gateway benchmark that reports direct-versus-gateway
  latency, multi-tenant admission status, client-side queue wait, and bounded requests
  without logging tokens or prompt/response content. Cancellation remains covered by
  the separate gateway cancellation drill. Static and mock-transport checks only;
  actual GPU measurement is outstanding.
- [ ] Run representative workload/precision/concurrency experiments inside the
  authorized GPU runtime window; compute full request and million-token cost.
- [x] Prepare versioned synthetic tasks with deterministic quality/format gates and
  a human-review marker for subjective summarization. The runner's dry-run makes no
  network requests; no LLM has been evaluated yet.
- [x] Implement immutable candidate/champion manifests, evaluation-bound plan creation,
  independent authenticated approval, stale-plan checks, host-side sequential deploy,
  and rollback control flow with local tests.
- [ ] Demonstrate sequential candidate approval, rejection, known-good reload, and
  verified rollback against the live L4 deployment.

**Exit gate:** actual run metadata, raw data, charts, evaluation decisions, cost formula,
and rollback evidence exist and fit the budget.

### Package 9 — Controlled incident drills and recovery

**Status:** live Redis alert/recovery, DCGM scrape alert/recovery, container GPU visibility, request admission, noisy-tenant serviceability, gateway replica recovery, host reboot, and isolated invalid-model startup recovery have evidence. The live stream-cancellation helper remains incomplete despite an earlier cleanup check; see its incident report. Still planned: bounded retry amplification. Each remaining drill requires a real, recoverable execution and independent evidence; do not describe a procedure as an executed incident.

- [ ] Cover representative GPU/container/model/admission/monitoring failures without
  destructive host changes.
- [x] Exhaust one synthetic tenant's bounded quota/queue and verify another tenant
  remains serviceable and Redis accounting settles; PR #172 live result and independent
  zero-state verification are recorded in ticket #172 and the incident evidence report.
- [x] Stop one gateway container, verify the other still serves, then restore both;
  state clearly that both replicas share one host and this is not high availability.
- [x] Reboot the EC2 host through SSM and verify the GPU, application, and monitoring
  stack recover before sending a short synthetic request.
- [x] Compare host GPU visibility with a one-shot container without GPU passthrough,
  then restore the documented GPU device setting and verify a tiny CUDA check; do not
  mutate the host driver or Docker daemon for this test.
- [ ] Demonstrate storage-pressure detection using only a size-limited disposable
  filesystem or test volume; do not fill EBS or the persistent model cache.
- [ ] Exercise bounded retry behavior against a test-only slow or failing backend;
  record original request count, attempts, queue depth, and Redis reservations, then
  verify counters settle and inference recovers.
- [ ] Re-estimate and review the GPU batch duration and total cost after adding these
  scenarios. The earlier 10-hour batch breakdown did not include validated time for
  these additions; do not assume they fit within it or within the `$25` ceiling.
- [ ] Capture real logs, telemetry, detection, root-cause alternatives, recovery time,
  verification, and prevention for every drill.

**Exit gate:** reports prove real failure and independent recovery; no simulated error
is presented as an executed incident.

### Package 10 — Automation, clean-room reproduction, and teardown

**Status:** static automation and one local CPU clean-room validation are complete;
cloud/GPU recreation, evidence export, teardown, and final artifacts remain pending.

- [x] Complete static Makefile/Ansible/Compose/CI automation; ordinary PR CI does not
  launch paid AWS jobs. Final-head CI and local validators pass.
- [x] Run the one designated local CPU clean-room cycle with project-scoped commands;
  see `docs/governance/VALIDATION.md` and PR #95 run `46255752169`. This does not prove
  AWS or GPU clean-room reproduction.
- [ ] Export sanitized evidence and charts before teardown. Destroy only the authorized
  GPU root, verify provider-side absence, and retain only documented state/evidence
  with known cost.
- [ ] Complete the report, manual reproduction guide, handbook, interview guide,
  incident handbook, cost report, and searchable downloadable documents after real
  execution results are available.

**Exit gate:** clean-room recreation, immediate teardown, independent absence checks,
cost status, educational artifacts, and goal closure are complete.

## Spending and authorization gates

- The owner raised the total project AWS ceiling to $40 on 2026-12-01. The current
  30-hour planning estimate is about $37.09 including reserve; instance-only cost is
  not the project estimate, and the $40 ceiling is not an AWS hard stop.
- No GPU runs while writing, reviewing, researching, waiting for CI, or generating
  reports. Bundle all GPU-required experiments into short authorized batches.
- Keep cumulative instance runtime within the revised 30-hour planning ceiling where feasible;
  record start/stop times and estimates per batch.
- Terminate the instance and remove unnecessary supporting resources after every
  batch. Never rely on AWS Budget alerts as an enforcement mechanism.
- If refreshed project attribution or costs make the $40 ceiling uncertain, stop paid
  work, document the remaining requirements, and finish non-billable work.
- Historical snapshot: the applied quota was zero in the checked regions before the
  appeal was resolved. The current `us-east-1` result is 4.0 applied vCPUs and
  `CASE_CLOSED`; no duplicate request is needed. The quota does not bypass the
  remaining budget, backend, exact-plan, expiry, capacity, and apply gates.
- Historical initial 12-hour estimate: about `$10.68` before tax for one g6.xlarge, one public
  IPv4, 100 GiB gp3, short-lived S3 state and lock objects, one scheduler invocation,
  and 1 GiB of internet egress. A 25% tax allowance plus `$5` general reserve gives
  about `$18.35`. This is neither a provider quote nor authorization. Confirm current
  rates, the account tax profile, aggregate data-transfer usage, state retention, and
  exact plan immediately before any paid run.
