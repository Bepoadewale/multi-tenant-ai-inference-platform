# Roadmap

## Flagship evolution

The completed milestones below are the preserved inference core. The next milestones
are additive vertical slices, each requiring real local execution and a failure path:

- [x] F1 MLflow-backed registry, evaluation, verified canary, approval and rollback.
- [x] F2 simulated-GPU capacity/admission policy: Redis-shared allocation, bounded queueing, tenant rejection, and CPU fallback; no physical GPU claims.
- [x] F3 request/release/SLO/estimated-cost correlation.
- [x] F4 governed incident/remediation and verification.
- [x] F5 delegated agent tools and developer self-service requests.
- [x] F6 narrow edge adapter: signed device registration, durable local inventory,
  compatible device local ONNX, constrained-device public fallback, and privacy/LOCAL_ONLY denial. Hardware profiles are simulated; OTA/fleet rollout remains separate.
- [x] F7 bounded sandboxed agent execution: short-lived delegated identity, named task
  contract, real hardened disposable Docker child, patch/containment proof, durable
  metadata-only audit, cleanup, and restart recovery.
- [x] F8 integrated clean-room success and rollback demonstration: two full
  bootstrap → smoke → `demo-flagship` → verify → safe-cleanup cycles passed on
  2026-09-29.
- [x] F9 controlled public walkthrough: two clean-room `make public-demo` cycles
  issued temporary credential-free Quick Tunnel URLs on 2026-09-30. This is not
  persistent hosting or cloud deployment.

- [x] M1 gateway, deterministic mock test backend, real CPU ONNX Runtime local backend, OpenAI-compatible chat/streaming, and tests.
- [x] M2 authenticated fixture identity, tenant authorization, quotas, metering.
- [x] M3 vLLM runtime configuration and Kubernetes/Helm contracts.
- [x] M4 aliases, weighted routing, healthy backend behavior.
- [x] M5 Prometheus metrics, provisioned local dashboard, and OTLP export to Tempo for generated traffic.
- [x] M6 benchmark/load client and report artifacts.
- [x] M7 KEDA inference-demand scaling contract.
- [x] M8 GPU scheduling/DCGM/GPU Operator documentation and manifests.
- [x] M9 canary/rollback design.
- [x] M10 usage/cost/capacity API design.
- [x] M11 opt-in AWS GPU Terraform contract.
- [x] M12 security, failure-mode, interview documentation.
- [x] Production contracts: vLLM adapter, Redis Lua admission contract, strong admin endpoint guard, streaming semantics, and API tests.
- [ ] Environment-dependent hardening: OIDC/JWKS, live Redis/PostgreSQL/outbox, vLLM adapter integration tests, live GPU benchmarks, GitOps controller, Karpenter implementation.
- [ ] Terraform-managed real-workload pilot: protected remote state, one time-boxed
  GPU runtime, measured evidence, Terraform destroy, and provider-side teardown
  verification.

## Before the first real cloud/GPU pilot

These are deliberately deferred until a real workload pilot is being prepared. They
must be implemented through Terraform-managed lifecycle work, not manual cloud setup.

- [ ] Restructure Terraform into pilot-focused modules with protected remote state,
  plan review, least-privilege roles, and project-scoped destroy.
- [ ] Add a **local → GPU VM → EKS** reference architecture diagram that identifies
  what has been executed at each stage.
- [ ] Replace the CPU-fixture runtime table with a real-runtime compatibility matrix
  for vLLM, Triton, and SGLang.
- [ ] Add a benchmark-report format populated only with measured GPU results and the
  command, hardware, runtime, model, concurrency, and limitations.
- [ ] Publish a cloud deployment runbook covering Terraform plan, apply, smoke,
  rollback, destroy, and cost review.

## After the first production deployment

Do not turn design intent into production claims before the following evidence exists:

- [ ] Replace planned runtime support with tested versions and environments.
- [ ] Publish measured benchmark charts and capacity limits.
- [ ] Add production screenshots and authenticated-console workflow evidence.
- [ ] Add operational SLO/error-budget reporting based on real workload data.
- [ ] Document actual incident, rollback, cost, and Terraform-teardown evidence.
- [ ] Update the production-readiness page from design intent to measured facts.

## Proposed single-GPU performance stages

The recorded L4 lab is distinct from the unexecuted flagship AWS pilot. The following is planned work, not a new benchmark result.

1. Link the existing single-L4 run, benchmark, cost and teardown evidence in a concise performance case study.
2. Reproduce a baseline using a pinned model, runtime, hardware, prompt/output distribution and concurrency; record time to first token, inter-token latency, throughput, latency percentiles, errors, GPU memory and utilisation.
3. Change one factor at a time, such as concurrency or batching; repeat measurements and compare throughput at a stated latency target. Publish unsuccessful and inconclusive experiments.
4. Compare vLLM with SGLang only if both support the same model, hardware and measured workload. Assess quantisation quality alongside memory and speed if quantisation is tested.
5. Record actual cost per completed unit of work, exclusions, teardown and provider-side absence evidence. Set a budget and time limit before a separately authorized paid run.

One GPU does not establish multi-GPU or multi-node performance. CPU fixtures and estimates must remain clearly labelled.
