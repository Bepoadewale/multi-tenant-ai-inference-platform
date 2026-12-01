# Validation

## PR #172 gauge-initialization current-head clean-room cycle

**Date:** 2026-12-01, 15:33–15:39 UTC
**Commit:** `74822f43d00791f234fb8d927d3eb59a986477fa`
**Evidence:** GitHub Actions run [46680518866](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46680518866), successful.

All six required CI jobs passed. On a fresh GitHub-hosted Ubuntu 24.04 runner, `local-e2e` passed the repository workflow's clean-room commands, including `make verify` and scoped cleanup. The Python job also passed; the focused tenant helper suite passed 22 tests with Ruff and format checks locally. This validates the gateway gauge initialization, test helper, and local CPU path. It does not exercise the noisy-tenant helper on AWS, the L4, or real vLLM traffic.

## PR #170 tenant-admission-order clean-room cycle

**Date:** 2026-12-01, 13:20–13:26 UTC
**Commit:** `0b44218ae4e21f7d2bbb3423ee79fac7af49c47a`
**Evidence:** GitHub Actions run [46655265644](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46655265644), `local-e2e` job, successful.

On a fresh GitHub-hosted Ubuntu 24.04 runner, the project workflow executed:

```bash
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

All six required workflow jobs passed. The `local-e2e` job confirms each listed step
completed in order, including unconditional project-scoped cleanup. This validates
the changed gateway admission order in the repository's local CPU platform and its
clean bootstrap, demos, checks, and cleanup. It does not exercise AWS, an NVIDIA L4,
or the live cross-gateway request-concurrency helper. Those checks remain outstanding
and are tracked in ticket #170.

## PR #168 project-scoped clean-room cycle

**Date:** 2026-12-01, 12:28–12:34 UTC
**Commit:** `1557816f1f4baa6f8052e39ab76d6eb0d720aab2`
**Evidence:** GitHub Actions run [46646499787](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46646499787), `local-e2e` job, successful.

The fresh GitHub-hosted Ubuntu 24.04 runner completed this repository-scoped sequence:

```bash
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

All six workflow jobs passed. The `local-e2e` job confirms the commands completed in
order, including the workflow's unconditional cleanup. This validates the repository's
local CPU stack and project-scoped cleanup with the PR #168 source present. It does not
execute the EC2-only container GPU visibility helper, use AWS, or demonstrate L4 GPU
behavior. Those live checks remain pending and are tracked in ticket #168.

## PR #95 local clean-room cycle

**Date:** 2026-11-29, 11:08–11:14 UTC
**Commit:** `0cd7acd9fced5d8c5bdd84724c6a21be1d414b90`
**Evidence:** GitHub Actions run [46255752169](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46255752169), `local-e2e` job, successful.

The clean GitHub Actions runner executed these project-scoped commands in order:

```bash
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

All six PR workflow jobs passed. The `local-e2e` job's successful result confirms the
listed commands completed, including the `always()` cleanup step. `scripts/clean-local.sh`
removes only this repository's labeled Compose resources, locally built images, volumes,
and generated `.venv`, `models`, and `.local` paths, then checks that those resources and
paths are absent. The Python CI job also tested the Budget preflight's mocked success and
rejection cases. This is one local CPU clean-room cycle; it does not prove AWS
provisioning, GPU, CUDA, vLLM, or live Budget behavior. The later CostFilters rejection
received focused local regression tests; no second manual clean-room cycle was run.

## PR #155 local clean-room attempt

**Date:** 2026-12-01, 01:17–01:24 UTC

**Commit:** `e3a24d468ab201d73a6c6137d44c33c5de36b4a3`

**Result:** failed during `make bootstrap-local`; PR #155 remains draft.

To avoid changing the checkout's private `.local` Terraform evidence, the current
commit was exported into a new temporary source tree containing tracked files only.
The following sequence began there:

```bash
git archive HEAD | tar -x -C "$CLEANROOM_ROOT"
cd "$CLEANROOM_ROOT"
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

`make install` passed, generated both small ONNX fixtures, and `make bootstrap-local`
built the sandbox image and pulled the Compose dependencies. During concurrent Compose
image exports, Docker Desktop returned `input/output error` while unpacking the shared
Python image layer, including files under pandas. The host filesystem had 15 GiB free
before the run, fell to 116 MiB free during the failed export, and recovered to about
2.1 GiB after a project-specific `docker compose down --volumes --remove-orphans --rmi
local` began removing the images created by this cycle. Docker CLI inventory calls then
timed out, and the scoped teardown did not return after more than six minutes; it was
interrupted. The local lifecycle lock has since disappeared. No AWS call or mutation
occurred.

The smoke, flagship demo, verification, and successful clean-local checks did **not**
run. This is not clean-room evidence and does not satisfy the PR review gate. The
temporary tree may still contain generated `.venv`, `models/`, and `.local/` data.
Those exact generated paths are awaiting owner authorization for deletion under the
local-file deletion rule. Do not retry Docker until its daemon and disk state are
healthy. Before a retry, independently verify the exact project containers, images,
and volumes; use only the repository-scoped cleanup path and repeat the complete
sequence once. No unrelated Docker data may be removed.

### Successful clean GitHub Actions runner cycle

**Date:** 2026-12-01, 01:32–01:38 UTC
**Commit:** `b0e1e2f9ad81a33731393c07776f61dd8f8c3647`
**Evidence:** GitHub Actions run [46554119993](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46554119993), `local-e2e` job, successful.

After the failed macOS Docker attempt above, the PR's clean Ubuntu runner completed
`make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`, `make verify`,
and `make clean-local` in order. Every step passed, including scoped cleanup; the
`local-e2e` job took 6m 9s. All six PR checks passed on this commit. This is a real
clean-room execution of the repository's CPU/local success, failure, and security
demos. It is not proof of local macOS Docker health, GPU behavior, AWS behavior, or
GPU cost. The separate failed macOS attempt and its generated temporary files remain
recorded above; the CI cycle does not clean those local files.

## Dependency-audit baseline repair

**Date:** 2026-11-26
**Scope:** Local dependency and container reproducibility repair. No AWS identity,
cloud resource, GPU, or paid service was used.

The Phase 1 baseline `make verify` passed Ruff and 50 tests, but `pip-audit` found
84 advisory records across seven transitive dependency distributions. The existing
install and gateway image paths did not apply a shared dependency constraint file.
The repair adds `constraints.txt` and applies it to both local development installs
and the gateway image build. The constraints set minimum safe versions rather than
replacing the application's declared dependencies.

Validation commands and observed results:

```console
make install
make verify
docker build -t inference-gateway:dependency-audit -f gateway/Dockerfile .
make clean-local
```

`make install` selected certifi 2026.11.20, filelock 4.3.1, GitPython 3.2.1,
MLflow 3.18.0, OpenTelemetry API 1.45.2, Pillow 13.0.0, and pyasn1 0.6.5.
The container image built successfully on the local arm64 Docker engine. `make verify`
passed Ruff, **50 tests** (one existing Starlette/httpx deprecation warning),
`pip-audit` (`No known vulnerabilities found`; the editable project distribution is
skipped), and Docker Compose configuration validation.

Two full clean-room cycles were completed from project-scoped cleanup. Each cycle
installed dependencies, bootstrapped the local Compose platform, passed `make smoke`
and `make demo-flagship`, passed `make verify`, and ended with `make clean-local`.
During diagnosis, rerunning the flagship sequence on the same populated Redis instance
returned HTTP 429 in `demo-agent-tools`: the earlier demo requests had consumed the
tenant's minute quota. This was not counted as a clean-room pass. A new
`make clean-local`/install/bootstrap reset the state, after which the entire flagship
sequence passed with exit status 0. This establishes that the documented clean start
works and records that repeated cumulative demos on one stateful stack can exhaust
the fixture quota. Expected connection resets during controlled service restarts
remained visible in the demo log; their assertions passed.

The pre-existing `.local/self-service/profiles.db` was moved outside the repository
before cleanup and restored afterward. Final `docker compose ps -aq` returned no
project containers; `.venv` and generated `models/` were absent. The standalone test
image `inference-gateway:dependency-audit` was removed. The restored profile database
remains local user state and is not part of this PR.

This validates dependency installation and the existing CPU/local platform only. It
does not establish NVIDIA, CUDA, vLLM, AWS, GPU inference, performance, or cloud cost
behavior.

## Future Cloud-Pilot Evidence Template

Do not populate this template until a cloud pilot is actually authorized and run.

- Date and commit SHA:
- AWS account alias/ID, region, and expected-account guard:
- Terraform state bucket, lock table, state key, required tags, and budget guard:
- Terraform plan summary and reviewed resources:
- Apply command/result:
- Image digest and runtime versions:
- Bootstrap and readiness results:
- Identity, tenant, policy, secret-delivery, and GitOps evidence:
- Success path, failure/rollback, HA, and bounded-load evidence:
- Metrics, traces, dashboard, alert, and Cost Explorer query results:
- Destroy command/result and provider-side absence checks:
- Explicitly unexecuted adapters/claims:

Validation is local-first. Record hardware, runtime, exact command and result for any benchmark; never infer GPU behavior from the deterministic CPU fixture or fabricate validation.

## Cloud-architecture documentation validation

**Date:** 2026-10-08
**Scope:** CP1 documentation/static-validation slice only. No AWS credentials,
Terraform apply, cloud resource, runtime, or benchmark was used.

```console
node scripts/generate-cloud-architecture.mjs
```

The command regenerated `docs/assets/flagship-cloud-architecture.svg` from a
checked-in source script. The generated diagram and linked cloud architecture,
operations, and production-evolution pages describe an intended CPU-first AWS pilot
and explicitly label it as unexecuted. Runtime clean-room evidence is not applicable
to this documentation-only change.

## Terraform state-bootstrap static validation

**Date:** 2026-10-08
**Scope:** CP2 static validation only. No AWS credentials, plan, apply, or cloud
resource was used.

```console
make terraform-validate
```

Terraform initialized the bootstrap and legacy AWS-contract roots with
`-backend=false`, then validated both successfully. The new bootstrap root defines
repository-specific encrypted/versioned S3 state, DynamoDB locking, required tags,
and an actual-cost budget alert. It was not planned or applied, so its resource names,
provider behavior, and billing remain unexecuted.

## Private AWS runtime-contract static validation

**Date:** 2026-10-08
**Scope:** CP3 static validation only. No AWS credentials, plan, apply, cloud
resource, or billing action was used.

```console
terraform fmt -check -recursive infrastructure/terraform
make terraform-validate
```

The AWS contract root validates a private VPC/EKS CPU node group, immutable ECR
repositories, encrypted RDS PostgreSQL and ElastiCache Redis, versioned private
artifact storage, empty Secrets Manager containers, and an IRSA role whose trust policy
names only `system:serviceaccount:platform:inference-gateway`. Validation cannot prove
AWS provider behavior, deployed network reachability, workload security manifests,
runtime identity, or cost; all remain unexecuted.

## Cloud delivery-contract static validation

**Date:** 2026-10-08
**Scope:** CP4 static validation only. No AWS credential, ECR image push, cluster,
Argo CD instance, ALB, or browser route was used.

```console
make cloud-delivery-validate
```

The command ran Helm lint, rendered the flagship chart, verified the rendered gateway
PDB and service-account hardening, and confirmed the checked-in Argo Application
contract exists. It cannot prove live GitOps reconciliation or cloud availability.

## Cloud operations/automation static validation

**Date:** 2026-10-08
**Scope:** CP5 static validation only. No AWS profile, account, GitHub OIDC role,
workflow dispatch, plan, apply, destroy, or cloud resource was used.

```console
bash -n scripts/pilot-cloud-guard.sh scripts/pilot-cloud-plan.sh \
  scripts/pilot-cloud-apply.sh scripts/pilot-cloud-destroy.sh
```

The shell syntax check covers account guarding and confirmation gates. Existing local
observability/release/remediation evidence defines the intended future cloud drills;
it is not cloud observability, cloud HA, cloud load, cloud rollback, cloud cost, or
cloud teardown evidence.

## Expanded cloud operator-contract static validation

**Date:** 2026-10-08
**Scope:** PR5/PR6 completion work, static only. No AWS resource, account, cloud
credential, workflow dispatch, image push, Kubernetes cluster, or billing query was used.

```console
bash -n scripts/pilot-*.sh
make cloud-delivery-validate
make terraform-validate
```

The repository now has every named pilot command and a runbook describing controlled
success, failure/rollback, HA/PDB, bounded-load, observability, Cost Explorer delay,
and post-destroy evidence. These are reusable contracts, not completed cloud tests.

## Authenticated AWS Terraform plan review

**Date:** 2026-10-08
**Scope:** Read-only plan review against the approved AWS account in `us-east-1`.
No `apply`, image push, state bootstrap, cluster creation, or resource mutation was
performed.

```console
aws sts get-caller-identity
TF_VAR_budget_alert_email=<non-committed address> make pilot-guardrails-plan
make pilot-cloud-plan
```

The identity guard accepted the configured AWS account. The ephemeral backend-free
bootstrap plan proposed **7 to add, 0 to change, 0 to destroy**: an encrypted,
versioned state bucket; public-access block; ownership controls; DynamoDB lock table;
and monthly budget notifications. The ephemeral backend-free runtime plan proposed
**36 to add, 0 to change, 0 to destroy**: private EKS/CPU nodes, VPC/NAT/subnets,
RDS PostgreSQL, ElastiCache Redis, ECR repositories, Secrets Manager containers,
and narrowly scoped IAM/IRSA contracts.

The plans use a temporary local copy with the checked-in S3 backend declaration
removed only because the dedicated state bucket has not been applied yet. The copy is
deleted on exit; it writes no Terraform state and changes no AWS resource. This is
real provider plan evidence, not cloud-pilot execution evidence.

## Temporary public walkthrough clean-room validation

**Date:** 2026-09-30
**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12, Homebrew
`cloudflared`. No cloud account, GPU, Kubernetes cluster, paid API, Cloudflare login,
or named tunnel was used.

Two independent clean-room cycles passed. Each started after `make clean-local` had
removed project resources and ran:

```console
PUBLIC_DEMO_EXIT_AFTER_URL=1 make public-demo
make verify
make clean-local
```

`make public-demo` installed its Python environment, bootstrapped the Compose stack,
ran smoke checks and `make demo-flagship`, then created a temporary Cloudflare Quick
Tunnel to the local operator console and printed the public `trycloudflare.com` URL.
The test-only environment variable exited after the URL was issued, which stopped only
that tunnel; it did not retain credentials or create a named Cloudflare tunnel. The
actual interactive command remains `make public-demo` and waits until `Ctrl-C` stops
the temporary tunnel.

Each `make verify` passed Ruff, **50 pytest tests**, dependency audit, and
`docker compose config --quiet`. After each `make clean-local`, `docker compose ps -aq`
reported no project resources and `.local`, `.venv`, and generated `models/` were
absent. Cycle 2 started only after Cycle 1 teardown. This proves a temporary public
walkthrough of the existing local stack, not persistent hosting, cloud deployment,
enterprise authentication, physical GPU use, or Terraform execution.

## Flagship scenario orchestration clean-room validation

**Date:** 2026-09-30
**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud account,
GPU, Kubernetes cluster, or paid API.

Two independent clean-room cycles passed for the read-only Flagship Scenario view.
Each used the same project-scoped sequence:

```console
make clean-local
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The cumulative demo created real local evidence for the nine linked stages: signed
tenant admission, CPU ONNX inference, governed release, metrics/SLO/cost evidence,
bounded remediation, delegated agent tools, developer self-service, privacy-aware
edge routing, and hardened sandbox execution. The scenario endpoint was asserted by
the packaged Operator Console demo. `make verify` passed Ruff, pytest, dependency
audit, and Compose configuration validation. After each final cleanup, zero project
containers, volumes, or networks remained and `.venv`, `.local`, and generated models
were absent. The scenario view is read-only; it does not seed evidence or bypass
owning service state machines.

## Governed operator-workflow clean-room validation

**Date:** 2026-09-30
**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud account,
GPU, Kubernetes cluster, or paid API.

Two independent clean-room cycles passed for the governed Operator Console workflow
revision. Cycle 1 began after `make clean-local`; Cycle 2 began after Cycle 1 cleanup
verified zero project-labelled containers, volumes, and networks and the absence of
`.venv`, `.local`, and generated `models`.

Each cycle ran:

```console
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The cumulative demo exercised the packaged console's fixed release transitions,
bounded remediation plan/approval/execution path, tenant-bound developer-profile
creation, named hardened sandbox task, and explicit simulated edge offline/online
toggle, in addition to the flagship's normal and failure paths. `make verify` passed
Ruff, pytest, dependency audit, and `docker compose config --quiet`. The final cleanup
after each cycle left zero project containers, volumes, or networks and no `.venv`,
`.local`, or generated model artifacts. The console remains a local BFF demo: it does
not claim enterprise SSO, browser-held platform credentials, arbitrary command
execution, arbitrary URL proxying, physical GPU scheduling, or cloud deployment.

## Cumulative flagship clean-room validation

**Date:** 2026-09-29
**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, GPU, Kubernetes cluster, or paid API.

Two complete project-scoped clean-room cycles passed. Each began from
`make clean-local` and then executed:

```console
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

`make demo-flagship` passed its authenticated inference, shared admission/overload,
weighted routing, metering, observability, backend-unavailable/timeout, restart
recovery, MLflow registry/release, simulated-capacity, request-evidence,
self-service, delegated-tool, remediation, edge-policy, and hardened sandbox child
assertions against the live Compose stack. `make verify` passed Ruff, `42 passed`
pytest tests, dependency audit, and `docker compose config --quiet`.

After each cleanup, `docker compose ps -a` had no project resources and there were no
project-labelled sandbox children, project volumes, `.local`, `.venv`, or generated
model directory. The second bootstrap started only after that first post-cleanup
verification and reran the same full cumulative demo successfully. This validates the
local-first public flagship; it does not claim GPU/vLLM, DCGM, Kubernetes/EKS,
cloud-hosted model, or production sandbox execution.

## Operator Console clean-room validation

**Date:** 2026-09-29

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud account,
GPU, Kubernetes cluster, or paid API.

Two new, independent clean-room cycles passed for the Operator Console revision. Cycle
1 began with `make clean-local`; cycle 2 began only after cycle 1 verified zero
project-labelled containers and volumes and the absence of `.local`, `.venv`, and
generated models. Each cycle ran:

```console
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

`make smoke` asserted both `GET /healthz` and the actual browser page at
`http://localhost:8091/`; the page includes `AI Platform Operator Console`. The
cumulative demo exercised the console's real overview aggregation, fixed release-plan
create/approve/canary/rollback transitions, and fixed hardened sandbox task, alongside
the established flagship success and failure paths. Each `make verify` passed Ruff,
`44 passed` pytest tests (one expected Starlette deprecation warning), dependency audit,
and `docker compose config --quiet`.

Each final `make clean-local` removed only this project's Compose services, project
images, volumes, network, generated models, local identity/state, and virtual
environment. Post-cleanup verification found zero project containers and zero
project-labelled volumes. This demonstrates reproducible local execution of the
Operator Console; it does not claim enterprise browser SSO, production BFF token
exchange, cloud-hosted models, physical GPU scheduling, or Kubernetes/EKS deployment.

## Bounded sandboxed-agent slice

**Date:** 2026-09-29

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, GPU, Kubernetes cluster, or paid API.

A clean local bootstrap, `make smoke`, and `make demo-sandboxed-agent` passed. The
demo sent a five-minute Ed25519-signed delegated agent identity to `sandbox-control`.
The controller accepted only the `fixture_patch` and `containment_probe` task kinds.
The fixture task ran real unit tests and wrote a patch in a disposable child Docker
container. The containment task attempted outbound HTTP and was blocked by
`network=none`. The live response recorded a non-root UID, read-only root filesystem,
dropped capabilities, no-new-privileges, CPU/memory/PID bounds, absent Docker socket,
and absent host bind mounts. Extra `command` input and an unrecognised task kind were
rejected with `422`; no arbitrary command was executed. Prometheus recorded both task
outcomes, child containers and workspace volumes were absent after each task, and the
metadata-only SQLite audit survived an intentional controller restart.

Static validation passed Ruff, `42 passed` pytest tests, and `docker compose config
--quiet`. A second clean container cycle began after `make clean-local` removed every
project Compose container, volume, local image, generated model, `.local` state, and
virtual environment. It then ran `make install`, `make bootstrap-local`, smoke, the
sandbox demo, Ruff, pytest, Compose configuration validation, and `make clean-local`
again. The post-cleanup absence of child sandbox containers/volumes was verified. This
does not claim gVisor, Firecracker, Kubernetes sandboxing, or general arbitrary-agent-
code execution.

## Narrow edge-adapter slice

**Date:** 2026-09-29

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, GPU, mobile/embedded hardware, or paid API.

`make bootstrap-local`, `make smoke`, and `make demo-edge-adapter` passed against the
live Compose stack. The demo verified two independently running device-agent containers
with distinct Ed25519 device identities registered and heartbeated into the edge
control service's SQLite inventory. The simulated `laptop-high` agent ran a real local
CPU ONNX request; the simulated constrained agent used the existing central gateway
only for public traffic. Restricted and `LOCAL_ONLY` requests with no local model
returned `403` rather than invoking fallback. The inventory survived an intentional
`edge-control` restart, while Prometheus observed registration evidence before that
process-local counter reset.

This slice does not claim signed model packages, desired-state reconciliation, OTA,
offline buffering, physical device behavior, NPU execution, or managed fleet control.
Those belong to the standalone hybrid edge project or production adapters. The later
cumulative clean-room evidence above reran this adapter with the full flagship story.

Two separate local container recreations were exercised before recording this result.
The second began after `make clean-local` removed the project containers, images,
volumes, `.local`, generated ONNX models, and virtual environment; it rebuilt the
Compose services, initialized fixture models, passed smoke, and reran the edge demo.
Both runs ended in Ruff clean, `41 passed` pytest results, and valid Compose
configuration. This is slice-level reproducibility evidence; the later cumulative
clean-room section records the final integrated demonstration.

## Developer self-service golden-path slice

**Date:** 2026-09-29

**Source revisions:** `3f26767` (initial implementation) plus the bootstrap/configuration
refresh follow-up on `codex/flagship-developer-self-service`.

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, GPU, paid API, Kubernetes cluster, or external developer portal.

The slice adds `developer-self-service`, a separate FastAPI process and SQLite store.
It is intentionally the narrow request contract a portal or golden-path template would
call, rather than a Backstage replacement. `make demo-self-service` proves all of the
following against the live local stack:

- a signed human `developer.self_service` identity creates a durable, tenant-bound
  `team-search` profile for its assigned `chat-default` alias;
- the returned generated Python client and configuration contain no bearer token,
  tenant override header, Redis credential, runtime credential, or rollout authority;
- supplying the fixture token only at runtime lets that generated client make a real
  request through the gateway to a CPU ONNX target;
- the same tenant/idempotency key replays the same profile, whereas a changed request
  is conflict-protected;
- an unassigned model is denied, another tenant cannot read the profile, and a
  delegated-agent identity cannot create it;
- the profile survives a `developer-self-service` restart; and
- Prometheus observes `inference_gateway_developer_integration_profiles_total` before
  the intentional process restart resets process-local counters.

### Clean-room cycle 1

Starting after `make clean-local`, the following passed:

```console
make install
make bootstrap-local
make smoke
make demo-self-service
make lint
make test
docker compose config --quiet
make clean-local
```

`make test` passed 40 tests; Ruff and Compose configuration passed. Cleanup confirmed
there were no project-labeled containers and no `.local`, `.venv`, or generated model
directory remaining.

### Clean-room cycle 2

After cycle 1 cleanup, the same fresh install/bootstrap/smoke/self-service demo and
static validation sequence passed again. The second generated profile reached real ONNX
inference, exercised the same model/tenant/agent denials and restart recovery, and the
final project-scoped cleanup again left no project containers, `.local`, `.venv`, or
generated models. This validates the slice twice from clean project state; it does not
claim a real Backstage deployment, enterprise identity provider, Kubernetes deployment,
GPU runtime, or cloud-hosted model.

## Flagship integration rule

The evidence below validates the preserved inference core plus the executed model
release and simulated-capacity slices. Each future flagship vertical slice must add its
own commands, external dependencies, success path, failure path and clean-room
evidence before it is listed as executed. The wider integrated flagship demo must be
rerun from clean project state after future slices are connected.

## MLflow registry slice

The first flagship slice was executed locally after the historical inference-core
clean-room evidence below. `make bootstrap-local` started MLflow with a project-scoped
SQLite store and artifacts directory, evaluated two generated ONNX artifacts with
`CPUExecutionProvider`, registered their SHA-256 digests and fixture metrics, and set
`champion` (stable v1) and `candidate` (v2) aliases. `make smoke` checked the MLflow
health and registered model, while `make demo-model-registry` verified the aliases and
recorded digest evidence in `.local/mlflow/registry-evidence.json`.

`make demo-release-control` additionally executed: plan creation from the MLflow
aliases/digest; a denied requester approval; an independent `release.approve` grant;
a Redis-shared 10% canary observed through a second gateway; 100% candidate promotion;
and rollback to the recorded stable MLflow version with live stable-route evidence.
The release store is SQLite-backed and unit tests reject a stale transition.

## Simulated capacity slice

`make demo-capacity` executed the capacity contract through the real local gateway.
Redis atomically accounted for a two-slot `simulated-l40s` pool and per-tenant slot
limits. The scenario proved all of the following:

- a `team-search` request acquired a simulated capacity slot;
- a second concurrent search request was rejected at its tenant capacity limit;
- `team-payments` consumed the other pool slot;
- `team-reporting` waited within the bounded capacity queue and was admitted after a slot released;
- `team-analytics` invoked a model that explicitly permits `CPU_FALLBACK` and returned real ONNX CPU output.

The model policy, pool name, decision, and `simulated_hardware=true` metadata are
reported to the client and Prometheus. `simulated-l40s` is **not** a GPU device,
Kubernetes scheduler result, DCGM metric, or performance measurement.

## Operational-evidence slice

`make demo-operational-evidence` executes a governed canary request, then retrieves
`GET /platform/v1/requests/{request_id}/analysis` with the platform-admin identity.
The evidence record proves all of the following without retaining raw prompt or output:

- the request reached one of the real CPU ONNX targets while the shared canary was active;
- the response/request record carries a real OpenTelemetry trace ID that is queryable
  from Tempo;
- the record captures the active SQLite/Redis release plan and `CANARY` phase;
- the metadata-only record includes token counts, target version, and a Decimal
  calculation from the versioned `local-fixture-2026-09-v1` price fixture;
- the local request SLO is `SATISFIED` for the successful canary-period request;
- a real bounded `chat-timeout-demo` backend failure returns 502, retains its request
  ID and metadata-only record, and evaluates as `VIOLATED` rather than disappearing.

Prometheus was queried for positive
`inference_gateway_estimated_cost_usd_total` and
`inference_gateway_request_slo_evaluations_total{status="VIOLATED"}` values. The cost
and SLO thresholds are explicitly local fixture evidence, not production billing or
production SLO commitments.

## Governed-remediation slice

`make demo-remediation` starts from the healthy local stack and creates a 99% candidate
canary through the existing release-control API. It stops the candidate CPU ONNX runtime
to produce an actual gateway `502` with an `X-Request-ID`, then restores the runtime
before remediation is considered. The separate remediation controller accepts that
metadata-only failed canary request, persists a SQLite incident, creates a SHA-256-bound
rollback plan, denies requester self-approval, accepts a distinct
`remediation.approve` JWT, rechecks exact Redis rollout state and the SQLite release
state, and changes only the canary weights to stable=100/candidate=0.

The demo verifies all of the following:

- a subsequent real request reaches `onnx-stable-v1`;
- the release is `ROLLED_BACK` and the incident is `RESOLVED`;
- the audit timeline contains detection, planning, approval, execution, and verified
  recovery events;
- a restart of `remediation-control` retains the incident and timeline;
- Prometheus scrapes controller incident, plan, action, and verification metrics.

Unit tests additionally prove the cooldown/action budget and stale-plan executor
protection. This local controller has exactly one allowlisted action,
`ROLLBACK_CANARY_TO_STABLE`; it does not execute shell commands or access Docker,
Kubernetes, cloud, model-registry, or tenant-inference credentials.

## Delegated agent-tool governance slice

`make demo-agent-tools` runs the narrow agent authority path against the real local
Compose stack. A five-minute Ed25519 token with `principal_type=agent`, named
delegator, `agent.tools`, `inference.read`, and `remediation.plan` discovers exactly
two HTTP-facade tools: `get_request_evidence` and `plan_canary_rollback`. This is not
an MCP protocol validation; the standalone secure MCP gateway repository remains the
protocol-level reference implementation.

The demo executes and verifies:

- same-tenant, metadata-only request evidence is returned without prompt or completion
  content;
- evidence for a real `team-reporting` request is denied to the `team-search` agent;
- a stopped candidate runtime produces a real failed canary request;
- the agent creates a bounded, durable rollback plan but receives `403` when attempting
  approval or execution;
- distinct remediation-approver and platform-admin identities approve and execute the
  plan; subsequent real ONNX traffic reaches stable v1;
- Prometheus records allowed tool calls, and the agent-tools service restart retains the
  SQLite audit whose arguments are SHA-256 hashes only.

The Compose fixture sets the remediation cooldown to one second so independent local
demos can execute sequentially. The controller default remains 30 seconds when the
environment value is absent; action-budget and cooldown enforcement remain tested.

### Slice clean-room evidence

On 2026-09-28, the delegated-agent path was run twice after project-scoped cleanup.
Each cycle started from absent project containers, network, volumes, `.local`, and
`.venv`; ran `make install`, `make bootstrap-local`, `make smoke`, and
`make demo-agent-tools`; then checked lint/tests/Compose configuration and ran
`make clean-local`. Both final cleanups confirmed no Compose resources with the
`multi-tenant-ai-inference-platform` label and no `.local` or `.venv` remained.
This validates the new slice's clean bootstrap/teardown behavior. The future integrated
flagship clean-room run remains a separate P0 item and must repeat all slices together.

## Governed-remediation clean-room validation

**Date:** 2026-09-28

**Source revision:** `2f7afbd` (implementation); final documentation is committed with
the same slice.

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, paid API, physical GPU, vLLM runtime, or Kubernetes cluster.

### Cycle 1

Starting after `make clean-local`, this full cumulative sequence passed:

```console
make install
make bootstrap-local
make smoke
make demo-local
make demo-overload
make demo-routing
make demo-metering
make demo-observability
make demo-failure
make demo-timeout
make demo-recovery
make demo-model-registry
make demo-release-control
make demo-capacity
make demo-operational-evidence
make demo-remediation
make verify
make clean-local
```

`make verify` passed Ruff, 35 pytest tests, `pip-audit --skip-editable`, and
`docker compose config --quiet`. Post-cleanup checks confirmed that no project Compose
containers, volumes, `.local`, or `.venv` remained.

### Cycle 2

After Cycle 1 cleanup, a second clean bootstrap passed:

```console
make install
make bootstrap-local
make smoke
make demo-local
make demo-release-control
make demo-capacity
make demo-operational-evidence
make demo-remediation
make verify
make clean-local
```

The second run used new project-scoped Redis, MLflow, SQLite, identity, and ONNX
fixture state. It again ended with no project-owned runtime resources, `.local`, or
`.venv`. This validates reproducibility of the cumulative slice without relying on
leftover action-budget state.

## Operational-evidence clean-room validation

**Date:** 2026-09-28

**Source revisions:** `e72c8e8` (implementation) and `a02c154` (initial documentation);
final evidence wording was committed after both cycles.

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No cloud
account, paid API, physical GPU, vLLM runtime, or Kubernetes cluster.

### Cycle 1

Starting from `make clean-local`, the following passed:

```console
make install
make bootstrap-local
make status
make demo-local
make demo-overload
make demo-routing
make demo-metering
make demo-observability
make demo-failure
make demo-timeout
make demo-recovery
make demo-model-registry
make demo-release-control
make demo-capacity
make demo-operational-evidence
make verify
make clean-local
```

`make verify` passed Ruff, 32 pytest tests, `pip-audit --skip-editable`, and
`docker compose config --quiet`. The operational demo observed a real canary trace in
Tempo, positive estimated-cost and violated-SLO metrics in Prometheus, then rolled the
canary back to stable. Cleanup removed only project Compose resources, volumes,
generated models, local identity, MLflow/release state, and virtual environment.

### Cycle 2

After Cycle 1 cleanup, a second clean bootstrap repeated the same command sequence,
including all core/release/capacity demos, `make demo-operational-evidence`,
`make verify`, and `make clean-local`. It passed with the same evidence boundaries.
Post-cleanup verification confirmed no project Compose resources, `.local`, or `.venv`
remained. This is a second clean bootstrap, not a run against cached project state.

### Deterministic-demo follow-up

After CI exposed two timing hazards in the first demo revision (probabilistic candidate
selection and a Prometheus scrape race), the demo was changed to correlate any request
made during the active canary and to poll both evidence metrics with bounded timeouts.
Two additional clean starts on 2026-09-28 then passed
`make install`, `make bootstrap-local`, `make smoke`,
`make demo-operational-evidence`, and `make clean-local`; the first also passed
`make verify`. Both final cleanups confirmed the project left no Compose resources,
`.local`, or `.venv` behind.

## Expanded clean-room validation

**Date:** 2026-09-28

**Source revision:** `37c0da0` (`feat: add shared simulated capacity admission`).

**Environment:** macOS, Docker Desktop, Docker Compose, Python 3.12. No GPU, cloud
account, or paid API. The project-specific `make clean-local` command confirmed an
empty Compose project and absent `.local` state before each cycle and after each final
cleanup.

### Cycle 1

```console
make install
make bootstrap-local
make smoke
make demo-local
make demo-overload
make demo-routing
make demo-metering
make demo-observability
make demo-failure
make demo-timeout
make demo-recovery
make demo-model-registry
make demo-release-control
make demo-capacity
make verify
make clean-local
```

Passed. The stack bootstrapped MLflow, release control, two gateways, Redis, two CPU
ONNX targets, OpenTelemetry Collector, Tempo, Prometheus, and Grafana. All success and
failure demos passed. `make verify` passed Ruff, 27 pytest tests, `pip-audit
--skip-editable`, and `docker compose config --quiet`. Cleanup removed all
project-owned containers, volumes, network, generated identities/models, local MLflow
and release data, and the virtual environment.

### Cycle 2

Cycle 2 began after Cycle 1 cleanup with the exact same commands. It passed the same
stack bootstrap, release, capacity, failure/recovery, and verification evidence; its
final cleanup again left no project Compose resources or `.local` files. This is a
second clean bootstrap proof, not a reused running environment.

## Clean-Room Validation

**Date:** 2026-09-21

**Source revision:** `8d4b6e5` (`docs: record local completion evidence`).

**Environment:** macOS, Docker Desktop Engine 29.0.1, Python 3.12, Docker Compose. No GPU, cloud account, or paid API.
**Services:** two FastAPI gateways, two ONNX Runtime CPU targets, Redis 7.4, OTel Collector 0.120.0, Tempo 2.7.1, Prometheus 3.2.1, Grafana 11.5.1.

### Cycle 1

Starting state was created with `make clean-local`. An unrelated `redis:7.4-alpine` sentinel container was running to test cleanup isolation.

```console
make install
make bootstrap-local
make smoke
make status
make demo-local
make demo-overload
make demo-routing
make demo-metering
make demo-observability
make demo-failure
make demo-timeout
make demo-recovery
make verify
make clean-local
```

All commands passed. The successful path returned real CPU ONNX classifier output and SSE; shared quotas/overload returned 429; routing reached the candidate target; metering excluded raw inputs; Prometheus and Tempo contained generated traffic; unavailable and slow backends returned bounded 502 responses; usage survived a gateway restart. `make verify` passed Ruff, 20 pytest tests, pip-audit, and Compose configuration. Cleanup removed project Compose resources, volumes, generated model, generated identity, and virtual environment. The unrelated sentinel remained running.

### Cycle 2

After cleanup, the project was recreated without using project-owned containers, volumes, models, credentials, or virtual environment:

```console
make install
make bootstrap-local
make smoke
make status
make demo-local
make demo-timeout
make clean-local
```

All commands passed. The second bootstrap returned real ONNX output and an explicit bounded timeout failure; final cleanup again removed only project-owned resources. This is local platform-flow evidence, not GPU, vLLM, quality, throughput, or cloud evidence.
## Lifecycle concurrency guard

`bootstrap-local` and `clean-local` use a project-local lifecycle lock. A second
bootstrap or cleanup fails clearly while the first is active, rather than allowing
overlapping Compose operations to leave stale project state. The lock records its
owner PID; an interrupted owner leaves a stale lock that the next project lifecycle
command safely reclaims. The lock does not affect other Docker Compose projects.

## PR #57 Ansible host-preparation clean-room evidence

**Tested head:** `4795f12b153b9fdebe48395d852518eb58a02511`.
**GitHub Actions run:** [46045068200](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46045068200).
**Environment:** fresh GitHub-hosted Ubuntu 24.04 runner. This was the repository's
local CPU Compose path; the job had no AWS credentials and used no L4 hardware.

The `local-e2e` job completed this exact sequence:

```bash
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The project installed, bootstrapped its local services, passed smoke and flagship
success/failure demonstrations, completed verification, and ran scoped cleanup. The
workflow log confirms it removed only this repository's Compose resources, locally
built images, volumes, and generated artifacts. All six required jobs passed.

This validates the local CPU platform and CI parsing for the Ansible package as it
existed at that head. It does not execute Ansible against Ubuntu, install a GPU driver,
or validate check mode or reboot behavior on EC2. The current PR follow-up changes
check-mode and post-reboot task gates; they need validation on the updated PR head.

## Operator-console drill-down and model-observability clean-room validation

**Date:** 2026-09-29

**Starting state:** Docker Desktop was reset to zero containers, images, and volumes.
The repository's `.venv`, `.local`, and generated `models/` artifacts were removed by
the initial project-scoped cleanup.

The following documented default-path sequence completed successfully:

```console
make clean-local
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The clean bootstrap built the local Compose stack from no Docker images. `make smoke`
and `make demo-flagship` completed before `make verify`; the latter completed Ruff,
pytest, dependency audit, and Compose configuration validation. The final
`make clean-local` ran only after those preceding commands succeeded and left zero
project-labelled containers, volumes, or networks, with no `.venv`, `.local`, or
generated `models/` directory. The cycle therefore exercised the fixed
Prometheus-backed model detail endpoint and its Grafana dashboard configuration as
part of the flagship stack.

The second independent cycle began only after that teardown. It repeated the exact
same sequence from a clean project state, including a rebuild of the project Compose
images, live smoke checks, the full flagship demo, and verification. Its final cleanup
again left zero project-labelled containers, volumes, or networks, with `.venv`,
`.local`, and generated `models/` absent. Both cycles therefore validate the packaged
operator-console drill-downs and fixed Prometheus-backed model observability without
depending on prior project state.

## PR #56 host release-controller clean-room validation

**Initial tested head:** `ad106997d7848f4ea4d319ed70db8a32dcdb4d53` on
2026-11-27. **GitHub Actions run:** [46039778508](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46039778508).

All five required checks passed. The single fresh-runner `local-e2e` job executed:

```console
make install
make bootstrap-local
make smoke
make demo-flagship
make verify
make clean-local
```

The job installed the project environment, bootstrapped local services, passed smoke
and flagship demos, passed the repository verification suite, then ran project-scoped
cleanup successfully. This demonstrates reproducibility of the existing local CPU
platform with the controller code present; it does not test controller commands
against a live model, AWS, or a GPU.

After this run passed, review found that the host controller treated float `1.0` as
equal to the required integer tensor-parallel size. The validator now rejects
non-integer types and has a regression test. This is a material configuration-safety
fix. A later review found `manifest-from-report` needlessly initialized host state and
raised `AttributeError`; the command now creates a host controller only for operations
that use it, and a regression test generates a manifest without host access. Updated
head `473db1cee7fa0aacb826d7a6e94fbf020c7c9c74` passed all five required jobs,
including another local CPU end-to-end job, in run
[46105533251](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46105533251).
No host model release, AWS action, or GPU behavior was exercised.

## PR #159 cancellation-counter parser clean-room validation

**Head:** `df14cf248714351a42a71c78e1ed0c86a5a843e8`. **GitHub Actions run:**
[46583524938](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46583524938).

All six required jobs passed, including the fresh-runner `local-e2e` job. That job ran
`make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`, `make verify`,
and `make clean-local` in order. The project-scoped cleanup passed. The Python job also
passed the focused test and repository suite; the independent local focused run passed
seven tests for the parser, including label-order and escaped-value cases. Ruff and docs
link validation passed locally.

This proves the existing local CPU platform's clean bootstrap, demos, validation, and
scoped cleanup with the parser change present. It does not prove live GPU cancellation;
that bounded host helper rerun and post-cancellation inference remain outstanding.

## PR #172 noisy-tenant helper clean-room validation

**Head:** `72c4a089eb07b0fe6734dcdbb5503a341017ca30`. **GitHub Actions run:**
[46666467346](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46666467346).

All six required jobs passed on this head. The fresh Ubuntu 24.04 `local-e2e` job
completed `make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`,
`make verify`, and `make clean-local`; cleanup removed only the repository-scoped
Compose resources, images, volumes, and generated artifacts. This is the required
project-scoped CI clean-room cycle for the helper source. It validates the local CPU
platform and does not execute the noisy-tenant helper against AWS, Redis on the L4,
or GPU inference. The live noisy-tenant gate remains open.

The documentation record was added in a follow-up commit. The resulting current PR
head `8b5fe9bb2344ffb06cf6d5ba62493146bf98da7c` also passed all six checks, including
a second fresh-runner `local-e2e` clean-room cycle, in run
[46668274457](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46668274457).
That run executed the same six commands above and confirms the validation-ledger
update itself did not invalidate the clean-room result. It still does not exercise
AWS or the live noisy-tenant helper.

## PR #172 temporal-overlap revision clean-room validation

**Head:** `0b6f05f529db0d928376b5345ca930d0c3bd904c`. **GitHub Actions run:**
[46675904491](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46675904491).

All six required jobs passed. The fresh Ubuntu 24.04 `local-e2e` job completed
`make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`,
`make verify`, and `make clean-local`, including project-scoped cleanup. This validates
the temporal-overlap helper source and documentation in the local CPU environment.
It does not execute the helper against AWS, the L4, or real model traffic; the live
overlap test remains pending.

## PR #190 route-rejection and drill alignment validation

**Head:** `1e24320973555286c763e4b8aa323ecffb112390` (code change; the ledger entry follows in a documentation-only commit).

- Local CPU clean-room on the developer machine, run from a clean state: `make clean-local`,
  `make install`, `make bootstrap-local`, `make smoke`, `make demo-failure`, `make verify`,
  `make clean-local`. All passed. `demo-failure` reported an explicit 502 for an unavailable
  candidate backend with no retry loop. The first `make bootstrap-local` attempt failed only
  because `clean-local` had removed the generated `.venv`; `make install` restored it.
- Full `pytest` run: 392 passed, 2 skipped. `ruff check` passed. Gateway tests cover the
  three pre-dispatch rejection paths and the drill's expected-status, metric-delta and
  request-ID checks.
- CI on the PR head: all six required jobs passed, including a fresh Ubuntu `local-e2e`
  clean-room cycle.
- Scope limit: this validates the local CPU platform and the drill's unit-level logic. It does
  not execute the live GPU drill. The live drill needs a separately approved GPU run after this
  code is deployed to the host.
