# Repository Audit — Single-L4 Project Baseline

**Audited revision:** `c8f02ed`, 2026-11-26.  
**Scope:** direct source, test, container, Terraform, observability, CI, docs, and recorded evidence inspection.  
**Outcome:** strong local CPU control-plane baseline; no EC2 GPU execution profile exists in this revision.

This is a snapshot of the audited starting revision. Later source changes and their
validation are recorded in the dated follow-up section at the end of this file.

## Existing components and evidence

| Capability | Source inspected | What exists | Evidence / boundary |
| --- | --- | --- | --- |
| FastAPI gateway and OpenAI-shaped chat | `gateway/src/inference_gateway/api/main.py`, `models.py`, `services/gateway.py` | Chat completions, model listing, admin views, metrics, streaming response. | Local API and 50-test baseline passed, but current inference target is CPU ONNX. |
| Signed caller identity | `auth/service.py`, `auth/admin.py`, `gateway/tests/test_jwt_auth.py` | Ed25519 JWT validation checks signature, issuer, audience, expiration, tenant, and roles; tenant comes from authenticated claims, not a request header. | Direct unit tests passed; local fixture-token mode also exists. No external identity provider is integrated. |
| Tenant and model catalog | `catalog/store.py`, `models.py` | Static tenant/model assignments and request/token/concurrency/daily quotas; model targets can receive backend URLs through environment variables. | Good lab fixture, not dynamic multi-customer catalog administration. |
| Shared admission | `limiting/redis_service.py`, `limiting/redis_lua.py`, `limiting/service.py` | Redis Lua atomically checks request/token/concurrency/daily limits and bounded queue; Redis admission errors return 503. A local in-memory implementation supports tests. | Existing demos/tests document Redis behavior across two gateway replicas. Admission uses estimated prompt words plus requested output, not tokenizer counts. |
| Prompt and context bounds | `models.py`, `services/gateway.py`, `catalog/store.py`, `backends/vllm.py` | API restricts output `max_tokens` to 1–2048 and requires at least one message, but message content has no size/token limit. Model metadata has `max_model_len=8192` defaults that the gateway does not enforce. The estimate counts whitespace-separated words and adds requested output. | A long prompt can exceed model context or consume VRAM before policy rejects it. Add tokenizer-aware input/context bounds and ensure prompt+output fits the pinned runtime's context before admission. |
| Token reconciliation and leases | Same limiter files, `redis_lua.py` | Gateway calls `release(tenant, actual_tokens)`, but the Redis release script ignores `actual_tokens` and only decrements the tenant's active counter. Minute request/token sorted sets expire after 60 seconds. The daily estimated-token counter receives a 24-hour TTL that is reset by each admission; usage is not reconciled, and this behaves like a sliding key lifetime rather than an exact rolling daily token ledger. The active counter has no expiry or per-request lease; a crashed gateway can strand capacity indefinitely. The in-memory limiter also does not reconcile actual usage. | Before GPU traffic, use an identified reservation with a crash-safe lease, reconcile actual vLLM prompt/output usage against estimates exactly once, and define/test a true rolling or calendar daily quota. Ensure cancellation, backend errors, telemetry failures, and Redis outages cannot leak or double-release reservations. |
| CPU ONNX runtime | `backends/onnx.py`, `gateway/src/inference_gateway/api/runtime.py`, `gateway/tests/test_onnx_runtime.py`, `test_runtime_api.py` | Real local ONNX Runtime inference and OpenAI-shaped/SSE API for deterministic fixture models. | Executed historical clean-room evidence and current 50 passing tests. Preserve as regression path. |
| vLLM adapter | `backends/vllm.py`, backend selection in `services/gateway.py` | HTTP adapter sends chat messages, max tokens, temperature, stream flag; backend health calls `/health`; vLLM is selected when a target has a backend URL. | No test file specifically covers `VllmBackend`, no real vLLM process or GPU execution, no model revision/image pinning or vLLM deployment profile in Compose. |
| vLLM transport lifecycle | `backends/vllm.py`, `services/gateway.py` | Builds a new `httpx.AsyncClient` for each completion or stream. Non-streaming uses target/global timeout; streams are not retried after output begins. Streaming parses `data: ` lines and content deltas; there is no dedicated lifecycle test for upstream disconnect, client cancellation, malformed event, or timeout on a real-compatible fixture. | Check connection pooling and bounded transport behavior under measurement. Add deterministic mock-server tests for timeout, partial stream failure, disconnect, cancellation propagation, and cleanup before using live model traffic. |
| Streaming usage and timing | `backends/vllm.py`, `services/gateway.py`, `observability/metrics.py` | The adapter yields content strings only and discards any final OpenAI-compatible usage chunk. The gateway increments completion usage once per emitted content chunk (a chunk may contain zero, one, or multiple model tokens), initializes streamed `total_tokens` to zero despite setting a prompt estimate, and records fixed `2.0 ms` TTFT. Non-streaming returns total backend wall time in the field named TTFT even though the adapter comment says true TTFT is unavailable. Streaming exceptions/cancellation run cleanup in `finally`, but do not create a terminal usage record/outcome. | Add tests for usage-enabled SSE final chunks, token accounting, first-content timing, partial/failed streams, client disconnect, and reservation cleanup. Keep TTFT null unless measured at first generated content; distinguish backend duration from TTFT. |
| Capacity policy | `capacity/`, `catalog/store.py`, `gateway/tests/test_capacity.py` | Redis/in-memory accounting admits, queues, rejects, or allows explicit CPU fallback for a simulated GPU pool. | Documentation and API name this simulated. It performs no hardware scheduling; do not relabel as physical GPU allocation. |
| MLflow/release control | `release/`, `api/release.py`, `scripts/register_mlflow_models.py`, `gateway/tests/test_release_store.py`, `test_model_artifacts.py` | Local ONNX artifacts, digests, fixture evaluation, immutable plans, independent approval, rollout weights, rollback. | Executed local ONNX release evidence. No LLM quality evaluation, GPU-backed candidate, or real vLLM rollout was found in the audited source. One L4 points toward sequential release and reload. |
| Application telemetry | `observability/metrics.py`, `observability/tracing.py`, `observability/*` | Prometheus request/token/cost/latency/TTFT/queue and release/remediation metrics; OpenTelemetry traces; local Prometheus/Grafana/Tempo stack. | Existing local gateway telemetry is real; GPU/DCGM/vLLM values are not present in the local Compose service path. Review tenant metric-label cardinality for larger use. |
| Dashboards | `dashboards/gateway.json`, `dashboards/gpu.json`, `observability/grafana-dashboards.yaml` | Gateway and GPU dashboard JSON definitions. | GPU dashboard contains DCGM and vLLM expressions but no checked local scrape target/exporter; treat as a proposed dashboard until populated with live metrics. |
| Local containers | `docker-compose.yml`, `gateway/Dockerfile`, `requirements-container.txt` | Multi-service CPU demo with Redis, MLflow, gateway replicas/runtimes, OTel, Tempo, Prometheus, Grafana, and control services. | `docker compose config --quiet` passed. No NVIDIA runtime, vLLM container, GPU profile, or standalone Compose stack was found. Current service exposures are for local development; redesign network binding before EC2. |
| Existing Terraform | `infrastructure/terraform/bootstrap/`, `infrastructure/terraform/environments/aws/`, `modules/gpu_nodes/` | Bootstrap state/budget contract and AWS EKS/private-managed-services contract. The `gpu_nodes` module only contains a boolean enabled output, not EC2 resources. | `make terraform-validate` passed both roots with backend disabled. Historical authenticated plan was read-only and proposed EKS/RDS/ElastiCache/NAT, which must not be deployed for this goal. |
| Kubernetes/vLLM contract | `platform/kubernetes/vllm-gpu-deployment.yaml`, `runtimes/vllm/values.yaml`, Helm/Karpenter/Autoscaling files | GPU Operator, Karpenter, KEDA and vLLM manifest examples. The vLLM manifest uses `vllm/vllm-openai:latest` and a Llama 3.2 model. | Not deployed. Keep this future EKS contract separate; the EC2 path needs immutable version/image/model pins. |
| CI/CD | `.github/workflows/ci.yml`, `.github/workflows/aws-pilot-oidc.yml`, `.github/PULL_REQUEST_TEMPLATE.md`, `constraints.txt` (PR #31) | PR/push local lint, tests, dependency audit, Compose, Terraform/Helm static checks, Docker scan/SBOM, local end-to-end; a separate manually gated EKS-oriented AWS workflow. PR #31 applies shared dependency minimums to local and gateway image installs. | Main baseline audit failure is repaired on PR #31; local checks and clean-room passed, and both required GitHub workflow runs passed. No paid GPU job should run on normal PRs. Do not reuse EKS workflow for EC2 without a separately gated design. |
| Historical project evidence | `docs/governance/VALIDATION.md`, `docs/governance/IMPLEMENTATION_STATUS.md`, `PROJECT_STATUS.md`, `DEFINITION_OF_DONE.md` | Two clean-room local CPU cycles and static/read-only AWS planning evidence; explicit GPU/cloud boundary. | Historical evidence remains valuable but does not satisfy GPU, CUDA, inference, incident, cost, or teardown gates. |

## Baseline command results

See [`../governance/VALIDATION.md`](../governance/VALIDATION.md) for exact results. The baseline on `main` showed lint pass, 50 passing tests and one dependency deprecation warning, then dependency audit fail with 84 advisory records across seven transitive distributions; Compose config passed when separated, and Terraform validation and cloud delivery static validation passed. On PR #31, the shared constraints made the local audit pass, and its fresh local clean-room sequence passed. Both required PR workflow runs passed Python, manifests, supply-chain, and local end-to-end checks. Human review and merge remain open.

## Integration plan derived from the audit

1. Keep CPU ONNX and local controls as the default and regression suite.
2. Add an independent `infrastructure/terraform/environments/gpu-ec2/` root. Do not edit the EKS deployment into an EC2 implementation or launch it.
3. Add a distinct single-host GPU deployment profile with pinned vLLM image/model artifacts and internal-only services; do not publish Redis/MLflow/Grafana/Prometheus/Tempo or the model endpoint publicly.
4. Add an explicit runtime/model target configuration and test selection, health/readiness, streaming usage, cancellation, error, Redis reservation/reconciliation, and fail-closed behavior before real use.
5. Establish tokenizer-aware accounting or clearly separate reserved estimates from true measured usage. Use vLLM-reported usage when available; for streaming, collect a final usage chunk or a documented server-side token metric instead of equating network chunks with tokens.
6. Track concurrency as a releasable reservation with crash recovery/expiry. Do not leave a permanent active-count key after a worker failure.
7. Add GPU exporters and dashboards only once real scrape labels and metrics are verified. Keep prompts and completions out of telemetry.
8. Use existing local release machinery only where artifact/evaluation semantics fit LLMs; default to sequential model reload because one L4 may not hold two candidates.
9. **Done on PR #31; review pending.** Correct the dependency audit failure in a separate focused change, add shared constraints for local and container installs, and run repository-required clean-room evidence.

## Phase 1 remaining work

This pass audited the request/admission/stream path and principal cloud contracts but is not a line-by-line security review of every unrelated service. Current AWS/NVIDIA/PyTorch/vLLM docs provide a candidate Ubuntu 24.04/driver/CUDA route, not a tested compatible pin; see [`RESEARCH_NOTES.md`](RESEARCH_NOTES.md). Initial official references for Triton, DCGM, observability, Redis, MLflow, and evaluation are now recorded; verify exact product versions and artifacts immediately before each implementation. The preliminary full-resource estimate is in [`COST_REPORT.md`](COST_REPORT.md); refresh exact rates, tax profile, account-wide transfer, and Terraform plan before any cloud authorization. A read-only AWS quota refresh on 2026-11-28 returned 4.0 applied On-Demand G/VT vCPUs and `CASE_CLOSED` request history with desired value 4.0. Do not create a duplicate request. The numeric quota check is sufficient on paper for one `g6.xlarge`, but it does not reserve capacity or authorize a launch.

## Historical follow-up source inspection — streaming usage package

At the PR #33 implementation point, the baseline observations above were rechecked
while preparing the gateway's LLM integration. That package made the vLLM adapter
request its final streaming usage chunk, passed measured usage to the gateway, emitted
a usage-only OpenAI-compatible chunk only when requested, and measured time to first
content. Later packages added tokenizer preflight, usage reconciliation, and finish
reason propagation; see the current-state section below.

This is local software evidence only. It does not prove real vLLM compatibility,
tokenizer-accurate estimates for non-vLLM backends, or GPU execution. See ticket #33
and the execution journal for the original tests and remaining admission-control gaps.

## Current gateway contract — source through PR #114

The following supersedes the dated initial-audit gaps above for the current source:

- When a model is configured for the vLLM runtime, the gateway admits request rate and
  concurrency before calling the private vLLM `/tokenize` endpoint. It bounds request
  size, checks the tenant input-token limit, checks prompt plus output cap against the
  configured/server context limit, then reserves the measured prompt count plus
  requested output tokens before inference. Tokenizer failure fails closed.
- The CPU ONNX and mock paths keep a whitespace-word estimate. That is only a fallback
  estimate; it is not equivalent to the model tokenizer.
- vLLM's measured usage is carried through normal and streaming responses and
  reconciled against the reservation once. If actual usage is unknown, the conservative
  reservation remains in the quota window. Redis request leases bound stale active
  concurrency after process failure; the Redis outage and recovery behaviors have
  mocked and disposable-local-Redis test evidence.
- Streaming time to first content is measured from the request start. Non-streaming
  responses do not claim true time to first token. Stream errors and cancellation are
  recorded as outcomes, and cleanup runs in `finally`.
- PR #114 added backend completion and stream finish-reason fields. The gateway
  forwards vLLM's reason and sends the final choice chunk before optional usage and
  `[DONE]`; successful string-stream backends receive the `stop` fallback.

These behaviors are covered by local tests and GitHub CI, including the single local
clean-room workflow in PR #114. This does not prove compatibility with the pinned live
vLLM release, real model tokenization, GPU execution, GPU memory behavior, or
multi-tenant behavior under actual L4 load. Verify those during the authorized GPU
batch. See tickets #33, #35, and #114.
