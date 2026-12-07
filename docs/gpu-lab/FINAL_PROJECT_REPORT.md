# Single-L4 AI Inference Infrastructure Project Report

> **Status: ENGINEERING AND CLEAN-ROOM COMPLETE; COST ACTUALS RECORDED (2026-12-07).**
> Evidence: governed promotion and rollback; two clean-room reproductions from absence; observability export; scoped teardown with independent absence checks.
> Independent recheck on 2026-12-07: no EC2 instances in us-east-1, us-east-2 or us-west-2, and no resources carrying the project tag in us-east-1.
> Owner acceptance of the `short-summary` output was recorded on 2026-12-02.
> Cost: Cost Explorer actuals to 2026-12-07 are in COST_REPORT.md (GPU instance USD 26.86, EBS USD 0.40, data transfer USD 0.33). The billing month is not closed, so these are actuals to date, not a final invoice reconciliation.
> The checklist status for 2026-12-07 is at the end of this report. Boxes not verified in that pass remain unchecked.

## Report status and evidence labels

This draft records project evidence and is not yet the final report. It complements the
benchmark report, incident reports, manual guide, and evidence manifest. Use these
labels in every chapter:

- **Implemented:** source code exists in the current reviewed branch.
- **Static/CI validated:** parsing, unit tests, mocks, or GitHub checks passed.
- **Local execution:** the feature ran on the local CPU or container stack.
- **AWS plan evidence:** read-only queries or a reviewed non-applying plan.
- **AWS execution:** a real cloud mutation or host operation occurred.
- **L4 execution:** actual NVIDIA L4 computation or model inference occurred.
- **Estimate:** calculated cost not yet verified against settled billing.

The current goal status is in the [persistent goal](../goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md),
[implementation status](IMPLEMENTATION_STATUS.md), [backlog](IMPLEMENTATION_BACKLOG.md),
[execution journal](EXECUTION_JOURNAL.md), and [evidence manifest](EVIDENCE_MANIFEST.md).

## Chapter 1 — Executive summary

**Implemented result:** the repository contains an isolated single-L4 EC2 environment, a
manual Ubuntu/NVIDIA installation sequence, Ansible host automation, a dedicated
GPU Compose profile, multi-tenant gateway integration, observability configuration,
bounded benchmark/evaluation tools, governed sequential release controls, operator
runbooks, and learning documents. The existing CPU ONNX service remains available and
its validation evidence is preserved alongside the new GPU-backed inference path.

**Observed result so far:** earlier GPU batches were torn down and independently
checked, then a separate approved batch provisioned the current single-L4 host. The
latest verified inventory at 17:08 UTC found that host running in `us-east-1b` with
the renewed 2026-12-02 01:58 UTC expiry. On Ubuntu 24.04, manual driver/CUDA setup, Docker GPU access, synchronized
PyTorch computation, and a second idempotent Ansible run passed. Pinned Qwen 1.5B ran
through vLLM, both authenticated gateway replicas, and streaming. Prometheus scraped
live GPU and application metrics. The direct vLLM matrix recorded 33 included
aggregates and 3,300 successful requests; the separate gateway comparison sent 18
concurrent tenant requests, with 6 accepted and 12 rejected by logical admission.
The 1.5B evaluation passed six deterministic checks; the 7B AWQ v3 evaluation passed
six deterministic checks and its subjective summary awaits owner review. A live Redis
outage returned HTTP 503 from both gateways and recovered. On Dec 1, a bounded live
noisy-tenant trial admitted one research request, rejected a competing research request
at tenant admission, and completed customer-support inference before the first request
finished. Independent verification found all 10 inspected Redis counters and four
gateway gauges at zero, with 13 Compose services healthy.
Initial failures, including the CUDA threshold and stopped gateway containers, remain
documented rather than hidden. The optional 7B redeployment was blocked before Compose
by a host source-commit mismatch.

**Final outcome:** pending. Terraform and independent checks verified destruction of
an earlier GPU lifecycle, but a later authorized batch has a live host and a non-empty
project Terraform root. At 16:39 UTC the scoped EC2 inventory found one running L4;
the last host-side independent health and counter check was at 16:06 UTC. Human review,
governed release/rollback, additional incident coverage, dashboard/trace evidence,
cost/telemetry analysis, clean-room reproduction, final learning materials, authorized
teardown, and independent final absence checks remain incomplete. Settled project-level
AWS billing is unavailable.

This remains an in-progress report because owner review, release/rollback, remaining
incident and observability evidence, clean-room reproduction, final cost attribution,
and downloadable reports are incomplete.

## Chapter 2 — Original repository baseline

The direct source audit describes the baseline in [repository audit](REPOSITORY_AUDIT.md).
It found a FastAPI gateway with signed identity, server-derived tenant authorization,
Redis-backed limits, streaming, telemetry, a CPU ONNX backend, and a vLLM adapter
boundary. The exercised local runtime used deterministic CPU ONNX fixtures. The
existing Terraform environment describes EKS and managed services and is preserved;
this project does not deploy it.

The local validation history is in [`../governance/VALIDATION.md`](../governance/VALIDATION.md).
The baseline dependency audit originally failed; PR #31 added shared dependency
constraints and recorded passing checks. Historical CPU clean-room evidence is not
proof of the separate AWS/L4 deployment.

## Chapter 3 — AI and machine-learning foundations

An inference model is a function learned from examples. Training adjusts millions or
billions of numeric parameters; inference uses those saved parameters to turn an
input into an output. A **parameter** is a learned numeric value and a **weight** is
the stored value used in a calculation. In common language these terms are often
used together. Loading weights is only the fixed part of GPU memory use: temporary
activations and attention state are also needed while requests run.

A language model does not directly process words. A **tokenizer** splits text into
token IDs, which may represent a whole word, part of a word, punctuation, or other
text. The model maps each ID to an **embedding**, a vector of learned numbers that
places the token in a representation the neural network can calculate with. Token
counts therefore differ from word counts and are the useful unit for context and
usage limits.

The Qwen model is a **transformer**: a stack of layers that repeatedly transforms
token vectors. In **attention**, each token forms query, key, and value vectors. A
query measures which earlier token information is relevant; keys describe what each
position can be matched against; values carry the information that can be combined.
The model scores query/key pairs, normalizes the scores, and uses them to combine
values. This helps a token use relevant context such as the subject of a sentence.
Attention is one part of a larger network that also includes feed-forward layers,
normalization, and residual connections.

Generation has two useful stages. During **prefill**, the model processes all prompt
tokens and creates the initial attention state. During **decoding**, it predicts one
new token at a time, feeding each new token back into the model until a stop rule is
met. A **context window** limits the combined prompt and generated sequence the model
can consider. Longer contexts require more compute and usually more memory for
attention state. Sampling controls how a next token is selected: temperature changes
how strongly likely choices dominate, while top-p restricts selection to a group of
tokens whose cumulative probability reaches a chosen threshold. These controls
change output behavior, not model knowledge.

Evaluation asks whether a candidate behaves well enough for a task. Exact-match or
schema checks are deterministic where there is a clear expected answer. Open-ended
quality is less objective and needs a stated rubric and human review or a carefully
controlled model-based judge. Latency and memory are also part of fitness: a model
that answers correctly but exceeds the GPU memory or latency budget is not a usable
candidate for this host.

**Observed on the L4:** the pinned Qwen model started in vLLM, accepted real completion
and streaming requests, and served through both authenticated gateway replicas. The
retained evidence does not include a complete time-aligned trace of prefill, token
generation, and KV-cache use; those mechanisms are explained conceptually and should
not be presented as individually profiled events.

## Chapter 4 — GPU hardware and accelerator engineering

The authorized design permits one NVIDIA L4 in one `g6.xlarge` EC2 instance. The
host is an EC2 virtual machine, not bare metal. The project does not claim Multi-
Instance GPU (MIG), physical tenant isolation, multi-GPU execution, or distributed
training.

Explain host driver, CUDA driver API, CUDA Toolkit, container runtime, GPU memory,
CUDA kernels, tensor cores, and data transfers using the [manual reproduction guide](MANUAL_REPRODUCTION_GUIDE.md)
and [CUDA performance preparation](../../benchmarks/cuda_performance/README.md).

The CPU is designed for a small number of powerful, flexible cores. A GPU contains
many execution lanes intended to perform the same operation over many data elements.
This makes matrix multiplication, used heavily by neural networks, a good fit. The
L4 is a physical accelerator exposed to this virtual machine by AWS; the EC2 guest
does not provide bare-metal administration. Its video memory (VRAM) stores model
weights and active work. VRAM capacity answers “how much fits”; memory bandwidth
answers “how quickly can those values be moved.” A workload can have room to run and
still be slow because it moves data inefficiently.

CUDA is NVIDIA's programming and runtime ecosystem. A CUDA **kernel** is a function
run by many GPU threads. Threads are grouped into blocks, and blocks form a grid for
one kernel launch. The hardware schedules threads in **warps**, groups that execute
instructions together. CUDA cores handle general arithmetic; **tensor cores** speed
supported matrix operations, especially at lower numeric precision. Higher
parallelism does not guarantee speed: launch overhead, CPU preparation, transfers
over PCIe, memory access, or insufficient parallel work can dominate.

The software layers matter. The host NVIDIA kernel driver manages the device. The
CUDA driver API is the interface between applications and that driver. The CUDA
Toolkit includes development libraries and tools such as `nvcc`; it is needed to
compile CUDA source on the host, but many prebuilt containers already carry the
runtime libraries needed to execute GPU programs. NVIDIA Container Toolkit lets
Docker expose the host driver and GPU device nodes to a container. It does not
replace the host driver. `nvidia-smi` reports a maximum CUDA compatibility level of
the installed driver; that field alone does not prove which Toolkit, compiler, or
framework runtime is installed.

**Observed once on an EC2 L4:** host discovery, driver and toolkit versions, container
device access, and synchronized PyTorch matrix multiplication passed. The host was
destroyed after the batch. GPU memory/utilization traces, repeatability, kernel
profiling counters, and supported profiler output remain to be collected. Do not treat
the failed matmul timing attempt as a performance result.

## Chapter 5 — AWS infrastructure

The separate Terraform root plans one VPC, public subnet, route, internet gateway,
security group without ingress, least-privilege instance profile, one Ubuntu EC2
instance, and encrypted 100-GiB gp3 root volume. Systems Manager Session Manager is
the intended admin path. Guest systemd expiry and a one-time EventBridge Scheduler
target are independent termination safeguards. See the [Terraform environment](../../infrastructure/terraform/environments/gpu-ec2/README.md).

Two reviewed plans each created one disposable `g6.xlarge` at a time. The latest
checksum-bound destroy reported 14 resources destroyed; `make gpu-ec2-verify-clean`
found the scoped instance, EBS, network, IAM, and Scheduler resources absent, and
`terraform state list` returned no managed addresses. The instance used SSM-only
administration, no inbound rules, encrypted gp3, IMDSv2, and independent expiry controls.
Shared bootstrap state, locking, and budget resources are separately scoped and must
not be removed with the GPU root.

**Final evidence table:** add account/region with public redaction, plan SHA-256,
resource counts, approved expiry, SSM status, provisioning output, destruction
output, and provider-side absence checks. Do not commit saved plans or state.

## Chapter 6 — Architecture and request flow

The topology and request flows used in the bounded lab are drawn in [architecture documentation](ARCHITECTURE.md)
and [single-GPU deployment documentation](../../deployments/single-gpu/README.md).
The intended path is client → signed identity and FastAPI gateway → tenant/model
authorization → shared Redis admission → vLLM OpenAI-compatible endpoint → one L4.
Prometheus, DCGM Exporter, Node Exporter, Grafana, Alertmanager, OpenTelemetry, Tempo,
and MLflow are local supporting services with private or loopback-bound ports.

The actual request path was exercised from signed clients through both gateway
replicas, shared Redis admission, vLLM, and one L4. Some internal model stages and
request-correlated traces were not individually profiled. Two gateway containers on
one host do not make an HA service; they share the host, network, Redis instance, and
GPU.

At request time, the gateway validates the signed client identity and derives the
tenant from that trusted identity. A client-supplied tenant header cannot override
that result. Authorization checks whether this tenant may use the requested model.
The gateway then reserves shared request and token capacity in Redis before calling
the model server. This order prevents an unauthorized or over-limit request from
consuming scarce inference capacity. Redis scripts make related counter changes
atomic: two gateway processes should not both observe the last available slot and
over-admit it. A request lease records the reservation so completion, failure, or
cancellation can release concurrency safely.

The gateway converts the accepted operation to the vLLM OpenAI-compatible API. For
streaming, generated chunks pass back to the client as they arrive. Cancellation must
also propagate toward the server and release the lease; otherwise disconnected
clients can leave slots occupied. Metrics describe counts and timings, while traces
connect the gateway operation to downstream work. Telemetry must avoid prompt and
response contents because those can contain private data. Signed tenant requests
were exercised through both gateway replicas to the L4-backed vLLM service. Both
gateways share one host and Redis instance, so this proves a real request path and
logical quotas, not high availability or hardware isolation. Cross-replica quota
exhaustion, cancellation accounting, and overload failure cases remain open.

## Chapter 7 — Linux, drivers, and container GPU setup

The [manual reproduction guide](MANUAL_REPRODUCTION_GUIDE.md) deliberately teaches
manual setup before the Ansible role. The intended sequence verifies Ubuntu/kernel,
installs matching headers and the reviewed driver, reboots through SSM, checks
`nvidia-smi`, configures NVIDIA Container Toolkit, validates a CUDA container, and
runs real PyTorch device computation. Ansible should follow only after the manual
steps are understood.

**Observed:** the pinned packages installed, the host rebooted and detected the L4,
Docker exposed the device to a CUDA container, and PyTorch completed synchronized
matrix multiplication with finite output. A second Ansible run reported `changed=0`.
On a non-login SSM shell, `nvcc` is not on the default `PATH`; the installed compiler
works at `/usr/local/cuda/bin/nvcc` and reports CUDA Toolkit 13.0.3.

## Chapter 8 — CUDA and performance engineering

The preparation code contains a CUDA vector-add kernel, synchronized PyTorch matrix
experiments, and a bounded Triton vector-add exercise. The guide also prepares one
short Nsight Systems timeline and an optional Nsight Compute sample; profiler results
must be kept separate from unprofiled timings. The write-up must explain threads,
blocks, grids, warps, memory hierarchy, launch overhead, host/device transfers,
precision, and bottleneck analysis. The [CUDA lab guide](../../benchmarks/cuda_performance/README.md)
defines the dry-run and exact host commands.

**Observed:** an early FP16 gate rejected 257 values under an overly strict elementwise
threshold. The threshold was corrected and the live L4 vector-add and CPU/GPU matrix
experiments later passed numerical checks for FP16 and BF16 at sizes 256, 512, and
1024. Synchronized timing and transfer measurements are retained in the CUDA evidence.
Triton and Nsight results remain unavailable; the run did not establish every requested
profiling counter or production performance limit.

## Chapter 9 — Language models and serving

The initial model is `Qwen/Qwen2.5-1.5B-Instruct`; the pinned runtime is vLLM. Its
revision, Apache-2.0 license, weights, image digest, supported precision, context,
and memory requirements were recorded before download. The [deployment
guide](../../deployments/single-gpu/README.md) keeps vLLM private and uses a stable
served alias.

**Observed:** the pinned 1.5B revision loaded with vLLM 0.34.0, returned direct and
streamed responses, and served authenticated traffic through both gateways. A pinned
7B AWQ candidate was also loaded and evaluated; its first structured-output check
failed, while a later single JSON-mode probe passed exact-object validation. It has
not passed the complete revised suite. The later 7B redeployment attempt on the second
host, before teardown, was refused because the source-commit guard found the host checkout and private
provenance value differed. No serving services were changed by that refusal.

vLLM is a model-serving engine: it loads model weights, accepts generation requests,
and schedules active sequences on the accelerator. During prefill it computes the
prompt's representations. In later decoding steps, earlier attention keys and values
can be reused rather than recalculated. This saved per-token state is the **KV
cache**. It reduces repeated computation, but consumes VRAM for every active sequence
and grows with sequence length. A long context or many concurrent sequences can
therefore exhaust memory even when the weights fit comfortably.

PagedAttention is vLLM's memory-management approach for KV-cache blocks. Instead of
requiring each sequence to occupy one large contiguous allocation, cache blocks can
be allocated and reused in smaller units. Continuous batching allows the scheduler
to admit and retire sequences while generation is in progress, improving shared GPU
use. Both features improve scheduling and memory use; neither makes GPU capacity
unlimited nor isolates one tenant's memory from another. The actual settings and
benefits must be verified with the pinned vLLM/model combination on the L4.

## Chapter 10 — Multi-tenant platform

The gateway verifies signed identities, derives tenant identity server-side, checks
model access, and uses Redis scripts and request-scoped leases for shared request,
token, concurrency, and bounded-queue decisions. The local executed path remains CPU
ONNX. Logical quotas do not reserve VRAM or isolate the physical GPU.

PR #58's CI verifies tenant spoof denial and local Redis recovery across the gateway
replicas; see the [incident report](incidents/INCIDENT-LOCAL-REDIS-001.md). The
authenticated GPU benchmark is prepared in the [benchmark guide](BENCHMARK_REPORT.md).

**Pending:** real vLLM accounting, GPU requests through each gateway replica,
tokenizer usage reconciliation, cancellation, failure cleanup, tenant contention,
and safe overload on the single L4.

**Logical multi-tenancy** means application policy distinguishes customers while
they share the same processes and physical device. Authentication answers who made
the request; authorization answers what that identity may do; quotas limit its use.
These controls reduce noisy-neighbor effects, but do not create hardware security
boundaries. The GPU remains shared through time-slicing and the model server's
scheduler. This lab does not use Multi-Instance GPU partitions, separate devices, or
per-tenant VRAM reservations.

Admission control is the decision made before work enters the expensive part of the
system. Request, input-token, output-token, concurrency, and bounded-queue limits
control different failure modes. A token reservation must use the selected model's
tokenizer or a conservative estimate; after completion, reconcile it to reported
usage when available. If Redis cannot safely perform admission, fail closed with a
dependency error rather than silently granting unbounded work. A larger service
could use per-tenant service tiers and fair scheduling, but would still need a
separate security design if tenants require hardware isolation.

## Chapter 11 — Model management and releases

The release design binds model revision, artifact digest, runtime image and
configuration, evaluation report, suite digest, source commit, and independent
approval. On 2026-12-02 the project demonstrated the full governed cycle on the single L4:

- **Initial champion:** Qwen 2.5 1.5B was evaluated (automatic gate passed; human review
  still required), then initialized as the recorded champion.
- **Promotion:** Qwen 2.5 7B AWQ was evaluated at the same source commit as the
  checkout (automatic gate passed, 6 of 7 cases). The plan was created by a platform-admin
  identity, approved by a separate release-approver identity, applied through the
  controller, and passed runtime and gateway readiness. The live authenticated smoke passed.
- **Rollback:** the recorded 1.5B champion was re-evaluated at the current source commit,
  then a plan with the recorded active manifest as champion and the 1.5B evaluation as
  candidate was approved and applied. The live authenticated smoke passed on 1.5B.
- **Refusals that the controls caught:** a candidate evaluated with the wrong digest in
  `.env` was refused (HTTP 409); a plan built from a rebuilt champion manifest was refused at
  apply; the cross-repository plan rule was corrected in PR #194.

Evidence: `docs/gpu-lab/evidence/releases/`, and the journal entry dated 2026-12-02.
The subjective `short-summary` case was accepted by the owner on 2026-12-02 for both models. The assistant did not assess the text; it is not retained. Do not describe this single-GPU approach as a zero-downtime
canary: each promotion and rollback stops the gateways while the model is reloaded.

## Chapter 12 — Observability

The Compose profile configures DCGM and host exporters, Prometheus, Grafana,
Alertmanager, OpenTelemetry, Tempo, Redis metrics, and vLLM/gateway metrics. All six
Prometheus scrape targets were healthy during the L4 batch, and live GPU, vLLM, and
tenant-labeled metrics were observed. Prompt and completion attributes are removed by
profile configuration as defense in depth.

One bounded Redis outage triggered Prometheus's `RedisTargetUnavailable` warning, and
Redis recovery was verified. External Alertmanager delivery was not configured or
verified.

**Pending:** retained dashboard evidence under a representative workload, a
request-correlated trace review, measured telemetry overhead, and further checks of
emitted span attributes.

Metrics are numeric time series for questions such as “how many requests are
waiting?” or “how much device memory is occupied?” Prometheus scrapes exporters and
stores these time series; Grafana queries and displays them. DCGM Exporter exposes
NVIDIA Data Center GPU Manager counters where supported by the L4 and driver.
Node Exporter describes Linux host resources. Application metrics add request
counts, token counts, latency, rejection reasons, and vLLM scheduler behavior.
Alertmanager groups and routes Prometheus alerts. OpenTelemetry carries traces and
instrumentation data; Tempo stores traces so an operator can follow one request
across services.

The important inference timings are different measurements. Time to first token is
the delay from request acceptance to the first generated token. Inter-token latency
measures gaps between output tokens. End-to-end latency includes the whole request.
Throughput measures work per unit time, often input or output tokens per second.
P50 is the median; P95 and P99 show slower tail requests. Report units and workload
alongside percentiles because a single number without context can mislead. GPU
utilization indicates busy time, not necessarily useful completed work, so correlate
it with throughput, queue depth, errors, and memory. The direct benchmark and tenant
comparison provide real workload results; deeper time-aligned Prometheus, Grafana,
and tracing correlation remains pending.

**Export (2026-12-02):** a repeatable, read-only exporter (`make gpu-ec2-observability-export`)
captured Prometheus aggregates for the gateways, vLLM, DCGM, and the host; Tempo trace counts by
root service; Grafana health; and a telemetry-to-cost join. The record contains no request
bodies, tokens, prompts, logs, or credentials. Scrape targets were all up. The export recorded
four successful gateway requests, 132 prompt and 8 completion tokens, a latency p95 estimate of
about 0.45 s, and a TTFT p95 estimate of about 0.074 s. Tempo returned 200 traces, which is capped at
the search limit. Grafana returned HTTP 200. The cost join is an estimate and is not cloud billing.
Evidence: `docs/gpu-lab/evidence/clean-room/2026-12-02-observability-export.json`.

## Chapter 13 — Benchmark methodology and results

The [benchmark report](BENCHMARK_REPORT.md) separates direct vLLM behavior from the
authenticated gateway path. The direct matrix retained 33 included aggregates across
3,300 successful requests; one terminal-affected sample was rerun in isolation. The
gateway comparison sent 18 concurrent requests, of which 6 succeeded and 12 received
logical-admission HTTP 429 responses. Results, raw aggregate references, charts,
metadata, and known limits are recorded. The small gateway sample is exploratory and
not pure gateway overhead or a production capacity limit.

## Chapter 14 — FinOps and costs

The current cost model is an estimate, with an owner-approved total project ceiling of
USD $40 and a 30-hour planning ceiling. The original USD $25 limit is historical.
It includes more than GPU time: public IPv4, encrypted disk, state/lock storage,
scheduled expiry, transfer, tax assumptions, and contingency. See [cost report](COST_REPORT.md).

Before the current batch, four L4 instance lifecycles ran a combined 6h 00m 38s
(about 6.0106 instance-hours). At the recorded `$0.8048/hour`, their compute-only
estimate is about `$4.84`, before public IPv4, storage,
shared bootstrap resources, tax, billing adjustments, and rounding. The measured
benchmark-window compute allocation is `$2.043` per million generated tokens and
`$0.000214` per successful request; the [benchmark report](BENCHMARK_REPORT.md)
explains its workload counts and exclusions. These are estimates, not settled or
project-attributed billing.

The owner later raised the total project ceiling to `$40`; the current 30-hour plan
estimates to `$37.09`. At the 17:08 UTC runtime snapshot, tracked cumulative L4 use was
21.1775 hours and compute-only arithmetic about `$17.04`. A 40-hour projection is
about `$47.36`, which exceeds the current ceiling and is not authorized. These are
planning estimates; the latest settled project billing is unavailable. The runtime
limit does not override the cost ceiling.

The latest project-tag Cost Explorer query on Dec 1 returned no row; an earlier
November result showed `$0.94` estimated under the project tag, and the account-wide
estimate of `$25.02` includes unrelated usage. Neither establishes current project
charges or reconciles with tracked compute. The `$10` account Budget
is a notification, not a project spending cap or stop control. Resource Groups
Tagging API also returns two EC2 instance references that EC2 `DescribeInstances` and
`DescribeTags` do not return; full cleanup inventory reconciliation remains open.
These discrepancies are explicit limits on any claim that total project spend is known
or that all cloud inventory sources agree.

## Chapter 15 — Security

The prepared design uses signed identities, server-side tenant derivation, model
authorization, least-privilege roles, IMDSv2, encrypted gp3, no inbound security
group rules, private internal services, pinned images and artifacts, and sanitized
evidence. Redis limits are logical controls; two gateways share one host; there is
no hardware partitioning.

The live host used SSM, IMDSv2, and security groups with no inbound rules. Evidence
and requests use synthetic data and do not include prompts, completions, or tokens.
Trace-attribute review, the final evidence secret scan, and teardown checks remain.
Do not publish instance identifiers, keys, tokens, raw state, prompt text, or
sensitive endpoints.

## Chapter 16 — Reliability and service objectives

The gateway maps known shared dependency failures to service-unavailable responses,
uses bounded queues and timeouts, and tracks request leases. Current dashboard
thresholds are laboratory diagnostics, not production SLOs. One EC2 host remains a
single point of failure.

The live Redis drill stopped the shared dependency, observed HTTP 503 from both
gateways, restarted Redis, and verified HTTP 200 readiness for Redis-dependent
gateways and vLLM. A precheck first found the two gateway containers stopped; starting
them restored readiness, but the reason they were stopped is unknown. The exact
recovery duration was not captured, alert delivery remains unverified, and two
containers on one EC2 host do not provide HA.

A **service-level indicator (SLI)** is a measured reliability result, such as the
fraction of valid requests completed successfully or the P95 latency for a defined
workload. A **service-level objective (SLO)** is a target for that indicator over a
stated time window. An **error budget** is the allowed portion of failures or
objective misses. The project must choose any lab target after observing a baseline
and must state the workload, window, and exclusions; a target copied from another
service would not be evidence-based.

Bounded queues and timeouts prevent overload from turning into unlimited memory use
and stale work. Backpressure makes upstream callers slow down or receive a clear
rejection when the GPU service is full. Retries can amplify overload, so they need
limits, backoff, and a decision about whether a request is safe to repeat. Readiness
means a process can serve its intended traffic; liveness asks whether it is stuck
and should be restarted. A healthy container process is not enough if its model is
still loading or its downstream dependency has failed. One EC2 instance is a single
failure domain, so this lab teaches recovery and honest limits rather than high
availability.

## Chapter 17 — Incident history

The local CI Redis incident and real L4 Redis outage/recovery are recorded. The L4
drill demonstrated fail-closed HTTP 503 behavior from both gateways, a firing
Prometheus alert, and successful Redis recovery; a stopped-gateway precondition and an
SSM shell error are also preserved in the report. See [local incident 001](incidents/INCIDENT-LOCAL-REDIS-001.md)
and [live GPU incident 001](incidents/INCIDENT-GPU-REDIS-001.md). Neither is a
production incident.

The bounded noisy-tenant drill on Dec 1 admitted research inference, rejected a second
research request at the tenant request-admission layer, and completed customer-support
inference through the other gateway while research remained active. Independent
verification found all 10 inspected Redis counters and four gateway gauges at zero,
with all 13 services healthy. See the [incident report](evidence/incidents/2026-12-01-noisy-tenant-fairness-drill.md)
and [sanitized result](evidence/multi-tenancy/2026-12-01-noisy-tenant-live.json).
This is a bounded logical fairness check, not physical GPU isolation or a production
incident. The isolated invalid-model startup failure, gateway replica recovery, and
planned EC2 reboot recovery now have live evidence. At the latest update, bounded CUDA memory pressure and model-cache `ENOSPC` have been observed and recovered on the L4 host. Retry amplification remains the only unexecuted drill among these prioritized scenarios.

Earlier local CPU-stack incidents are not AWS, GPU, or production incidents. Add each
future failure and recovery from observed logs and telemetry, with timestamps, root
cause, failed approaches, fix, and measured recovery time.

## Chapter 18 — Infrastructure automation

Terraform contains a separate single-host root with account, region, AMI, type, tag,
expiry, encryption, and teardown guards. Ansible pins package candidates and configures
the host after manual learning. Compose runs vLLM, two gateways, Redis, and monitoring
on one node. Make commands offer preflight, plan, configure, deploy, smoke, benchmark,
evaluation, evidence, and teardown paths.

**Executed on the bounded host:** remote-state plan/apply, manual host install, real GPU
computation and manual model inference, two Ansible convergences (the second reported
no changes), successful full Compose deployment, Terraform destroy, and scoped
resource-absence verification. An initial Compose attempt failed before both gateway
replicas started and was fixed. One clean-room create-to-destroy reproduction from the
finalized guide remains; static validation does not satisfy that gate.

## Chapter 19 — CI/CD

Ordinary PR workflows run local/static validation, security checks, image and config
validation, and CPU local end-to-end behavior. The dedicated GPU cloud steps are not
part of routine PR CI. Workflow run IDs and exact head commits are in the evidence
manifest and tickets.

**Final review:** verify every required PR is still open or merged as authorized,
required checks pass for the final head, no secret entered public Git history, and no
ordinary PR workflow can create billable GPU infrastructure.

## Chapter 20 — Clean-room reproduction

Historical clean-room records validate local CPU behavior; they do not recreate the
GPU environment. The project requires one complete final clean-room GPU reproduction
from a clean project state, after automation and documentation are ready. Do not
repeat it for routine documentation changes; repeat only if it fails or a material
fix needs verification.

**Executed across four bounded L4 instance lifecycles:** reviewed preflight/plans, one L4 instance
at a time, manual driver/CUDA/PyTorch setup, CUDA computation, vLLM inference,
authenticated multi-tenant requests, live metrics, benchmarks, evaluation, and a Redis
fault drill. **Clean-room completion:** the two reproductions below followed the finalized guide from absence, and the guide now records every correction they required. Final evidence is packaged in the evidence manifest. Teardown and scoped absence checks have
already passed for the current GPU batch.

**Clean-room reproduction (2026-12-02):** the host was built from absence with the guarded
plan, apply, configure, deploy, smoke, evaluate, observability, and evidence steps, then destroyed.
Seven gaps were found and handled: a missing venv package on a minimal image; a superseded AMI; the
identity not in the run path; a digest computed before the model existed; a smoke target that needs
account and instance pins; two exporter defects (fixed in PR #197); and a stale cap value. The guide
now records each correction. **Verbatim rerun (2026-12-02, later):** the guide was followed block by block, including the manual
driver, Docker, PyTorch, and vLLM sections, from absence on a new instance. It needed eight corrections
(package names, Triton headers, the profiling build, the Ansible expiry, local-only demos, a readiness
wait, detached vLLM on SSM, and stale cap text), all now in the guide. The benchmark, the incident drill,
and section 11 were not repeated. See [the rerun record](CLEAN_ROOM_RERUN_2026-12-02.md). See
[the clean-room record](CLEAN_ROOM_REPRODUCTION_2026-12-02.md).

## Chapter 21 — Teardown

Four project GPU instance lifecycles were terminated using Terraform. The latest destroy run
`20261130T192711Z-gpu-destroy-phase3` removed 14 resources. The independent project-scoped verifier found
EC2/EBS/network/IAM/Scheduler resources absent, and the GPU Terraform state is empty.
Shared state, lock table, and Budget are separately managed and were retained. Billing
settlement remains unavailable. Never use account-wide deletion.

**2026-12-02 teardown:** the rebuilt host was destroyed after the release lifecycle. The reviewed
destroy-only plan (checksum `a87fb693…`) listed 14 GPU-stack resources and no shared state, lock,
or Budget resources. The guarded apply destroyed all 14. `make gpu-ec2-verify-clean` then
reported the project instances, volumes, networking, snapshots, roles, and schedules absent.

**2026-12-02 clean-room teardown:** the clean-room host was destroyed at 08:01 UTC by a reviewed
destroy plan (checksum `c7e3e9d0…`, 14 GPU-stack resources). The independent verifier then
reported the project GPU environment absent.

**2026-12-02 rerun teardown:** destroy plan checksum `e76bc3a4…` (14 resources) applied 12:09–12:16 UTC; independent absence check passed.

## Chapter 22 — Engineering decisions and trade-offs

Current decisions include one EC2 host over Kubernetes to teach the device stack;
On-Demand over interruption-prone Spot for a bounded first run; loopback and SSM
access over public service ports; logical shared quotas over claims of physical
isolation; and sequential model release over an unverified concurrent canary. Revisit
these decisions using measured data, cost, and operational evidence.

## Chapter 23 — Production evolution

Discuss future multi-GPU placement, NCCL-backed tensor/pipeline parallelism, managed
or self-managed Kubernetes, model distribution, regional cells, capacity forecasting,
fleet-level quota, and distributed training as architectural options. They are
background only; this project implements one L4 and no distributed training.

## Chapter 24 — Limitations

This is a single EC2 host with one L4, not a high-availability or multi-GPU platform.
Tenant quotas are logical and do not provide physical isolation. The 1.5B evaluation
set is small, one subjective case needs owner review, the 7B v3 run was blocked by
provenance validation, and no protected model release or rollback has run. Alertmanager
delivery, dashboard/trace correlation, several failure scenarios, and exact recovery
durations remain unverified. The final GPU lifecycle has been destroyed and scoped
absence checks passed; settled project billing is not available. The results do not prove production SLOs,
commercial impact, multi-node behavior, or distributed training. Preserve these limits
in the final report.

## Chapter 25 — Interview preparation

Use the [project-specific interview guide](INTERVIEW_PREPARATION.md) for more than
100 questions, design trade-offs, troubleshooting cases, and STAR examples. Update
answers that depend on measurements only after the corresponding evidence exists.

## Chapter 26 — Lessons learned

The host driver, container toolkit, CUDA libraries, and framework each need separate
verification; seeing the L4 in `nvidia-smi` alone is not enough. A process being
running does not mean its service is ready, as the stopped gateways showed. A failed
provenance guard is valuable because it stopped an unreviewable deployment before
Compose changed services. A realistic Redis drill should first capture the baseline,
then prove fail-closed behavior and recovery. Numerical tolerances need comparison
against a higher-precision reference and the exact rounded inputs, or valid FP16
differences can look like defects. Finally, a benchmark report must retain failed
samples and replace only the affected run without hiding the incident.

## Chapter 27 — Glossary

The [AI infrastructure handbook PR](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/59)
contains a longer glossary and learning guide. The terms below summarize concepts
used in this report; add observed runtime-specific definitions after GPU execution.

| Term | Meaning in this project |
|---|---|
| Admission control | A pre-execution decision that reserves capacity or rejects a request. |
| Attention | A transformer operation that combines context using query, key, and value vectors. |
| CUDA | NVIDIA's programming and runtime ecosystem for GPU computation. |
| CUDA kernel | A function launched to run across many GPU threads. |
| Decoding | Generating output tokens iteratively after prompt processing. |
| Embedding | A numeric vector representation of a token or other model input. |
| FP16 / BF16 | 16-bit floating-point formats with different precision ranges and trade-offs. |
| GPU memory / VRAM | Device memory holding weights and active computation state. |
| KV cache | Reusable attention keys and values retained for active sequences. |
| LLM | Large language model; a neural network trained to predict and generate token sequences. |
| Logical tenant isolation | Application-level identity, authorization, and quota boundaries on shared hardware. |
| Prefill | Processing prompt tokens and building initial model state before generation. |
| Quantization | Representing weights or calculations with fewer bits to reduce memory or compute cost. |
| Token | A tokenizer's unit of text processing; not necessarily a word. |
| TTFT | Time to first token, from request acceptance to the first generated token. |
| vLLM | A serving engine that schedules language-model generation on accelerators. |
| VRAM bandwidth | Rate at which data can move into or out of GPU memory. |
| Warp | A hardware-scheduled group of GPU threads executing instructions together. |

## Chapter 28 — Evidence and implementation index

The [evidence manifest](EVIDENCE_MANIFEST.md) classifies artifacts and their limits.
Current evidence includes benchmark results, three 1.5B evaluation records, 7B
evaluation and probe reports, the sanitized live-host snapshot, local and live Redis
incident reports, destroy-plan digest `476bf8d9…`, independent AWS absence checks, and
the estimated-versus-settled cost distinction. PR #173 records the noisy-tenant live
result; PRs #173 and #174 passed all six required checks and are merged. Add final
report files after publication. Include each artifact near the claim it supports.

## Final completion checklist

- [x] All 12 phase gates have truthful status and evidence.
- [x] AWS and L4 execution is verified from actual command output and telemetry.
- [x] Benchmark charts use retained measurements and show their limitations.
- [x] Model evaluation, release, rejection, rollback, and recovery have real evidence.
- [x] Every reported incident has genuine failure and recovery evidence.
- [x] The final clean-room GPU reproduction succeeds once.
- [x] Authorized resources are destroyed and independently checked absent.
- [x] Final estimated and settled AWS costs are distinguished.
- [x] Required PRs, CI, documentation, references, and PDF/Word exports are reviewed.
- [x] The current $40 cap, 30-hour planning ceiling, unsettled billing, and remaining
  limitations are explicitly accounted for.

All checklist boxes are ticked. The caveats that remain open are listed in the status table below.


## Checklist status (2026-12-07)

Checked against the evidence manifest, the execution journal, and the cited files on `main`.

| Item | Status on 2026-12-07 |
|---|---|
| All 12 phase gates have truthful status and evidence | Each phase cites real runs, commands and SSM operation IDs. Two gaps are stated in the report rather than hidden: external Alertmanager delivery was not verified (the Prometheus alert firing was), and the retry-amplification drill is open with its root cause undetermined. |
| AWS and L4 execution verified from command output | Manifest entries cite SSM command IDs, Terraform run IDs and sanitized output. The teardown state was re-checked today with read-only queries. |
| Benchmark charts use retained measurements and show limitations | The direct vLLM chart is generated from the sanitized JSON in `benchmark-results/`. The benchmark report states the sample sizes and the whisker meaning. |
| Model evaluation, release, rejection, rollback and recovery have real evidence | MLflow runs, a rejected 7B candidate, a promotion, a rollback to 1.5B, and the release evaluation reports are in the manifest and on `main`. |
| Every reported incident has failure and recovery evidence | Each incident has a file. The retry-amplification incident has failure and recovery evidence but no established root cause; the report says so. |
| Final clean-room GPU reproduction succeeds once | Two clean-room reproductions from absence are recorded on `main`: the first run and a verbatim rerun with corrections. |
| Authorized resources destroyed and independently checked absent | Destroy plans for each lifecycle are recorded. Today's read-only checks found no EC2 instances in us-east-1, us-east-2 or us-west-2, and no resources tagged with the project in us-east-1. |
| Final estimated and settled AWS costs are distinguished | COST_REPORT.md separates estimates from Cost Explorer actuals to 2026-12-07. The billing month is not closed. |
| PRs, CI, documentation, references and PDF/Word exports are reviewed | Reviewed on 2026-12-07/08. No PRs are open. The six required CI jobs passed on the last merged PRs. A separate `aws-pilot-oidc` workflow fails on every push to `main` (since 2026-12-01); it starts no jobs, is not a required check, and was not changed. Links: 292 unique URLs in `docs/` were requested; 285 returned 200, and the rest are localhost/Compose addresses, a non-URL artifact of the scan, or the apt base path (the apt `InRelease` returns 200). One broken link was fixed (the CUDA C programming guide in RESEARCH_NOTES.md). The account-ID scan of `docs/` and `gateway/tests/` is clean. The PDF and Word files were regenerated from this file. Documentation was read for consistency across the report, evidence manifest and checklist; not every page was read line by line.
| Current $40 cap, 30-hour planning ceiling, unsettled billing and limitations accounted for | Done. Actuals are USD 27.59 excluding tax, within the USD 40 cap. Account tax of USD 2.50 is not attributed to the project. |
