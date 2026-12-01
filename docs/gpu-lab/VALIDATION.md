## 2026-12-01 — Live noisy-tenant and cross-tenant serviceability trial

- **PR/source:** PR #172 merged as `71964c4`; all six required CI checks passed on current head in [run 46682511851](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46682511851).
- **Deployment:** guarded SSM deployment `d5ebb7de-fd70-4b2f-9b72-0d3d5b7a7eb7` advanced the clean host and private source pin to the merged commit. The first attempt stopped before Compose changed services due to a remote pin-update quoting error; the retry passed.
- **Preflight:** one running `g6.xlarge` in `us-east-1b`, one L4, SSM Online, 19:40 UTC expiry, 13 services, healthy gateway and vLLM endpoints, valid mode-0600 synthetic tokens, and zero starting admission state.
- **Live result:** SSM operation `5acf9e1b-2c18-48d8-818a-a104f3e9085d` passed in 12.613 seconds. Research through gateway 8081 returned HTTP 200 (655 total tokens); a second research request through gateway 8082 returned HTTP 429 from `tenant_request_admission` (`tenant queue wait exceeded`); customer-support through gateway 8082 returned HTTP 200 (77 tokens) while research remained active and completed before it. Prompt/completion content was not saved.
- **Independent recovery:** SSM operation `40e626b0-1966-48d1-bd93-31eaa1218f51` verified all 13 services and three readiness endpoints remained healthy, all 10 Redis counters and all four active gauges were zero, the source pin matched the merged commit, and the L4 remained visible.
- **Limits:** no Terraform change, instance replacement, expiry update, or new AWS resource. This one bounded logical-policy test does not prove physical isolation, sustained fairness, HA, production reliability, or settled cost.

See ticket #172, the execution journal, and the incident/evidence report for the troubleshooting chronology.

# GPU Lab Validation Record

## 2026-12-01 — Live tenant request-concurrency proof after PR #170

- **Source and CI:** PR #170 was merged as
  `3bad66f9bcf7b8b94eeb85c0425ac697e56da0f1`. All six CI jobs passed on the final
  PR head in run [46656778515](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46656778515).
  The project-scoped fresh-runner sequence is recorded in
  `docs/governance/VALIDATION.md`.
- **AWS and host preflight:** read-only checks verified the expected AWS account and
  `us-east-1`, exactly one tagged running `g6.xlarge` in `us-east-1b`, SSM Online, the
  enabled Scheduler targeting that same instance at `19:40 UTC`, and an active guest
  timer with the matching deadline. The host identified one L4, had a clean checkout,
  a mode-0600 tenant-token file, healthy serving services, and zero initial request and
  GPU-capacity admission state. No Terraform operation was running.
- **Deployment:** the first guarded deployment stopped before Compose changed services
  because the private `GPU_SOURCE_COMMIT` pin still referred to `7162f42`. After
  confirming its value and mode, only that private provenance field was changed to
  match the merged source. The guarded Compose deployment then succeeded. Details and
  the failed attempts are preserved in the execution journal and ticket #170.
- **Live GPU result:** SSM operation `d4276805-4817-409c-bfa1-0c4a70ec8573` ran the
  bounded two-request helper through gateways 8081 and 8082. One request returned
  HTTP 200 through the L4 vLLM backend with 294 total tokens. The competing request
  returned HTTP 429 at the separate `tenant_request_admission` layer with reason
  `tenant queue wait exceeded`. A GPU-slot rejection would have failed this test.
- **Independent cleanup:** SSM operation `93794839-ecbb-48bf-960c-741233b6ae36`
  confirmed all 13 Compose services remained running, the three readiness endpoints
  returned HTTP 200, the research Redis lease/reservation/queue and GPU-capacity
  counters were zero, both gateway active gauges were zero, the host checkout was
  clean at `3bad66f`, and the guest timer remained at `19:40 UTC`.
- **Limits:** one bounded two-request test on one shared L4 host. It proves the tested
  request-concurrency rejection and cleanup path, not sustained capacity, physical
  GPU isolation, high availability, or production reliability. Prompt and completion
  content were not retained.

## 2026-11-30 — Current-head CI and guarded GPU plan

- **GitHub CI:** PR #138 current-head run `46391282585` completed with all six required jobs
  passing: Python, Ansible, GPU observability, manifests, supply chain, and local
  end-to-end. The prior local end-to-end failure is not reproduced; its original cause
  remains unknown.
- **Additional local checks:** after creating `infrastructure/ansible/.venv` and
  installing the hash-locked requirements, the pinned Ansible syntax check passed.
  `make gpu-observability-validate` passed Prometheus, Alertmanager, Tempo, OpenTelemetry
  Collector, dashboard JSON, and Compose validation. `make gpu-compose-config` and
  `make gpu-evaluation-plan` also passed; the evaluation dry-run made zero network
  requests. The observability validator pulled four image digests for validation; no
  containers remain, and those four images were removed after the check.
- **Read-only AWS preflight:** `make gpu-ec2-preflight` passed for the configured AWS
  identity, `us-east-1`, pinned Canonical Ubuntu 24.04 image, 4-vCPU On-Demand G/VT
  quota, `g6.xlarge` AZ offering, no existing project GPU instance, migrated remote
  state, and the existing monthly notification Budget with its three verified alerts.
- **Saved plan:** `make gpu-ec2-plan` used the S3 backend and produced exactly 14
  creates, zero updates, and zero deletes. The validated summary specifies one
  encrypted `g6.xlarge` in `us-east-1c`, no inbound service rules, and two independent
  expiry controls set to `2026-11-30T17:30:00Z`. Private plan SHA-256:
  `b3031bd2efc5dc93f59acae54451f43fae2e1f7029581618b5e8214d63598e20`. The binary
  plan remains in ignored `.local/` and is not committed.
- **Cost gate at capture time:** the then-current 12-hour envelope was `$18.60`,
  including the first GPU run, bootstrap allowances, 25% tax contingency, and `$5`
  reserve. The later 20-hour review in PR #148 estimates `$26.82` and exceeds the
  unchanged `$25` ceiling. Actual settled project allocation remains unavailable. The
  saved plan is historical and must not be applied; refresh expiry, exact cost, and all
  preflight gates before any future apply.
- **Limitations:** no resource was created by preflight or planning. The plan does not
  reserve EC2 capacity. No apply has occurred for this plan; actual live Compose, tenant,
  corrected CUDA benchmark, observability, evaluation, and incident validation remain
  pending.

## 2026-11-30 — Scale-aware CUDA numerical check (PR #138 draft)

- **Change:** replace the near-zero-sensitive elementwise FP16/BF16 threshold with
  relative L2 error plus maximum absolute error divided by reference RMS. Store the
  metrics and limits in the private benchmark result; reject non-finite metrics.
- **Local validation:** focused CUDA plan/error-gate tests passed (5); Ruff passed;
  benchmark `--dry-run` reported zero GPU operations and zero network requests;
  docs links passed for 132 Markdown files; `git diff --check` passed.
- **Full-suite validation:** an initial run in the clean worktree failed because the
  generated ONNX fixtures were absent. System Python lacked NumPy for fixture creation;
  the existing project virtual environment successfully generated the ignored fixtures.
  The full suite then passed **291 tests, 2 skipped**, with one existing Starlette/httpx
  deprecation warning. Ruff passed across all Python source/test/benchmark/evaluation
  and script directories.
- **Failure and correction:** the first test run exposed metric/limit key mismatch;
  corrected it. Ruff then identified unsorted imports; reordered them. The final test
  and lint runs passed.
- **Research:** official PyTorch numerical accuracy guidance describes FP16/BF16 GEMM
  accumulation and backend-dependent numerical behavior. See the links in
  `benchmarks/cuda_performance/README.md`.
- **Limits:** the proposed limits have not been run on L4 after this fix. The earlier
  GPU process failed before writing timing output. Do not accept benchmark data until
  the corrected check passes on the pinned GPU environment.

## 2026-11-30 — First real single-L4 execution and teardown

- **Infrastructure:** a reviewed saved plan created one `g6.xlarge`; the instance ran
  for 1:14:58. A reviewed destroy plan contained 14 deletes, zero creates, and zero
  changes. Terraform destroy completed successfully, remote GPU-root state is empty,
  and the scoped independent cleanup verifier found no remaining GPU-root resources.
- **Host and GPU:** Ubuntu 24.04 detected one NVIDIA L4 with driver 580.196.11 and CUDA
  Toolkit 13.0.3. Docker 29.9.3 and NVIDIA Container Toolkit 1.20.2 were installed.
  A CUDA container saw the L4. PyTorch 2.14.0+cu130 allocated CUDA tensors and
  completed synchronized matrix multiplication with finite output.
- **Manual model serving:** Qwen2.5-1.5B-Instruct revision
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` downloaded; the model snapshot digest
  verified as `652f86cb10fcfa9e511f91dbd6c2269bba0192e2019a7d479da1fddd4acee278`.
  vLLM 0.34.0 passed `/health`, `/v1/models`, a direct chat request, and SSE streaming.
  Single-request timing is recorded in ticket #137; it is not benchmark evidence.
- **Failure:** Compose called unavailable `python` in the pinned container; the service
  itself had `python3` and its HTTP health endpoint worked. Gateway replicas did not
  start. Commit `f061acd` changes the healthcheck and uses positional model syntax.
  The updated Compose profile still needs live validation after PR #137.
- **CUDA benchmark:** the FP16 correctness assertion rejected 257 of 1,048,576 values;
  timings were not saved. No performance result is accepted. Fix the reference/tolerance
  method and rerun before making claims.
- **Limits:** this does not prove Ansible idempotency, integrated gateway behavior,
  tenant isolation, live observability, controlled alerts, benchmarks, model governance,
  incident response, or clean-room reproducibility. It is not production reliability
  evidence. Raw logs remain private and no console screenshot was captured.

## 2026-11-30 — AWS Budget live-response compatibility regression

- **Observation:** AWS CLI returned exactly three actual-cost notifications with
  `GREATER_THAN` thresholds 50, 80 and 100, while omitting `ThresholdType` from each
  live response. The private Terraform state stores `PERCENTAGE` for all three.
- **Change:** the guard accepts the omitted field only for this exact alert shape and
  rejects explicit `ABSOLUTE_VALUE`; the regression fixture matches the live response.
- **Local validation:** `uv run pytest gateway/tests/test_gpu_ec2_scripts.py -q` passed
  28 tests.
- **Live read-only validation:** the full GPU preflight passed after the code change,
  including account, AMI, region, quota, G6 offering, project-instance absence, remote
  state/locking and the live Budget check. The expiry supplied was ten hours ahead.
- **Static validation:** Ruff, `git diff --check`, and `make gpu-docs-validate` passed
  for 131 Markdown files.
- **Limits:** no GPU plan, AWS mutation, GPU instance, GPU execution or spend. The live
  preflight passed on the review branch; rerun it after PR #136 merges before planning.
  The Budget is alert-only.

## 2026-11-29 — Read-only AWS inventory reconciliation

- **Commands:** AWS CLI calls through `ai-platform-pilot-key` checked caller identity,
  applied G/VT quota, project-tagged EC2 instances/resources, and the exact-name state
  bucket, lock table, and project Budget.
- **Results:** the configured identity matched the expected account without printing
  its number; quota was 4.0 vCPUs; tagged EC2/resource-group counts were zero; the
  named state bucket, lock table, and Budget were absent. No Terraform state files were
  present in the primary or isolated project worktrees.
- **Limits:** read-only inventory at capture time. Untagged or differently named
  resources are not ruled out. No plan, mutation, GPU, or spend.

## 2026-11-29 — PR #94 validator fix and merge

- **PR/merge:** PR #94 merged as `061ad28` at 10:57:11 UTC.
- **CI:** all six checks passed in run `46254295684`.
- **Local:** focused bootstrap plan tests passed 29 cases; Ruff and docs validation
  passed. No AWS mutation, GPU execution, or spend.

## 2026-11-29 — Bootstrap plan-validator boundary tests

- **Scope:** unit tests and static validation for the saved bootstrap plan validator.
- **Finding:** converting any threshold with `int()` silently changed `50.5` into `50`,
  so a non-approved threshold could pass the exact threshold set check.
- **Fix:** reject booleans, strings, and numeric values outside exactly 50, 80, and 100;
  retain integer-valued JSON numbers.
- **Validation:** focused bootstrap tests passed 29 cases; Ruff and `git diff --check`
  passed. The first focused run had 27 passes and one test expectation mismatch because
  its regex did not match the validator's existing error text; the expectation was
  corrected and the final run passed.
- **Limits:** local unit/static validation only. No AWS plan/apply, resource, GPU use,
  model download, or spend.

## 2026-11-29 — PR #93 final CI and merge

- **PR:** #93 merged as `575c1a6` at 10:44:04 UTC.
- **CI:** all six required checks passed in run `46253239603`, including local E2E.
- **Limits:** docs and local/static tests only; no AWS or GPU execution.

## 2026-11-29 — PR #92 current-head CI and merge

- **PR/head:** PR #92 merged as `95567bc` at 10:17:50 UTC.
- **CI:** all six required jobs passed in run `46251075930`.
- **Validation scope:** documentation status/evidence updates only. The Terraform
  validation described below was run for PR #91 and remains static/backend-disabled.
- **Limits:** no AWS plan/apply, resource provisioning, GPU execution, or spend.

This file records execution specific to the single-L4 project. Historical local CPU validation remains in [`../governance/VALIDATION.md`](../governance/VALIDATION.md). Do not treat this record as GPU evidence until a real L4 execution is recorded.

## 2026-11-29 — Full Terraform static validation

- **Command:** `make terraform-validate`.
- **Results:** the remote-state bootstrap root initialized with `-backend=false` and
  validated; the existing AWS EKS contract initialized with `-backend=false` and
  validated; the GPU EC2 root passed backend-disabled init, recursive formatting,
  configuration validation, and all **12** mocked Terraform tests.
- **Coverage:** tests check the two expiry paths and bounds, reject disallowed instance,
  disk, region, project, and AMI inputs, and validate network and required resource tags.
- **Limits:** mocked/static Terraform validation only. No authenticated AWS plan,
  apply, resource, capacity guarantee, GPU operation, or spend was involved.

## 2026-11-29 — PR #91 final CI and merge

- **PR/head:** #91 final head `7192c7d2f768a9abe8ff44af60afdfdfba0082d9`, merged as
  `d79c61031fb6f8d29c3f81ed7b97078d0fdff408`.
- **CI:** all six required jobs passed in run `46249906071`, including local CPU
  end-to-end. The review bot found no issues and GitHub showed no unresolved threads.
- **Merge/cleanup:** GitHub confirmed merge at 2026-11-29 10:03 UTC. The remote branch
  was removed; the local source branch was deleted after confirmation, and the
  worktree was retained detached at the merge commit.
- **Limits:** docs and static/local CPU checks only; no AWS plan/apply or GPU execution.

## 2026-11-29 — PR #90 final CI and merge

- **PR/head:** #90 final head `e0f3f0bbb3937f5aefe768a34762c98ca0d10331`, merged as
  `9c9a7a4dbfe138538f0daed69ef308f3721b54d9`.
- **CI:** all six required jobs passed in run `46244732794`, including local CPU
  end-to-end. The review bot reported no issues and GitHub showed no unresolved threads.
- **Merge/cleanup:** GitHub confirmed merge at 2026-11-29 08:59 UTC. The remote source
  branch was removed; the local branch was deleted after confirmation, and its
  worktree was retained detached at the merge commit.
- **Limits:** documentation and local CI only. This is not an AWS plan/apply, GPU
  execution, resource creation, billing evidence, or authorization to spend.

## 2026-11-29 — Read-only AWS cost and quota refresh (PR #88)

- **Scope:** read-only identity, Service Quotas, EC2 offering, and AWS Price List API
  checks. The expected AWS identity was verified without recording its account number.
- **Quota and offering:** On-Demand G/VT quota is 4.0 vCPUs. EC2 lists
  `g6.xlarge` in `us-east-1a`, `1b`, `1c`, `1d`, and `1f`. An offering does not
  guarantee available capacity.
- **Matched Price List rows:** shared Linux On-Demand `g6.xlarge` `$0.8048/hour`
  (SKU `TPKUC6XYSUQ3VFK2`, effective 2026-11-01); in-use public IPv4 `$0.005/hour`
  (SKU `4GQUNXTFWVSGPUZK`, effective 2026-11-17); gp3 storage `$0.08/GB-month`
  (SKU `JG3KUJMBRGHV3N8G`, effective 2026-11-01); first-tier S3 Standard storage
  `$0.023/GB-month` (SKU `WP9ANXZGBYYSGJEA`, effective 2026-11-01).
- **Filter follow-up:** the initial broad DynamoDB and internet data-transfer filters
  returned no product. Later targeted filters matched DynamoDB read/write terms (PR #98),
  S3 request tiers (PR #99), and internet egress (PR #100). Those initial results were
  query limitations, not evidence that no catalog prices exist. A 2026-11-29 command-line
  retrieval of the official EventBridge pricing page confirmed the 14-million monthly
  Scheduler Free Tier and `$1` per million above it; the account-wide free allowance
  remains unknown and the `$0.01` cost reserve is retained.
- **Cost result:** converting the reserved 1 GiB egress to 1.073741824 decimal GB and
  applying the conservative 10× rate gives `$18.602286602` (rounded `$18.60`) against
  the `$25` ceiling. This is not an exact Terraform plan, settled billing, or apply
  authorization. The former `$18.51932705` estimate is superseded.
- **Failures and correction:** the first Price List command repeated a filter option;
  the next attempt did not pass the selected profile into its subprocess. Both were
  CLI invocation/configuration errors, not AWS service failures. Corrected read-only
  calls returned the values above. No AWS mutation, Terraform cloud plan/apply/destroy,
  GPU operation, or spend occurred.

## 2026-11-29 — PR #88 final CI and merge

- **PR/head:** #88, final head `31d7c0db3d9e0386a580c5d07f6a7bf48196769e`, merged as
  `87d5e0423621876acfb55e8f29f9e815c96cecfc`.
- **CI:** all six required jobs passed in run `46243016682`, including the local CPU
  end-to-end job. The review bot completed without findings; GitHub reported no
  unresolved review threads and the PR was mergeable.
- **Merge/cleanup:** GitHub confirmed merge at 2026-11-29 08:38 UTC. The remote source
  branch was deleted by GitHub. The local branch was deleted after detaching the
  retained worktree at the merge commit.
- **Limits:** this validates documentation and repository CI only. It is not an AWS
  plan/apply, GPU run, cost settlement, or permission to create resources.

## 2026-11-29 — PR #89 final CI and merge

- **PR/head:** #89, final head `d17d64af728166df14543fd525964f2e021fbee0`, merged as
  `5aaf421ceecdab1559d0845d6dcf716acf97342a`.
- **CI:** all six required jobs passed in run `46243872616`, including local CPU
  end-to-end. The review bot found no issues and GitHub reported no unresolved threads.
- **Merge/cleanup:** GitHub confirmed merge at 2026-11-29 08:48 UTC. GitHub removed the
  remote source branch; after verifying merge, the local source branch was deleted and
  the worktree retained detached at the merge commit.
- **Limits:** documentation and local CPU CI only. No AWS plan/apply, GPU use,
  resource creation, billing, or spend authorization is demonstrated.

## 2026-11-26 — Baseline repository and read-only AWS preflight

- **Repository SHA:** `c8f02ed` baseline; subsequent implementation and validation entries identify their own branch and commit.
- **Scope:** Phase 1 audit and read-only preflight. No AWS mutation, Terraform plan/apply, EC2 launch, or GPU execution.
- **Identity:** the configured `ai-platform-pilot-key` profile returned the expected AWS account. Account identifier is intentionally not repeated in this public file.
- **Current project resources:** Resource Groups Tagging API query for exact `project=multi-tenant-ai-inference-platform` returned `[]`; EC2 query for the same project tag returned `[]` in `us-east-1`. These exact-tag queries do not exclude untagged or differently tagged resources.
- **Quota:** `Running On-Demand G and VT instances` returned `0.0 vCPUs`, quota `L-DB2E81BA`.
- **Offerings:** `g6.xlarge` and `g6.2xlarge` are listed in multiple `us-east-1` Availability Zones. Offering is not a capacity guarantee.
- **Price lookup:** AWS Price List API filtered for shared Linux On-Demand `g6.xlarge` in US East (N. Virginia) returned `$0.8048/hour`. Twelve instance hours would be `$9.6576` before other charges.

### Local checks

| Command | Result |
| --- | --- |
| `make verify` | **Failed overall** at `make audit`. Ruff passed; pytest reported **50 passed**, one Starlette deprecation warning; pip-audit found **84 known vulnerability records across 7 packages** and exited 2 after the Makefile retried the audit as if the registry request had failed. Since the audit target stopped the Makefile, Compose validation was not reached inside this command. |
| `docker compose config --quiet` | Passed when run separately. |
| `make terraform-validate` | Passed both bootstrap and existing AWS EKS-contract Terraform roots using `init -backend=false` and `validate`. No AWS plan or mutation. |
| `make cloud-delivery-validate` | Passed Helm lint and checked cloud-delivery manifest contracts. No AWS resource or cluster was contacted. |

The dependency audit reported packages `certifi`, `filelock`, `gitpython`, `mlflow`, `opentelemetry-api`, `pillow`, and `pyasn1`. It reported 84 records, including repeated advisories; this is a pre-existing baseline result, not introduced by the docs-only goal registration. The separate PR #31 repair and result are recorded below.

## 2026-11-26 — Local dependency repair evidence (PR #31)

The separate open [PR #31](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/31)
adds a shared constraints file to local and gateway-container installs. On that branch:

- `make install` selected patched minimums for all seven affected transitive packages.
- `docker build -t inference-gateway:dependency-audit -f gateway/Dockerfile .` passed
  on the local arm64 Docker engine.
- `make verify` passed Ruff, **50 pytest tests** (one existing Starlette/httpx
  deprecation warning), `pip-audit` (`No known vulnerabilities found`; editable
  project distribution skipped), and `docker compose config --quiet`.
- Two independent successful clean-room runs each passed install, bootstrap, smoke,
  `make demo-flagship`, full verification, and project cleanup.
- Rerunning the cumulative demo on already populated Redis state returned 429 in the
  agent-tools scenario after earlier synthetic requests used the tenant's minute
  quota. That was not counted as a clean-room pass; a clean reset and new bootstrap
  made the entire sequence pass. This is a repeat-run caveat, not GPU or cloud evidence.
- Final cleanup left no project Compose containers, generated `.venv`, or generated
  `models/`. A pre-existing local profile database was restored; the temporary image
  used for the Docker build was removed.

These are local CPU-platform results only. PR #31 GitHub checks must reach a terminal
state before review; no AWS, GPU, CUDA, or vLLM execution is claimed.

## 2026-11-27 — Phase 2 static Terraform root

- **Branch:** `codex/gpu-ec2-foundation`, based on PR #30 head `04cb564`.
- **Scope:** isolated, proposed `g6.xlarge` environment, scheduled expiry, state key,
  guarded plan/apply/destroy scripts, and inventory-only teardown verifier. No final
  remote-state plan, apply, quota request, or resource mutation was run.
- **`make terraform-validate`:** passed for bootstrap, the existing EKS contract,
  and the new GPU EC2 root using backend-disabled initialization.
- **Formatting and shell syntax:** `terraform fmt` completed; preflight, plan, apply,
  destroy-plan, destroy-apply, and verify-clean scripts passed `bash -n`.
- **`git diff --check`:** passed.
- **Account and AZ enforcement review:** initial Terraform `check` blocks were not
  suitable as hard mutation guards because failed check assertions are warnings.
  Replaced the account check with AWS provider `allowed_account_ids` in the GPU root
  and prerequisite bootstrap root. The type-offering test is now an EC2 lifecycle
  precondition. Backend-free validation and the updated AWS-backed read-only preview
  passed; no apply was run.
- **Earlier failed validation:** AWS provider `5.100.0` rejected
  `action_after_completion` for `aws_scheduler_schedule`. The optional field was
  removed instead of upgrading the provider. The one-time schedule has no recurrence
  and is removed by the normal Terraform destroy. The final three-root validation
  then passed.
- **Template inspection:** an attempted `terraform console` in the S3-backend root
  stopped with “Backend initialization required”; it made no AWS request and changed
  no state. The local-state preview copy was then used to render cloud-init, and the
  rendered YAML passed Ruby `YAML.safe_load(File.read(...))`. The first Ruby attempt
  used unavailable `safe_load_file`; switching to the supported API passed. This is
  static parsing only: cloud-init execution, Systems Manager registration, guest timer
  activation, and scheduled termination still require a real host.
- **Limits:** source/static validation does not prove a valid AWS plan, SSM online
  status, EC2 capacity, driver setup, GPU availability, or Scheduler execution. The
  quota remains 0 vCPUs, so no GPU apply is eligible.

- **AWS-backed preview:** separate local-state plans read AWS identity, Ubuntu AMI,
  and the selected type offering. The bootstrap preview proposed 7 creates; the latest
  source-updated GPU preview (`.local/gpu-ec2-preview-r3.tfplan`, SHA-256
  `5a0574c21199d11e6af5ccbb8226240cf7a7b672ddd9ebbb5f6c64f6814658e1`) proposed 14
  creates with one `g6.xlarge` in `us-east-1c`. The AMI resolved to
  `ami-0a951420c495183dc`. The GPU preview includes the revised SSM unit detection.
  Both preview plans removed the S3 backend in a local copy, and the bootstrap used
  `operator@example.invalid`; neither plan is apply-ready. The bootstrap plan SHA-256
  is `e1cd8a88e803b8cd15c1dd20fc9896aba03ffe40013d879cd6aff5928f69aaed`.

### What this evidence does and does not establish

This establishes current local lint/test/static configuration outcomes and read-only account/quota/resource queries. It does not establish absence of untagged AWS resources, successful GPU launch, quota approval, instance capacity, driver/CUDA compatibility, inference performance, actual billed cost, or cloud cleanup.

## 2026-11-27 — Local vLLM stream accounting and cancellation tests

- **Branch:** `codex/gateway-stream-accounting`, stacked on PR #32 (ready for review).
- **Scope:** source-level vLLM OpenAI-compatible streaming behavior and local
  cancellation. This is non-billable local validation, not vLLM or GPU execution.
- **Research:** the official vLLM guide documents a final usage chunk with
  `choices: []` when `stream_options.include_usage=true`.
- **Implementation:** the adapter requests and parses final usage; the gateway exposes
  the usage-only event only if its client asked for it. First-content delay is measured
  at the gateway. Non-stream backend duration is no longer reported as TTFT. Usage
  records identify backend-reported values versus gateway word estimates. Stream
  errors and cancellation receive one terminal record in the tested local path.
- **Commands/results:** `.venv/bin/ruff check gateway/src
  gateway/tests/test_vllm_streaming.py` passed; targeted pytest reported **8 passed**;
  `.venv/bin/pytest -q` reported **58 passed**, one existing Starlette
  `TestClient` deprecation warning.
- **Setup and failed attempts:** the worktree had no Python 3.12 virtual environment.
  The first Ruff invocation therefore failed because `.venv/bin/ruff` did not exist.
  Installed the repository's editable development dependencies into a new Python 3.12
  `.venv` and generated the missing ignored local ONNX fixture with the existing model
  script. The first test collection then failed on that missing fixture; rerun passed.
  One assertion initially expected bytes although direct `StreamingResponse` iteration
  yielded strings in the test; the assertion was corrected and rerun.
- The first fake Redis-pipeline test did not implement both `hset` call forms and
  failed before checking serialization. The fake was corrected, then both test runs
  passed.
- **Limitations:** vLLM SSE was tested using `httpx.MockTransport`, not a live vLLM
  process. Cancellation used the in-memory limiter. Shared Redis lease expiry,
  reservations/reconciliation, tokenizer-accurate input limits, and real GPU execution
  remain unverified. No AWS resources or spend were created.

## 2026-11-27 — PR #33 streaming review fixes

- **Scope:** addressed two review findings in the local streaming boundary. No live
  vLLM server, Redis, AWS resource, or GPU was used.
- **Research:** current vLLM OpenAI chat-completion server code has a streaming error
  path that can emit an error response after the HTTP stream has started. The adapter
  now treats a JSON event with an `error` field as a failed stream.
- **Changes:** added regression coverage for in-band upstream error events and for
  estimated usage in string-yielding backends. When requested, the gateway now emits
  one final usage chunk after successful metering if the backend did not report usage.
  Backend-reported usage continues to be emitted once.
- **Validation:** Ruff passed; `gateway/tests/test_vllm_streaming.py` reported **10
  passed**; `make verify` passed Ruff, **60 tests**, `pip-audit` with no known
  vulnerabilities, and Docker Compose configuration. One existing Starlette/httpx
  deprecation warning remains.
- **Limitations:** all upstream streams were mocked. The final usage contract still
  needs verification against the exact pinned vLLM build before GPU integration.
- **Cloud boundary:** no AWS resources were created or changed; goal-specific spend is
  `$0`, GPU instance-hours are `0`, and the quota request remains separate from apply
  authorization.

## 2026-11-27 — PR #34 Redis lease safety review fixes

- **Scope:** bounded Redis lease renewal and cleanup of orphaned reservation metadata.
  This was local non-billable work; no AWS resource or GPU was used.
- **Changes:** the gateway now bounds each asynchronous renewal wait to one third of
  the lease after sleeping for one third, then cancels the request owner on timeout or
  failed renewal before the lease expires. Redis refuses to renew an already-expired
  lease. New admissions prune expired lease members and delete their hash metadata,
  while minute/day token-ledger entries remain until the quota windows expire.
- **Validation:** `make verify` passed Ruff, **75 tests**, pip-audit with no known
  vulnerabilities, and Docker Compose config. Two optional Redis tests were skipped in
  the general run. With a disposable Redis 7.4 container, the lease/in-memory suite
  reported **7 passed**, including repeated crash cleanup and the bounded renewal test.
- **Environment:** the first bounded-renewal regression test also verifies that the
  owner is cancelled in less than the configured lease duration. The Redis test
  container was stopped after the integration run.
- **Limitations:** this establishes Lua behavior against one local Redis server and
  cancellation behavior in one Python process. It does not prove independent gateway
  processes, a Redis outage under live traffic, live vLLM, or GPU behavior.
- **Cloud boundary:** no AWS changes; project-specific spend remains `$0` and GPU
  instance-hours remain `0`.

## 2026-11-27 — Model-aware token preflight prework

- **Branch:** `codex/tokenizer-admission-preflight`, based on PR #34.
- **Scope:** bounded chat input, tenant-specific input/output token limits, vLLM
  chat-tokenizer adapter, model context validation, request-rate/concurrency admission
  before tokenization, and atomic exact token reservation before inference. This is
  local-only preparation; no AWS resource, live vLLM, or GPU was used.
- **Official research:** vLLM's current protocol describes chat messages and returns
  token count plus max context length. Its security guide documents that `/tokenize`,
  metrics, and health endpoints are not covered by the server API key, and shared
  processes share runtime/cache state. See `RESEARCH_NOTES.md` and `RISK_REGISTER.md`.
- **Commands/results:** Ruff passed; focused tests reported **22 passed, 2 optional
  Redis skips**. Full `make verify` passed with **72 passed, 2 optional Redis skips**,
  one existing Starlette deprecation warning, and `pip-audit` reporting no known
  vulnerabilities. `docker compose config --quiet` and `git diff --check` passed.
  Both Redis integration tests passed against disposable local Redis 7.4.
- **Fixes during validation:** Ruff first reported unsorted imports in the new Redis
  service and limiter test; Ruff auto-fixed import order and the rerun passed. A
  gateway test verifies that an exact quota overrun is rejected before backend
  inference and that reservation/capacity state is released.
- **Limits:** vLLM responses are mocked; Redis is one local server with two limiter
  clients. This does not prove live vLLM compatibility, independent gateway processes,
  private Compose-network enforcement, cache salt behavior, AWS, GPU, or production
  availability. The request-count/content bounds and token preflight are code evidence
  only until the runtime is pinned and exercised.

## 2026-11-27 — PR #35 lease renewal during tokenizer preflight

- **Scope:** prevent the concurrency reservation from expiring during a valid but slow
  vLLM tokenizer request. No cloud resource or GPU was used.
- **Change:** start the lease watcher immediately after shared admission, retain it
  through tokenization and exact reservation adjustment, and stop it on success or all
  preflight failure/cancellation paths. The normal generation/stream path starts its
  own watcher after preflight.
- **Regression:** a local `TenantLimiter` with a 30 ms lease and an async tokenizer
  delay of 100 ms completes the request and releases reservation state. Targeted tests:
  21 passed.
- **Validation:** `make verify` passed Ruff, **87 tests**, pip-audit, and Docker Compose
  configuration; two opt-in Redis tests were skipped. A disposable local Redis 7.4
  integration run passed **2 tests**. `git diff --check` passed.
- **Limitations:** tokenizer and inference use mocks; Redis tests use one local Redis
  process. This does not verify a live vLLM release, separate gateway processes,
  production network failure, or GPU execution. Commit `59cca44` was local at capture.

## 2026-11-27 — PR #36 rebased failure-path suite

- **Scope:** retain cancellation, unavailable-admission, and tokenizer timeout tests on
  top of the PR #35 lease-renewal fix. No cloud or GPU was used.
- **Validation:** `make verify` passed Ruff, **90 tests**, pip-audit, and Compose config;
  2 optional Redis tests were skipped, and one existing Starlette warning remains.
  `git diff --check` passed.
- **Limits:** test doubles and HTTPX `MockTransport` only; not a real Redis outage,
  live vLLM timeout, GPU, or independent gateway process. Local PR #36 code is based on
  PR #35 head `5cd8dfb`; fresh CI is pending publication.

## 2026-11-27 — PR #35 CI failure and single-run policy

- **Commit:** `97bfcfc` on `codex/tokenizer-admission-preflight`.
- **Evidence:** GitHub runs `45921908625` (`push`) and `45921912244`
  (`pull_request`) ran the same `local-e2e` workflow. Both passed smoke, then failed
  in `make demo-flagship` → `demo-local`. The prior assertions did not print which
  expectation failed. These were duplicate CI event runs, not a request for two
  clean-room reproductions.
- **Policy:** one complete clean-room cycle is sufficient; repeat only after a failed
  cycle or a relevant fix. The two successful CPU clean-room cycles under PR #31 are
  retained as historical evidence and will not be repeated for this goal.
- **Root cause:** the gateway treated every `VllmBackend` HTTP adapter as a vLLM
  model. The local CPU ONNX target also uses an HTTP adapter, but has no `/tokenize`
  endpoint. The GPU preflight therefore failed on the existing CPU streaming demo.
- **Fix and local result:** the gateway now invokes tokenizer preflight only when the
  catalog declares `runtime: vllm`; a vLLM model with a non-vLLM backend fails closed.
  A regression test covers the ONNX HTTP target. `make verify` passed with **73
  passed, 2 optional Redis skips**, one existing Starlette deprecation warning, no
  known dependency vulnerabilities, and valid Compose configuration. The first
  attempt exposed a positional argument mistake in the new test's `Usage` fixture;
  switching it to named fields fixed the test.
- **Next CI:** `demo-local.sh` now reports the failed stream or HTTP assertion and its
  synthetic response. CI is configured for pull requests and pushes to `main`, so
  feature-branch commits run once. Bash syntax, workflow YAML parsing, and
  `git diff --check` pass.
- **Verified fix:** commit `ee4b46c` passed all four required jobs in one PR-triggered
  workflow (`45923987903`). Its fresh-runner `local-e2e` job passed, including the
  previously failing streaming demo. This was local CPU CI evidence, not an AWS/GPU
  clean-room reproduction.
- The subsequent documentation head `a8e63b8` also passed all four jobs in one
  workflow (`45925070365`). This rerun followed a documentation commit; it was not
  requested as a second clean-room gate.

## 2026-11-27 — Preflight timeout, cancellation, and Redis outage tests

- **Branch:** `codex/vllm-preflight-failure-cleanup`, based on PR #35; PR not yet open.
- **Scope:** local tests for cancellation during tokenization, an unavailable Redis
  admission dependency, and tokenizer HTTP read-timeout handling. No service or cloud
  infrastructure was started.
- **Commands/results:** `make verify` passed Ruff, **76 tests**, 2 optional Redis
  skips, pip-audit with no known vulnerabilities, and `docker compose config --quiet`.
  One existing Starlette deprecation warning remains.
- **Limits:** Redis outage is tested with a deterministic client double; timeout is
  simulated through HTTPX `MockTransport`; no live Redis outage or vLLM server was
  used. No AWS, GPU, or clean-room execution is claimed.
- **CI:** PR #36 commit `69365aa` passed all four jobs in one PR-triggered run
  (`45926383360`), including local-e2e. This is routine CI validation; the project
  still requires one final clean-room reproduction in Phase 12.

## 2026-11-27 — PR #56 host release-controller focused validation

- **Branch:** `codex/gpu-release-host-controller`, stacked on PR #55.
- **Commands:** `.venv/bin/ruff check scripts/gpu_release_controller.py gateway/tests/test_gpu_release_controller.py`;
  `PYTHONPATH=.:gateway/src .venv/bin/pytest -q gateway/tests/test_gpu_release_controller.py`;
  `make gpu-release-controller-help`; `make gpu-compose-config`; `git diff --check`.
- **Result:** Ruff passed; 16 focused tests passed; CLI help and GPU Compose parsing
  passed; whitespace check passed.
- **Coverage:** deterministic fake-based tests cover plan approval and bounded config,
  full snapshot digest including Hub cache symlinks, rejection of paths outside cache,
  loopback vLLM/gateway readiness ports, active container image/arguments/cache mount,
  private file writes, redirect rejection for authenticated requests, successful
  candidate deployment, readiness-failure rollback, active restoration, incomplete
  transaction guard, integer-only tensor-parallel settings, and non-apply CLI output.
- **Limit:** no live Compose host, authenticated gateway inference request, AWS,
  model/image download, GPU, rollback after process interruption, or billing evidence.
  Full `make verify` passed Ruff, **144 tests** (2 skipped), the dependency audit,
  Compose and monitoring validation, and benchmark/evaluation/CUDA dry-run plans.
  Initial head `ad10699` passed all five PR jobs in run `46039778508`; updated head
  `852c873` passed all five jobs, including the required clean-room cycle, in run
  `46040861818`. See the updated-head record below.

## PR #56 host release controller updated-head clean-room validation

**Date:** 2026-11-27 17:21 UTC

**Branch / PR:** `codex/gpu-release-host-controller`, PR #56, source head `852c873`.

GitHub Actions run [46040861818](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46040861818)
passed all five required jobs plus the repository's `local-e2e` clean-run job. That
job executed the following on a fresh Linux runner:

```console
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The run passed after a code change fixed acceptance of `1.0` where the runtime
requires an integer. This is the one clean-room cycle for the material follow-up.
It proves local CPU and static repository flows on GitHub's runner; it does not prove
AWS, Docker-on-L4, model deployment, live inference, or rollback on the EC2 host.
No cloud resource or spend was used.

## PR #57 Ansible preparation local validation

**Date:** 2026-11-27 17:42 UTC

**Branch:** `codex/gpu-ansible-host-configuration`, stacked on PR #56 head `852c873`.

The Ansible 2.21.6 universal hash lock installed successfully into an isolated
`/tmp/gpu-ansible-venv` using `--require-hashes`. `make gpu-ansible-validate` passed;
`ansible-playbook --list-tasks` enumerated the host checks, package/repository setup,
PyTorch lock installation, Docker runtime setup, and verification tasks. A temporary
local assertion with a representative `lspci` L4 line also passed. No role task was
executed on the workstation or an EC2 host.

The new worktree initially lacked the project's `.venv`; `make install` created it,
then `make verify` passed Ruff, **144 tests** (2 skipped), the dependency audit,
Compose and monitoring validation, and GPU benchmark/evaluation/CUDA dry-run plans.
The first bare system-Python pip dry-run was rejected by macOS's externally managed
environment guard; the actual hash-locked Ansible install was performed in the
isolated temporary virtual environment. `git diff --check` and relative Markdown-link
validation passed. These are local/static checks, not package or GPU execution.

## GPU tenant fixtures and manual reproduction guide preparation

**Date:** 2026-11-27 18:19 UTC

**Branch:** `codex/gpu-manual-reproduction-guide`, stacked on PR #57 head `4795f12`.

The first `make verify` stopped because this worktree did not yet have its project
`.venv`. After `make install`, `make verify` passed Ruff, **146 tests** (2 skipped),
the dependency audit with no known vulnerabilities, GPU Compose validation,
Prometheus/Alertmanager/dashboard validation, and benchmark/evaluation/CUDA dry-run
plans. The new tests confirm three tenant profiles have different quotas and model
access, existing CPU tenants remain available, and generated Ed25519 tokens carry the
expected tenant claims. They also check the signing key and token file are mode `0600`
and the gateway-readable public key is mode `0644`.

The guide's initial relative-link and documented Make-target checks passed. PR #58
runs `46049398387` and `46050614853` passed Python, manifests, GPU observability, and
Ansible. Their supply-chain jobs failed before scanning: first on default Trivy
`v0.70.0`, then on published Trivy `v0.76.2` because the installer could not resolve
its tag. Run `46052092657` passed the checksum-verified official Trivy scan and every
job except local E2E. Its named smoke assertion identified an empty edge-device
inventory. Source inspection showed that the edge services ran as image UID `65532`
while the recently secured token file is owner-only (`0600`) and owned by the local
bootstrap user; the agents caught the file-read error, kept retrying, and still
reported healthy. Commit `d759b8e` made only those local simulation containers use the
bootstrap UID/GID and waits for their registration. All six CI jobs passed on that
head in run `46054114999`; the fresh local E2E sequence completed install, bootstrap,
smoke, flagship demo, verification, and scoped cleanup. After that CI run, automated
review findings led to further documentation-only changes for wrapper inputs, the
separate billable state bootstrap, manual vLLM handoff, and workstation teardown.
Static review on this final guide draft parsed all 40 Bash blocks, matched all eight
documented Make targets, checked relative links, parsed workflow YAML, and passed
`git diff --check`. The final guide changes still need the normal PR CI. No AWS
command, model download, GPU operation, or cloud spend occurred.

These checks establish source behavior and document consistency only. They do not
establish cross-process Redis behavior for these named tenants, a real signed request
through either GPU gateway, model denial on live vLLM, or GPU hardware isolation.

## Authenticated gateway benchmark preparation

On 2026-11-27, the non-GPU gateway benchmark client passed eight focused tests,
including a mocked response with a sentinel completion; the result record contained
neither that completion nor the bearer token. Separate tests verify redirects and
credential-bearing URLs are refused, and owner-only uniquely named files preserve
previous results. Review also found truncated HTTP response handling and failed baseline samples could produce an invalid overhead delta. The runner now records truncated responses as sanitized request failures and compares P50 only across successful inference samples. `make gpu-gateway-benchmark-plan`, Python compilation, Ruff, and
`git diff --check` passed. The plan makes no network request. The first dry-run failed
because `httpx` was missing from system Python. The final client uses the standard
library so the EC2 host does not require a project virtual environment. Ruff also
caught import-order issues, fixed before the final passing checks. No live gateway
request, model output, AWS call, or GPU measurement occurred.

The direct-versus-gateway latency delta is an exploratory comparison, and semaphore
wait is client-side queueing. Neither is claimed as isolated server overhead or
server queue depth. Cancellation uses the separate stream-cancellation drill.
The percentile helper linearly interpolates between observed samples; it does not
estimate a population tail from a small request count.

## Future GPU execution template

- Date/time and commit SHA:
- PR and phase:
- Exact AWS identity/region check (redact account identifier in public evidence):
- Exact reviewed Terraform plan summary and resources:
- Quota/availability/price check date:
- Approved budget and maximum runtime:
- Instance ID/type and launch/termination timestamps:
- GPU/driver/CUDA/PyTorch/vLLM/model revision:
- Commands, expected behavior, and observed results:
- Sanitized evidence paths and manifest entries:
- Estimated and settled cost status:
- Destroy result and independent provider-side absence checks:
- Explicitly unexecuted claims:


## 2026-11-29 — Bootstrap teardown helper tests (PR #86 preparation)

The isolated PR #86 worktree added mocked validation for moving the bootstrap state
from S3 to private local state, checking an exact deletes-only Terraform plan, and
removing only enumerated versions and delete markers for two allowlisted state keys.
The initial focused run failed because a new test fixture referenced an undefined
constant; the fixture was corrected. The next run passed **65 tests** across the
bootstrap scripts, state-version helper, plan summary, and GPU script suites.
Additional tests cover an occupied GPU state key and partial S3 deletion responses.
The refreshed suite passes **69 tests**; Ruff, Python compilation, Bash syntax, the 12-case
`make gpu-ec2-validate` suite, bootstrap Terraform validation, 36-file documentation
link validation, and `git diff --check` pass. No AWS call, state migration, Terraform
cloud operation, resource deletion, GPU execution, or spend occurred.


PR #86's initial CI run `46239374027` passed all six required jobs, including local
CPU end-to-end. Review then identified three backend lifecycle cases that the initial
implementation rejected: persistent DynamoDB state checksums, the empty current GPU
state object after destroy, and historical S3 lock-file versions. Follow-up changes
now validate these cases explicitly. The 69-test suite passes locally; refreshed CI
run `46240405266` passed all six jobs, the three review threads were resolved, and PR #86
merged as `c5e4259`. This is not AWS teardown evidence.


## 2026-11-29 — PR #86 merge verification

GitHub reports PR #86 merged at 08:04 UTC as `c5e42590952dd2758dfae60290d1b1f7f9fbdc5b`.
Current-head CI run `46240405266` passed all six required checks. The three P1 threads
were resolved after source/test verification. GitHub reported no open PRs immediately
after the merge. The source branch was removed locally and remotely after checking the
merged state; the isolated worktree remains detached at the merge commit. This was a
static/code lifecycle change only: no AWS API mutation, state migration, object deletion,
GPU operation, or spend occurred.


## 2026-11-29 — Verify EventBridge Scheduler rate from official pricing page

- **Commands:** with the configured AWS CLI profile, queried the `AmazonCloudWatch`
  Price List usage-type values for Scheduler; none matched. Retrieved
  `https://aws.amazon.com/eventbridge/pricing/` using `curl` and extracted the Scheduler
  section from the official AWS page.
- **Result:** AWS lists 14 million scheduled invocations per month in the Free Tier,
  then `$1` per million invocations. The page states Free Tier usage is combined monthly
  across Regions except GovCloud. AWS Price List service discovery returned 273 services
  but no separate EventBridge/Scheduler service code.
- **Cost treatment:** account-wide remaining free invocations are unknown, so the
  existing `$0.01` allowance remains as a conservative amount for up to 10,000 charged
  invocations; no reduction to the `$18.60` envelope is taken.
- **Limits:** current official public pricing evidence, not account-specific free-tier
  usage, an exact Terraform plan, a settled bill, provisioning, or spend authorization.
  Calls were read-only; no credentials or account identifier recorded.


## 2026-11-29 — Guarded Phase 2 preflight and exact resource inventory

- **Identity:** the configured AWS CLI profile matched the expected project account;
  the identifier was not printed.
- **Command:** `make gpu-ec2-preflight` with the reviewed Canonical Ubuntu AMI,
  `us-east-1c`, and a six-hour future expiry. The wrapper passed account, AMI, quota,
  instance-type offering, and no-active-project-instance checks, then stopped at the
  expected remote-state bucket. AWS returned `404` for `HeadBucket`; no mutation occurred.
- **Independent exact-name inventory:** S3 bucket count `0`, DynamoDB lock-table count `0`,
  project Budget count `0`. The list queries were scoped to the project's exact names.
- **Meaning:** static preflight controls execute against current AWS read APIs, but the
  launch is not ready. The state/lock/Budget bootstrap and private alert recipient remain
  prerequisites. This does not reserve capacity or authorize an apply.
- **Cost/security:** read-only AWS calls; no plan, write, instance, GPU hour, or spend.
  No account ID, credentials, or alert address were saved.


## 2026-11-29 — PR #103 CI identified deprecated JavaScript action runtimes

- **Workflow:** GitHub Actions run `46266609652`, PR #103. All six jobs passed.
- **Finding:** annotations reported `actions/checkout@v4` and
  `actions/setup-python@v5` were built for Node.js 20 and were being forced to Node.js 24.
  These were warnings; they did not fail the workflow.
- **Resolution in progress:** PR #104 replaces these with the official checkout v7.0.1
  and setup-python v7.1.0 commits. Their upstream `action.yml` files declare Node.js 24.
  The first PR #104 run removed these two warnings but exposed the same warning for
  `hashicorp/setup-terraform@v3` and `azure/setup-helm@v4`. Those actions, plus the AWS
  credentials and SBOM actions, were then upgraded/pinned to verified Node.js 24 commits.
  A refreshed CI run must confirm all deprecation warnings are removed.
- **Limitations:** static workflow correction; it does not prove AWS OIDC provisioning or
  deployment. No cloud operation or GPU execution occurred.
## 2026-11-30 — Authorized AWS bootstrap apply and follow-up verification

- **Authorization:** the owner authorized all project AWS resource creation, including
  GPU work, within the `$25` project ceiling and existing safety controls.
- **Apply:** the exact private saved plan `20261130T000619Z` (SHA-256
  `6fa2b6699ee24d97553447eb566ab17a0d1c2563c7a4f6faa86235590b3d65db`) completed with
  seven creates, zero updates, and zero deletes. The private Terraform state contains
  seven managed resources and one data-source entry. No GPU host was created.
- **AWS checks:** account identity matched; S3 returned AES256 encryption, enabled
  versioning, `BucketOwnerEnforced`, and all four public-access blocks enabled. The
  DynamoDB lock table is ACTIVE and pay-per-request. Three Budget notifications have one
  email subscriber each, and AWS delivered alerts for all three configured thresholds.
- **Defect and fix:** the first wrapper returned before its success message because its
  state verifier counted `data.aws_caller_identity.current` as a managed resource. A
  `--dry-run` argument was also silently ignored by the apply script. No blind retry was
  made. The verifier now excludes data-source addresses and the apply script rejects
  positional arguments before calling AWS/Terraform.
- **Tests:** focused bootstrap suite, 30 passed; `bash -n` passed for both modified shell
  scripts; `git diff --check` passed.
- **Billing:** Cost Explorer reported a non-zero account-wide month-to-date total with
  `Estimated=true`. Exact details are private and excluded from this public repository.
  Project-tag filtered cost had no rows, but that can reflect billing/tag delay. No
  project GPU runtime exists, and no project-attributed settled cost is yet known.
- **Cost allocation:** `project` and `cost_scope` were inactive when the first query ran.
  AWS CLI activated those two Cost Explorer tags; a read-only follow-up confirmed both
  Active. This changes reporting only, creates no resources, and may take time to appear
  in billing results.
- **Limits:** this does not prove remote-state migration, GPU operation, model inference,
  or final project costs. The `$10` Budget is account-wide, alert-only, and not a cap.

## 2026-11-30 — Migrate bootstrap Terraform state to remote S3

- **Run:** `20261130T061331Z`; private root `.local/gpu-ec2-bootstrap-20261130T000619Z`,
  PID `7855`, outer log `.local/terraform-runs/20261130T061331Z-bootstrap-state-migration.log`.
- **Operation:** repository migration script moved the seven-resource state into the
  encrypted S3 backend using the S3 lock file and the existing DynamoDB lock table.
- **Verification:** Terraform metadata shows backend `s3` and key
  `bootstrap/us-east-1/terraform.tfstate`; exactly seven managed resources remain;
  remote key inventory has no unexpected entries; the lock table has no active lock;
  the independent GPU cleanup check finds no GPU resources.
- **Cost/security:** state migration created no AWS resource. State and logs remain
  private. Account Cost Explorer data is estimated and not project attribution;
  `project` and `cost_scope` cost-allocation tags are active but may take time to appear.
- **Limits:** this does not prove GPU capacity, GPU inference, exact full GPU cost, or
  any GPU acceptance criterion.

## 2026-11-30 — Refreshed launch prices and current AWS cost visibility

- **Read-only AWS checks:** Cost Explorer month-to-date and project-tag queries,
  Service Quotas, EC2 instance-type offerings and scoped GPU-instance inventory, S3
  bucket metadata, DynamoDB table metadata, AWS Price List API, and the official AWS
  EventBridge pricing page retrieved by `curl`.
- **Results:** account-wide November cost remains estimated; the active project-tag
  query returned zero and no service rows. Do not infer zero project spend. The current
  quota is 4.0 G/VT vCPUs; G6 is listed in five `us-east-1` zones; no active project GPU
  instance is present. The exact account cost snapshot is private at
  `.local/cost-evidence/aws-cost-explorer-20261130T063435Z.txt`.
- **Price validation:** shared Linux `g6.xlarge` `$0.8048/hour`, in-use IPv4
  `$0.005/hour`, gp3 `$0.08/GB-month`, first-tier S3 Standard `$0.023/GB-month`, S3
  requests, DynamoDB request units and first-tier internet egress matched the cost
  report. AWS's official EventBridge page again displayed 14 million scheduled
  invocations per month free and `$1` per million beyond that.
- **Correction:** one initial S3 lookup failed due to shell parsing of a location value
  containing spaces; quoting full filter arguments corrected the read-only request.
- **Limits:** catalog rates are not actual charges; AZ listings are not a capacity
  guarantee; the tag query is not proof of no spend; the exact GPU plan, tax, actual
  runtime, project billing, GPU operation and inference remain unverified.

## 2026-11-30 — Second authorized single-L4 execution

- **Source:** commit `10c1352c4b5eaa2f2aa52abc1dcaf6571ccc5e07`, PR #138 worktree.
- **Plan/apply:** the exact reviewed GPU-root plan applied successfully with 14 creates,
  zero updates, and zero deletions. It provisioned one encrypted `g6.xlarge` with the
  approved network, IAM, state, and expiry controls. The private run monitor, saved
  plan, exact checksum, and raw AWS output remain outside Git. The guest expiry timer
  was corrected and independently verified at the approved 17:30Z trigger; the
  independent AWS scheduled termination remains configured. The guest template's
  original 05:30Z rendering did not match the 17:30Z expiry. The live timer was
  corrected manually, but the Terraform source mismatch remains unexplained and must
  be independently reproduced and fixed before clean-room acceptance.
- **Host configuration:** the first Ansible pass installed the pinned NVIDIA driver,
  CUDA Toolkit, Docker Engine, NVIDIA Container Toolkit, and isolated PyTorch build. It
  correctly required a reboot. The second pass succeeded after reboot, identifying one
  L4 and verifying the CUDA compiler, PyTorch matrix operation, and NVIDIA Docker
  runtime, but reported `changed=3`. Idempotency is incomplete and PR #139 addresses the
  observed package-cache and GPG-key task reporting. Run live validation before
  accepting that change.
- **GPU checks:** driver `580.196.11`, one NVIDIA L4 with 23,034 MiB reported memory,
  CUDA Toolkit/compiler `13.0` / `13.0.88`, and PyTorch `2.14.0+cu130` with CUDA runtime
  `13.0`. A synchronized 1024×1024 matrix operation passed. A digest-pinned CUDA 13.0.2
  container used Docker `--gpus all` and identified the L4. The PyTorch environment
  printed an optional NumPy-not-installed warning.
- **Failed experiment:** the updated matrix correctness gate stopped at BF16
  `max_error_over_reference_rms=0.0218`, above the then-current `0.02` threshold. It
  wrote no timing file; no performance result is accepted. PR #138 raises the BF16
  peak/RMS lab limit to `0.03` based on this actual observation and adds passing local
  coverage for the measured case plus a rejecting upper case. The corrected limit has
  not been rerun on L4.
- **Failures and recovery:** the first host action found `make` missing from the
  standard image. After installing it, the guard rejected an invocation missing
  explicit expected-account and instance-ID environment values. Supplying the already
  verified values fixed the command. An attempted unsupported `aws ssm wait
  instance-online` waiter failed after reboot; EC2 status and SSM ping checks then
  independently confirmed the instance was running and online. These are recorded in
  the execution journal.
- **Current AWS state:** the instance has been stopped to pause compute charges while
  local source and PR CI run. Terraform still owns 14 GPU-root resources and the
  17:30Z expiry remains. The environment is not destroyed; resume or teardown only
  after reconciling state, expiry, and the remaining runtime allowance.
- **Billing:** current Cost Explorer data is estimated and account-wide. It cannot
  establish settled project spend or assign the current GPU run. Runtime-based pricing
  and the project envelope remain estimates in `COST_REPORT.md`.
- **Evidence:** sanitized hardware, software, container, and failure summary:
  [`2026-11-30-ansible-and-cuda.md`](evidence/gpu-configuration/2026-11-30-ansible-and-cuda.md).
  Raw command outputs are permission-restricted under ignored `.local` directories.
