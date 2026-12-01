# GPU Lab Implementation Status

**Latest execution update (2026-12-01 22:37 UTC):** PRs #184–#188 are merged, each with six required checks passed. The GPU host is running from `c7e1564`. A third bounded retry attempt failed because its response was not the expected HTTP 502; vLLM recovered in 32.469 seconds. The actual status and request IDs were not logged. Independent read-only SSM verification then found the L4, all 13 services, three health endpoints at HTTP 200, clear Redis/gateway admission state, and research backend-error count zero. Source inspection shows the no-healthy-route path returns HTTP 503 before backend dispatch; this is a likely mismatch, not a proven live status. The owner requested stopping. No further GPU interruption or expiry change was made. At 21:59 UTC, tracked runtime was extrapolated to 26.02/30 hours and compute-only arithmetic to USD 20.94; these are estimates, not settled billing. The instance expiry remains 2026-12-02 01:58 UTC and the USD 40/30-hour boundaries remain binding. The full project is incomplete and paused; see ticket #189 and `SESSION_HANDOFF_2026-12-01.md` for the exact state.

**Latest execution update (2026-12-01 22:00 UTC):** PR #184 (`acd10f2`), #185 (`f40bbb9`), and #186 (`3e79c09`) are merged, with six checks passed on each. Two live retry-amplification attempts failed/inconclusively; the second reported a four-minute vLLM recovery-readiness timeout, while an independent check 48 seconds after its recorded completion found all 13 services healthy and admission state clear. Later authenticated smoke passed. The original request-stage error was masked. Local diagnostics now preserve the primary and recovery errors; seven focused tests pass. No third fault injection occurred. At 21:59 UTC, tracked runtime extrapolated to 26.02/30 hours and compute-only arithmetic to about USD 20.94; neither is settled billing. The USD 40 cap, 30-hour ceiling, and existing expiry remain binding. The project is incomplete; see `SESSION_HANDOFF_2026-12-01.md` for phase gates.

**Historical execution update (2026-12-01 20:50 UTC):** PR #183 merged as `fe953f0` after all six required checks passed. Two bounded real-L4 failures were then exercised: a disposable CUDA process requested 4,157 MiB with 3,901 MiB free and raised `CUDAOutOfMemoryError`; a disposable no-network container copied a 3,811 MiB cached artifact into 16 MiB `tmpfs` and raised `ENOSPC`. Both temporary containers were removed. Authenticated tenant/stream smoke passed, all 13 services and the Qwen 1.5B champion remained healthy, and an independent SSM check found zero tenant Redis leases/reservations/queues and zero gateway active/queue gauges. The source cache volume remained present; a private sanitized snapshot uses directory mode 0700 and file mode 0600. Runtime extrapolates to 24.87/30 hours, about 5.13 hours remaining; compute-only arithmetic is about `$20.02`, not settled billing. Expiry remains 2026-12-02 01:58 UTC and the $40/30-hour boundaries remain binding. Only retry amplification remains among the prioritized failure drills. Human assessment, independent release approval/promotion/rollback, observability exports, GPU clean-room, evidence export, teardown, cost reconciliation, and learning deliverables remain.

**Latest host recovery update (2026-12-01 20:04 UTC):** PR #181 merged as `4e79cfb` after all six required checks passed. The planned host reboot completed, and the post-reboot checks verified the same L4, Docker, the active expiry timer, both gateway endpoints, vLLM, all 13 Compose services, four signed tenant inferences, streaming, and clean Redis/gateway admission state. All six Prometheus targets were up; Grafana health returned `ok`. The active 1.5B champion still matches private configuration. The reboot monitor missed the short offline interval, so the precise inference interruption duration is unknown; see `INCIDENT-GPU-HOST-REBOOT-001.md`. The existing host remains under the enabled `2026-12-02T01:58:00Z` expiry. Tracked runtime is about 24.10/30 hours, with 5.90 hours left; compute-only arithmetic is about `$19.40`, not settled billing. Four planned incident categories and the broader release, observability, clean-room, teardown, billing, and learning gates remain.

**Historical execution update (2026-12-01 19:43 UTC):** the distinct 7B AWQ candidate was rejected by the live API before release-plan creation. The later host-reboot and runtime status is at the top of this file.

**Latest LLM evaluation and recovery update (2026-12-01 18:37 UTC):** the pinned Qwen 7B AWQ model was replayed sequentially on the real L4. All six deterministic v3 checks passed, none failed, and MLflow run `4cb70e7caf4b4648b4a3657d805c552a` was recorded. The subjective short-summary answer was shown directly for the required human assessment; its text was not retained. The 1.5B champion was restored through the release controller. Authenticated smoke checks passed on both gateways, including tenant inference and streaming, and a separate SSM check verified the configured/active champion and all 13 services healthy. The human assessment is pending, and no release plan or promotion was created. The one `g6.xlarge` remains under the verified `2026-12-02T01:58:00Z` expiry. Tracked GPU runtime is approximately 22.7 hours and compute-only arithmetic about `$18.25`; these are estimates, not settled billing. About 7.3 hours remain under the current 30-hour ceiling; the `$40` cap remains binding.

**Latest repository, AWS, and cost update (2026-12-01 18:10 UTC):** PR #177 merged as `4287e1f` after all six required CI jobs passed in run [46710066955](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46710066955). GitHub has no open PRs. Read-only AWS checks at 18:10 UTC found the single project `g6.xlarge` running in `us-east-1b`, SSM Online, IMDSv2 required, and both the EC2 expiry tag and enabled EventBridge Scheduler targeting that instance at `2026-12-02T01:58:00Z`. The tracked cumulative GPU runtime is approximately 22.2 hours and compute-only arithmetic about `$17.9` at `$0.8048/hour`; neither is settled billing. The existing 30-hour/$40 planning boundary remains binding; the 30-hour all-in estimate is `$37.09`, while 40 hours is estimated at `$47.36`. Approximately 7.8 hours remain under the 30-hour runtime ceiling if work uses the GPU continuously. The project remains incomplete.

**Gateway recovery acceptance update (2026-12-01 18:10 UTC):** PR #177 merged as `4287e1f`. Its tracked helper passed a real L4 run: gateway 2 became unreachable, gateway 1 served authenticated L4 inference, gateway 2 recovered and served inference, and independent verification confirmed both gateways/vLLM ready with Redis admission counters and gateway gauges at zero. All six required CI jobs passed. This closes the gateway replica incident category only; it does not demonstrate host high availability. Five other failure categories and the remaining release, observability, clean-room, teardown, cost, and learning deliverables remain.

**Historical repository, AWS, and cost update (2026-12-01 17:56 UTC; superseded by the 18:10 update above):** PR #176 merged as `67a7b80`; PR #177 was awaiting CI and merge with its tracked helper and live L4 gateway-recovery evidence. The same one `g6.xlarge` remained running in `us-east-1b`, SSM Online, with IMDSv2 required and expiry verified at `2026-12-02T01:58:00Z`. Cumulative runtime was approximately 21.98 hours and compute-only arithmetic about `$17.69`; these were estimates, not settled billing. The 30-hour all-in estimate was `$37.09` under the `$40` cap; 40 hours was `$47.36` and exceeded it. The overall project remains incomplete.

**Gateway replica drill update (2026-12-01 17:34 UTC; helper outcome recorded below):** gateway 2 was deliberately stopped; gateway 1 served authenticated L4 inference. An immediate recovery probe received a connection reset; independent recovery then waited for readiness, sent inference through gateway 2, and verified all 10 Redis counters and four gateway active gauges returned to zero. The report and sanitized evidence are in ticket #177. At this timestamp the tracked helper's live invocation was pending; it passed later, as recorded in the 17:56 and 18:10 updates. This demonstrates one container recovery on a shared host, not host high availability.

**Latest Phase 10 update (2026-12-01 17:56 UTC):** PR #177's tracked gateway failover helper passed a real L4 run at 17:55:21 UTC in 4.656 seconds. Gateway 2 became unreachable, gateway 1 served inference, and gateway 2 served inference after restart. Independent verification at 17:56:45 UTC confirmed the container health was `healthy`, both gateways/vLLM were ready, another signed inference succeeded, and all 10 Redis counters/four gateway gauges were zero. The synthetic research identity had expired during an earlier attempt; it was reissued with the unchanged keypair and mode-0600 token file. Five other incident categories remain.

**Repository and AWS update (2026-12-01 16:40 UTC):** PR #174 merged as `da29a2d` after all six required CI jobs passed in run [46691779368](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46691779368). No PRs are open. Read-only AWS inventory at 16:39 verified one tagged `g6.xlarge` running in `us-east-1b`, expiry `19:40 UTC`, and 4.0 G/VT quota. No mutation occurred. The project remains active and incomplete; the last cost arithmetic is the dated 16:09 estimate, not settled billing. See the phase table and next actions below.

**Live noisy-tenant result (2026-12-01 16:09 UTC):** PR #172 merged as `71964c4` after all six checks passed in run [46682511851](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46682511851). The real L4 trial returned one research HTTP 200 (655 tokens), one request-admission HTTP 429 (`tenant queue wait exceeded`), and a customer-support HTTP 200 (77 tokens) through the other gateway while research remained active. An independent SSM check confirmed all 10 Redis counters and four gateway active gauges at zero, all 13 Compose services healthy, and the merged source pin in place. At 16:09, one `g6.xlarge` remained running in `us-east-1b`, SSM was Online, and expiry remained 19:40 UTC. Tracked runtime is approximately 20.18h; compute-only arithmetic is about $16.24, not settled billing. Cost Explorer returned no December project-tag row; the $40 cap and 30-hour/$37.09 planning estimate remain binding.

**Historical pre-live CI result (2026-12-01 15:40 UTC; superseded by the live result above):** PR #172 head `74822f43d00791f234fb8d927d3eb59a986477fa` passed all six required CI jobs in run `46680518866`, including the fresh-runner local CPU clean-room job. The latest fix initialized all configured tenant active/queue gauge series at zero when each gateway starts; the focused tenant suite passed 22 tests and Ruff/format checks passed. At that time the fresh review and AWS noisy-tenant test were still pending. Both were subsequently completed before PR #172 was merged. The L4 expiry remained 19:40 UTC, with the $40 cap and 30-hour cost plan binding.

**Latest update (2026-12-01 14:41 UTC):** PR #172 is ready for review and adds a
finite noisy-tenant and second-tenant service check. Initial head `72c4a08` passed all
six required GitHub Actions jobs in run `46666467346`, including the fresh-runner
local CPU clean-room sequence. After that record was added, current head `8b5fe9b`
also passed all six jobs in run `46668274457`, including a second clean-room cycle;
both are recorded in the governance validation ledger and evidence manifest.
Fifteen focused tests, Ruff, shell syntax, 165-file Markdown link validation, and
whitespace checks passed locally. The full local suite passed 357 tests with 2
skips; local dependency audit could not run because the preserved Python 3.14 `.venv`
lacks `pip_audit`, while the fresh-runner supply-chain job passed. The live AWS
noisy-tenant test remains unrun. Last verified L4 snapshot remains 13:48 UTC; refresh
AWS/host/token/expiry/cost state before any live action. The $40 cap, 30-hour planning
limit, and 19:40 UTC expiry are unchanged.

**Code-review correction (2026-12-01 14:50 UTC):** source review caught a missing
gateway active-request metric being treated as zero. The helper now fails closed; two
new tests cover missing metrics versus an observed zero, bringing the focused tenant
suite to 17 passing tests. The fix was pushed as `47a0a69`; its six checks, including
clean-room, passed in `46672463185`. A second automated review found the earlier
simultaneous client start did not prove support was served while research remained
active. The current local overlap revision waits for research activity, samples both
tenant gauges while support inference is in flight, and requires support to finish
before research. Twenty-one focused tests pass;
this revision is not yet pushed or CI-validated. No live AWS test or infrastructure
change occurred.

**Review follow-up (2026-12-01 15:08 UTC):** Codex review found the prior simultaneous
client start did not prove support inference completed while research remained active.
The current local revision sequences those requests, observes both tenant gauges
overlap during the support call, and requires the support response to complete first.
The focused tenant suite passes 21 tests with Ruff/format clean. This revision has not
been pushed or CI-validated; no live AWS test occurred.

**PR #172 follow-up (2026-12-01 15:17 UTC):** the temporal-overlap change is pushed
as `0b6f05f529db0d928376b5345ca930d0c3bd904c`; all six required jobs passed in run
`46675904491`, including a fresh-runner local CPU clean-room cycle recorded in the
governance validation file and evidence manifest. The P2 review thread is resolved.
Twenty-one focused tests, Ruff, and documentation checks pass. No AWS noisy-tenant
test has run. The last cloud preflight remains 13:48 UTC; refresh it before any host
operation.

**Second review correction (2026-12-01 15:31 UTC):** review found that known tenant
gauge series are lazily created and may be missing on an idle gateway. The gateway now
initializes active-request and queue-depth gauges to zero for each catalog tenant at
startup, with a registry scrape test. The focused suite passes 22 tests; Ruff and
format checks pass. This change is local and awaits push/current-head CI. No AWS test
or infrastructure change occurred.

**Owner update (2026-12-01 11:39 UTC):** PR #166 merged at 10:51 and PR #167 merged
at 11:37 as `6bf6383`; all six required checks passed on #167. #167 demonstrated a
real L4 inference through gateway 8082 and a shared Redis GPU-slot capacity rejection
through gateway 8081, with all six Redis counters and both gateway gauges returning
to zero. It does not prove the separate request-concurrency ledger. A read-only AWS
reconciliation at 11:39 found one running `g6.xlarge` in `us-east-1b`, SSM Online,
and the existing 19:40 UTC expiry unchanged. Tracked cumulative runtime is about
15h42m; compute-only arithmetic is about `$12.63`, not settled billing. The `$40` cap
and 30-hour estimate of `$37.09` remain binding; 40 hours estimates about `$49.45`.
No expiry extension was applied. Ticket #168 adds a bounded container-only GPU
visibility helper and nine focused passing tests; its PR and live host run are still
pending, so no failure or recovery result is claimed.

**Latest update (2026-12-01 12:49 UTC):** PR #168 merged as `6f2965c` after all six
checks passed on final head `e5a6d44`; its clean-room run and exact commands are
recorded in `docs/governance/VALIDATION.md`. A real L4 container visibility drill
passed: the isolated no-GPU control exited 6 with a recognized no-device diagnostic;
`--gpus all` exposed exactly one L4. Both temporary containers were removed, serving
Compose state was unchanged, and the host source was restored to `7162f42`. An
independent SSM post-check found all 13 containers still running with gateway, vLLM,
Redis, and MLflow health checks passing. See the incident report and evidence
manifest. Read-only AWS reconciliation at 12:46 found the single L4 running, SSM
Online, and the matching expiry at 19:40 UTC. Tracked cumulative runtime at 12:49 is
about 16h51m; compute-only arithmetic is about `$13.56`, not settled billing. The
`$40` cap and 30-hour estimate of `$37.09` remain binding. The 40-hour estimate remains
about `$49.45`; no extension or infrastructure mutation occurred.

**Repository follow-up (2026-12-01 13:05 UTC):** while preparing the remaining
request-concurrency proof, source review found the existing helper could accept a GPU
slot rejection instead of the separate Redis request ledger. No live concurrency
result had been claimed. Ticket #170 moves request admission before GPU capacity,
ensures a capacity failure releases the request reservation, and requires the helper
to identify the request-admission layer. Seventeen focused tests and the full Python
suite (352 passed, 2 skipped) passed; local dependency auditing could not run because
the existing Python 3.14 environment lacks `pip_audit`. CI will validate the Python
3.12 installation path. The live concurrency drill remains outstanding.

**Live tenant-concurrency result (2026-12-01 13:48 UTC):** PR #170 merged as
`3bad66f` after all six required CI jobs passed and the clean-room record was added.
The host ran the merged gateway code on its single L4. In a bounded concurrent trial,
one signed `research` request completed through vLLM with HTTP 200 and 294 total
tokens; the other was rejected by the separate Redis-backed `tenant_request_admission`
layer with `tenant queue wait exceeded` (HTTP 429). The helper and independent SSM
post-check confirmed all request and GPU-capacity Redis counters and both gateway
active gauges returned to zero. Both gateways and vLLM stayed ready; the host checkout
is clean at `3bad66f`. Evidence and deployment troubleshooting are linked from ticket
#170 and the manifest. This is one shared-host test and does not establish sustained
capacity, physical GPU isolation, or production reliability. The noisy-tenant gate
remains open.

**Renewal evidence:** plan SHA-256
`441b5543e382bb0b1e29e1b216057e9dfb76e373663d0a61eabb4a0674b78112`; monitored
apply run `20261201T081228Z-gpu-expiry-renewal-apply` succeeded. The host checkout was
fast-forwarded to merged `d81fb8b` through SSM before the Ansible run. A first attempt
to invoke the host-only Make target on the Mac stopped at the IMDS identity guard, as
expected, without changing the host; the corrected SSM invocation verified the L4
and set the guest timer successfully. See ticket #161, the execution journal, and the
sanitized evidence manifest entry.

**Historical GPU batch (2026-12-01 06:08 UTC):** PR #157 merged as `1929e93`, and all six
merge-commit CI checks passed. AWS read-only checks confirm one running
`g6.xlarge`, SSM Online, 14 resources in remote GPU state, and an enabled project
Scheduler termination at `2026-12-01T12:50:00Z`. IMDSv2 is required, the encrypted
100-GiB gp3 disk is attached, and the security group has no inbound rules. The Ubuntu
24.04 host passed pinned NVIDIA driver `580.196.11`, CUDA Toolkit 13.0.3,
Docker/NVIDIA Container Toolkit, PyTorch `2.14.0+cu130`, CUDA-container, and initial
Ansible idempotency checks. Manual vLLM 0.34.0 and Qwen 1.5B completion/streaming passed;
the full Compose stack served three signed tenants through both gateways. The v3
deterministic evaluation passed six checks with no failures; one subjective case still
needs owner review. Prometheus had six live targets. Four live streams were cancelled
and released both gateway gauges and Redis leases. A one-second gateway backend timeout
returned HTTP 502 in 1.071 seconds and released its gauge and Redis lease. A 75-second
DCGM scrape interruption fired `DCGMExporterUnavailable` and recovered. A second vLLM
startup failed to allocate KV-cache blocks while the original service stayed healthy
and served a later request. Triton first failed because `python3.12-dev` was missing;
after a manual install, a real vector-add passed exact PyTorch comparison with ten
synchronized CUDA-event samples. The initial champion passed live manifest/runtime/
artifact checks and a signed follow-up inference returned HTTP 200. The first strict helper run failed on Prometheus label ordering; PR #159 fixed that parser and passed seven focused tests plus all six CI jobs including clean-room. A later live helper run failed because neither success nor cancelled outcome changed (`2.0` and `3.0` before and after on gateway-1). After PR #160 merged, the live helper was repeated but again returned a generic runtime error; the available post-check showed no counter delta. Both gateway active gauges and the shared Redis lease were zero, but a successful post-cancellation inference was not established. A focused cancellation accounting fix and another live run remain open. After #157 merged, two Ansible runs both reported `changed=0`, with no
failures or unreachable hosts; the Python development headers were already present
from the earlier manual repair, so the runs do not prove the absent-to-installed
transition. The merged Triton wrapper then passed exact PyTorch comparison and recorded
verified host and source metadata; its 0.066 ms median and cache-sensitive
177.5568 GiB/s effective rate are a separate small sample, not a performance trend.
Cumulative L4 use is about 10h10m; compute-only arithmetic is about `$8.18`, not settled project billing. At that historical snapshot the $25 cap remained binding under the 20-hour target;
the conservative 20-hour estimate is $26.82 and settled billing is unavailable.

The first Ansible check-mode attempt failed when it tried to install a CUDA keyring
that check mode had not downloaded. The failure is recorded and a source fix now skips
vendor-package and GPU verification tasks in check mode, explaining this limitation.
The first `make gpu-ec2-configure` attempt also showed the minimal Ubuntu image lacked
`make`; the direct pinned Ansible command succeeded and installed `build-essential`,
so the guarded Make target is now available for later runs. Local Ansible validation
could not run because Ansible is not installed on the Mac; the playbook was run on the
actual EC2 host.

**Initial AWS apply failure (2026-12-01 00:21 UTC; latest retry started 01:58 UTC):** the authorized Terraform apply failed
after 25 launch attempts because `g6.xlarge` capacity was unavailable in `us-east-1a`.
AWS recommended checking `1b`, `1c`, `1d`, or `1f`; current read-only offering checks
confirmed those four zones list the instance type. The apply created 11 project-scoped
resources, but no EC2 instance, EBS volume, or expiry schedule. The remote state is
partial, not empty. Successful tracked GPU runtime remains 6h 00m 38s before the latest
retry. PR #155 merged with strict validation for AZ-bound subnet/route replacement and
expiry-tag-only updates on retained resources. Review found the expiry edge case; the fix passes
38 focused tests, Ruff, documentation validation, and both actual saved-plan summaries.
All six current-head CI jobs pass, including the full clean-room `local-e2e` cycle on a
fresh Ubuntu runner. This supplies the clean-room evidence required by the review rule.
A separate macOS attempt failed during Docker image extraction with host disk space
reaching 116 MiB; generated files remain only in the isolated temporary checkout
pending cleanup authorization. The current retry apply is recorded below. The
`$25` spending ceiling and 20-hour cumulative runtime target remain binding.

**Current execution (2026-12-01 01:58 UTC):** PR #155 merged as `c32b446` after all
six checks passed and review threads were resolved. A fresh exact-plan apply is running
as `20261201T0155Z-gpu-capacity-retry` in `us-east-1b`. The reviewed plan is 5 creates,
8 expiry-tag-only in-place updates, and 2 scoped AZ subnet/association replacements;
the private run record holds its digest and log path. Pre-apply remote state had 11
managed resources and no EC2 instance or expiry schedule. Do not claim launch success
until the existing monitor terminates and AWS inventory confirms it.

**Historical status snapshot (2026-11-30 23:05 UTC; superseded by the latest execution below).** PR #152 merged as `f55a4fd`; PR #153 merged as `d362602` after all six CI jobs passed in run `46529632371`; their review summaries found no issues and their source branches were removed. PR #154 is open with a revised 11-hour cost scenario; local validation passed and PR checks are pending. The 20-hour cumulative runtime target and `$25` project ceiling are unchanged. The conservative 20-hour estimate is `$26.82`; the revised 11-hour additional-work case models `$23.7489` total, 17h 00m 38s cumulative, and `$1.2511` headroom. The extra incident allowance and execution time are unvalidated; no GPU is running. Tracked L4 use remains 6h 00m 38s across four lifecycles, with `$4.84` compute-only arithmetic and no settled project bill. November Cost Explorer marks the account-wide estimate as about `$25.02` and the project-tag estimate as `$0.9426`; both are estimated, and the project tag does not reconcile with tracked GPU compute. The remote GPU state has zero managed resources, the expiry group is absent, and no active/stopped project instance is returned in `us-east-1`. The Tagging API still lists two EC2 instance ARNs not returned by EC2 `DescribeInstances` or `DescribeTags`; a follow-up direct EC2 lookup returned empty instance lists for both. The root cause remains unknown. The state bucket, active lock table, and `$10` account notification Budget are retained. Eleven GPU-backed incident scenarios remain planned, including the three added by PR #150; their 1-hour additional planning allowance is not validated.

**Current deployment implementation:** `make gpu-ec2-configure` and `make gpu-ec2-deploy` invoke `scripts/gpu-ec2-host-action.sh`. After the earlier Compose correction (`f061acd`), the fresh L4 host successfully ran the full profile, including vLLM, MLflow, Redis, two gateways, DCGM Exporter, Node Exporter, Prometheus, Grafana, Alertmanager, OpenTelemetry Collector, and Tempo. The benchmark exposed a separate image portability bug in the runtime-version probe (`python` versus `python3`); commit `e3e348c` fixes it and adds a regression test. See the [GPU batch runbook](GPU_BATCH_RUNBOOK.md), [Ansible host guide](../../infrastructure/ansible/README.md), and [single-GPU profile](../../deployments/single-gpu/README.md).

**Budget preflight (2026-11-30 23:02 UTC):** read-only CLI calls verified the retained `$10` account notification Budget has no filters or billing view, actual-cost notifications at 50%, 80%, and 100%, and one owner-matching email subscriber per threshold. The address was not printed or recorded. All three notifications were in `ALARM` state; this is not a hard spending stop.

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
| 2. Single-L4 EC2 Terraform | One approved instance running; expiry renewed without replacement | The root has 14 managed resources and two data-source entries in state. A reviewed plan updated expiry metadata and Scheduler in place (0 creates, 11 updates, 0 deletes). EC2 and SSM remained healthy; Scheduler and guest timer independently report 2026-12-02 01:58 UTC after ticket #176. Final teardown and independent absence checks remain. Shared state bucket, lock table, and Budget are retained. |
| 3. Ubuntu/NVIDIA/CUDA/Ansible | Manual install, GPU checks, and post-merge Ansible convergence/idempotency passed; the package-install transition was not observed | Ubuntu 24.04 host identified the L4; driver 580.196.11 and CUDA Toolkit 13.0.3 (`nvcc` 13.0.88) worked. A digest-pinned CUDA container ran `nvidia-smi`; CUDA vector addition and hash-locked PyTorch 2.14.0+cu130 matrix multiplication passed. Two post-merge Ansible runs reported `changed=0`; `python3.12-dev` had already been installed manually, so the role's behavior from absent state remains unobserved. The merged Triton wrapper passed with complete host/source metadata. |
| 4. CUDA performance lab | CUDA and Triton computation measured; Nsight Systems capture completed; Nsight Compute remains unavailable | Corrected BF16 and FP16 numerical gates passed for matrix sizes 256, 512, and 1024. CPU, CUDA kernel, H2D, and D2H medians were captured. Triton vector add passed exact PyTorch comparison with ten synchronized CUDA-event samples. A separate Nsight Systems profile captured 25 CUDA C++ kernel launches, API summaries, and transfers on the L4; raw reports remain private outside Git. Both vector-add effective byte rates are cache-sensitive, not physical DRAM bandwidth. |
| 5. vLLM and Qwen serving | Manual and Compose inference passed | Pinned Qwen revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` and artifact digest were verified. vLLM 0.34.0 passed health, model listing, real completion, and stream checks; the Compose vLLM service and both gateways became ready on the L4. |
| 6. Multi-tenant GPU gateway | Authenticated L4 inference, authorization, cancellation accounting, shared GPU-slot quota, request-concurrency admission, and bounded noisy-tenant serviceability passed | Three signed tenants completed real inference through both replicas; invalid identity, model denial, spoofing protection, Redis fail-closed behavior, cancellation accounting, shared GPU slots, and request admission were exercised. PR #172 then demonstrated research HTTP 200 plus tenant-ledger HTTP 429 while customer-support returned HTTP 200 through vLLM before research completed. All 10 Redis counters and four gateway gauges returned to zero under independent verification. This remains one bounded single-host test, not physical isolation or sustained-load proof. |
| 7. GPU/AI observability | Live metrics, Redis alert, and DCGM scrape alert/recovery passed; dashboards/traces remain | Prometheus had six healthy targets and live DCGM, vLLM, and tenant-labeled gateway series. The Redis outage triggered `RedisTargetUnavailable`. Pausing DCGM Exporter for 75 seconds triggered `DCGMExporterUnavailable`; resuming restored its target to `up=1`. Dashboard screenshot/export, trace export/correlation, and external Alertmanager delivery remain. |
| 8. Benchmarks and FinOps | Direct and gateway benchmarks executed; cost/telemetry analysis remains | The official vLLM runner completed 33 included runs (3,300 successful requests), replacing one terminal-affected run in isolation. The authenticated gateway comparison completed with 18 concurrent requests, 6 successful and 12 rejected by logical admission. Sanitized aggregates and chart are in `benchmark-results/`; benchmark-window cost per token is documented in PR #146; settled billing and a sanitized time-aligned GPU telemetry join remain unavailable. |
| 9. Evaluation and releases | 1.5B champion verified; 7B AWQ v3 deterministic gate passed and restored; distinct failed 7B candidate rejected through the live API; human review and release lifecycle remain | MLflow run `b51819ee46d24fc1b72160341bac0799` for the pinned 7B AWQ v1 candidate failed one deterministic check. The live authenticated API returned HTTP 422 before plan creation; independent SQLite read found zero plans. The 1.5B champion and all 13 services were independently verified after restore. The separate 7B v3 short-summary case still needs human assessment. Still required: independent approval, sequential promotion, verified rollback, and human assessment. See ticket #181 and the evidence manifest. |
| 10. Incidents and recovery | Redis/DCGM recovery, cancellation checks, memory pressure, cache pressure, tenant admission, gateway/host recovery, and invalid-model startup failures observed; retry amplification remains open after three failed/inconclusive helper attempts | Isolated CUDA allocation and tmpfs exhaustion produced real errors on the L4 host without changing the champion or persistent cache. Independent checks confirmed all 13 services healthy and tenant counters/gauges clear. The planned reboot recovered the L4 and services; exact reboot downtime is unknown. Three retry-amplification attempts failed/inconclusively; the third reached the gateway-attempt assertion, found a response other than the expected 502, and restored vLLM in 32.469 seconds. Independent checks confirmed the full stack healthy and admission state clear. Source inspection indicates the no-healthy-route path is HTTP 503 before backend dispatch, but the live status was not logged. See the incident report and session handoff. These bounded drills do not establish production reliability. See ticket #184 and the evidence manifest. |
| 11. Automation and CI | Terraform, Ansible, and Compose host paths used successfully; clean-room proof pending | Terraform applied the reviewed migration; Ansible configured the host idempotently; guarded deployment started the full Compose stack. Static/CI and local validations continue; final repeatable automation and teardown evidence remain. Paid cloud steps are excluded from ordinary PR CI. |
| 12. Clean-room and teardown | Not complete; current GPU root remains active under expiry | The present 14-resource GPU root is running for the consolidated lab batch. It must be destroyed after evidence export and before the authorized expiry; independent resource-absence verification and one complete clean-room reproduction are still required. Final cost reconciliation and PDF/Word reports also remain. |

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
- GPU instance-hours used: **6h 00m 38s tracked cumulative runtime** across four L4 instance lifecycles. Compute-only estimate: about `$4.84` at `$0.8048/hour`; billing granularity and non-compute costs may differ.
- AWS resources created by this goal: seven bootstrap resources (state bucket and
  controls, lock table, and notification Budget). Their state is in encrypted S3 at
  `bootstrap/us-east-1/terraform.tfstate`; see ticket #134 for verification evidence.
- The current GPU root was destroyed after the fresh-host run. Its 14 resources were
  independently checked absent and the remote GPU-root state is empty. No GPU host,
  EBS volume, or GPU-root network/IAM resource should remain. A stale Tagging API index
  still returns two EC2 instance ARNs that EC2's instance and tag queries do not find;
  PR #152 records this unresolved inventory discrepancy. Shared state storage,
  Terraform locking, and the account notification Budget are retained outside the GPU
  root.
- On-Demand G/VT applied quota: **4.0 vCPUs**. `g6.xlarge` is listed in five
  `us-east-1` zones. Neither quota nor offering guarantees available host capacity.
- The `$10` notification Budget is account-wide and alert-only. Its notices fired
  because the account's estimated total had already crossed the thresholds. The
  project `$25` ceiling is controlled by scope review, runtime limits, and teardown;
  AWS Budget alerts do not stop spend.
- Cost Explorer remains estimated. The latest month-to-date query returns an estimated
  account-wide total a little over `$25`, while the project-tag result is under `$1` and
  incomplete versus the `$4.84` compute estimate. Do not treat either as the settled
  GPU-project bill. Exact account details remain private.
- 2026-11-30 Price List refresh: shared Linux `g6.xlarge` **$0.8048/hour**, in-use
  public IPv4 **$0.005/hour**, gp3 **$0.08/GB-month**. S3, DynamoDB, Scheduler and
  egress terms match the existing estimate; the exact plan and account-level tax remain
  to be checked. See `COST_REPORT.md`.
- Credentials, account identifiers, private contact details, raw state and saved plans
  are not recorded in public documentation.

**GPU batch runbook:** [GPU batch runbook](GPU_BATCH_RUNBOOK.md) groups preflight,
manual driver/CUDA/container/PyTorch setup, vLLM, tenant validation, telemetry,
benchmark/evaluation, evidence export, and teardown. On the previously terminated host,
manual GPU setup, Ansible idempotency, Compose deployment, real tenant inference, and basic
metrics have passed. The direct vLLM matrix and gateway comparison are complete.
Initial 1.5B and 7B v1 evaluations and 1.5B v2 rejected candidates. The 1.5B v3
deterministic gate passed, and a current-source 7B AWQ v3 evaluation passed six
deterministic checks with zero failures; its subjective summary still needs human
review. The current 7B report is in MLflow and sanitized evidence is indexed. No plan
has been created and the active 1.5B champion was restored and smoke-tested.
Evaluation/release recovery,
controlled incident drills, full dashboard/alert/trace checks, and evidence export remain.
The Compose profile uses one vLLM service,
two loopback-only gateways, and shared Redis; it is one host and does not provide high
availability or physical tenant isolation.

## Current Next Actions

1. Complete human review of the 7B v3 subjective case, then independently approve and demonstrate sequential release and verified rollback. The distinct failing-candidate live API rejection is complete and recorded in ticket #181.
2. Run remaining dashboard/trace and four incident recovery gates within the live expiry and current 30-hour/$40 planning allowance. A 40-hour runtime estimate is $47.36 and exceeds the approved $40 project ceiling; do not extend runtime under the current authorization.
3. Export sanitized evidence and actual benchmark/incident outputs. Reconcile current cost estimates without treating the Budget alert as a hard stop.
4. After evidence is complete, use the exact scoped Terraform destroy workflow and independently verify project-resource absence. Then finish the handbook, reproduction guide, interview guide, final report, and downloadable documents; keep the goal active until all required criteria have evidence.

Earlier failed capacity attempts and their recoveries remain documented in the
execution journal. The current deployment is a separate, verified `us-east-1b` L4
root with an active 2026-12-02 01:58 UTC expiry; do not use old plans or IDs for another change.

**Session handoff (2026-12-01 22:00 UTC):** the second bounded retry-amplification attempt remains failed/inconclusive. It reported a four-minute `restore-vllm` readiness timeout; an independent check 48 seconds after the recorded SSM completion found vLLM, both gateways, all 13 services, the L4 baseline, and clean tenant admission state healthy. Later authenticated smoke passed tenant inference, streaming, spoofing protection, invalid identity, and unauthorized-model checks. The original attempt-stage error was masked when recovery failed. A local diagnostic fix now preserves both errors and adds recovery duration/container state; seven focused tests passed. No third fault injection was run. See ticket #187 and `SESSION_HANDOFF_2026-12-01.md`. At 21:59 UTC, tracked runtime extrapolates to 26.02/30 hours and compute-only cost to USD 20.94; not settled billing. The USD 40 cap, 30-hour ceiling, and existing expiry remain binding. The project is incomplete.


**Owner stop request (2026-12-01 22:37 UTC):** implementation is paused at the documented checkpoint. The full goal remains incomplete. Resume only on explicit owner instruction.
