# Single-L4 AI Inference Infrastructure Project Report

> **Status: IN-PROGRESS PROJECT REPORT — NOT THE FINAL REPORT.** Real AWS L4 inference,
> tenant-gateway requests, live metrics, a benchmark matrix, model evaluation, and a
> Redis outage/recovery drill have run. One L4 host is still active under its scheduled
> expiry. A 1.5B model passed six deterministic evaluation checks, with one subjective
> case pending owner review. The optional 7B redeployment was refused by a provenance
> guard. Model release/rollback, remaining incidents and observability evidence,
> teardown, final cost reconciliation, clean-room reproduction, and final report files
> remain open. Do not remove this banner before full review.

## Report status and evidence labels

This draft collects project facts that can be explained before the L4 is available.
It is not a substitute for the benchmark report, incident reports, manual guide, or
evidence manifest. Use these labels in every chapter:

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

**Observed result so far:** the approved single-GPU profile has provisioned two bounded
L4 lifecycles; the first was destroyed, and the second is active under an independent
expiry. On Ubuntu 24.04, manual driver/CUDA setup, Docker GPU access, synchronized
PyTorch computation, and a second idempotent Ansible run passed. Pinned Qwen 1.5B ran
through vLLM, both authenticated gateway replicas, and streaming. Prometheus scraped
live GPU and application metrics. The direct vLLM matrix recorded 33 included
aggregates and 3,300 successful requests; the separate gateway comparison sent 18
concurrent tenant requests, with 6 accepted and 12 rejected by logical admission.
The 1.5B evaluation passed six deterministic checks; its subjective summary awaits
owner review. A live Redis outage returned HTTP 503 from both gateways and recovered.
Initial failures, including the CUDA threshold and stopped gateway containers, remain
documented rather than hidden. The optional 7B redeployment was blocked before Compose
by a host source-commit mismatch.

**Final outcome:** pending. The second GPU root still requires scoped destroy and
independent cleanup verification. Human review, governed release/rollback, additional
tenant and incident coverage, alert/trace evidence, cost reconciliation, clean-room
reproduction, final learning materials, and downloadable reports remain incomplete.

Complete this summary only after recording the final GPU batch, remaining acceptance
gates, all-in cost estimate and billing status, teardown verification, and unresolved
limitations.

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

**Add after L4 execution:** observed startup, prompt processing, token generation,
streaming, and cache behavior for the pinned Qwen model. Explain which facts were
confirmed from runtime metrics and which remain conceptual background.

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

One reviewed plan created the first disposable host; Terraform destroyed 14 resources
and independent checks found the GPU-root state empty. A later reviewed migration
created one replacement `g6.xlarge` in `us-east-1a`. It is SSM-only, has no inbound
rules, uses encrypted gp3 storage, and has guest and AWS expiry set to 17:30 UTC.
Final destruction and independent absence checks for this second lifecycle remain.
Shared bootstrap state, locking, and budget resources are separately scoped and must
not be removed with the GPU root.

**Final evidence table:** add account/region with public redaction, plan SHA-256,
resource counts, approved expiry, SSM status, provisioning output, destruction
output, and provider-side absence checks. Do not commit saved plans or state.

## Chapter 6 — Architecture and request flow

The proposed topology and flows are drawn in [architecture documentation](ARCHITECTURE.md)
and [single-GPU deployment documentation](../../deployments/single-gpu/README.md).
The intended path is client → signed identity and FastAPI gateway → tenant/model
authorization → shared Redis admission → vLLM OpenAI-compatible endpoint → one L4.
Prometheus, DCGM Exporter, Node Exporter, Grafana, Alertmanager, OpenTelemetry, Tempo,
and MLflow are local supporting services with private or loopback-bound ports.

Label diagrams as **proposed** until each link is exercised. Two gateway containers
on one host do not make an HA service; they share the host, network, Redis instance,
and GPU.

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
not passed the complete revised suite. The 7B redeployment attempt on the current host
was refused because the source-commit guard found the host checkout and private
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
approval. Real 1.5B and 7B evaluation runs recorded candidate failures; the 1.5B v3
objective gate passed with human review still pending. No protected release, sequential
rollback, or recovery to a previously released model has been demonstrated on the L4.
Do not describe this single-GPU approach as a zero-downtime canary.

## Chapter 12 — Observability

The Compose profile configures DCGM and host exporters, Prometheus, Grafana,
Alertmanager, OpenTelemetry, Tempo, Redis metrics, and vLLM/gateway metrics. All six
Prometheus scrape targets were healthy during the L4 batch, and live GPU, vLLM, and
tenant-labeled metrics were observed. Prompt and completion attributes are removed by
profile configuration as defense in depth.

**Pending:** retained dashboard evidence under a representative workload, a triggered
and recovered alert, a request-correlated trace review, measured telemetry overhead,
and further checks of emitted span attributes.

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

## Chapter 13 — Benchmark methodology and results

The [benchmark report](BENCHMARK_REPORT.md) separates direct vLLM behavior from the
authenticated gateway path. The direct matrix retained 33 included aggregates across
3,300 successful requests; one terminal-affected sample was rerun in isolation. The
gateway comparison sent 18 concurrent requests, of which 6 succeeded and 12 received
logical-admission HTTP 429 responses. Results, raw aggregate references, charts,
metadata, and known limits are recorded. The small gateway sample is exploratory and
not pure gateway overhead or a production capacity limit.

## Chapter 14 — FinOps and costs

The current cost model is an estimate, with an initial project ceiling of USD $25.
It includes more than GPU time: public IPv4, encrypted disk, state/lock storage,
scheduled expiry, transfer, tax assumptions, and contingency. See [cost report](COST_REPORT.md).

At 15:33 UTC the second L4 lifecycle had run about 3.18 hours; cumulative tracked L4
time across two lifecycles was about 4.43 hours. The compute-only estimate was about
$3.56 at the recorded $0.8048/hour, before IPv4, storage, shared bootstrap resources,
tax, and billing adjustments. This is not settled or project-attributed billing.
Final estimates, exact stopped time, and available billing evidence must be added after
teardown. Cost-per-token calculations must state how supporting costs are allocated.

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

The local CI Redis incident and the real L4 Redis outage/recovery are both recorded.
The L4 drill demonstrated fail-closed HTTP 503 behavior from both gateways and
successful recovery; a stopped-gateway precondition and an SSM quoting error are also
preserved in the report. See [local incident 001](incidents/INCIDENT-LOCAL-REDIS-001.md)
and [live GPU incident 001](incidents/INCIDENT-GPU-REDIS-001.md). Neither is a
production incident. Other host, model, alert, and recovery drills remain.

This is a local CPU-stack incident, not an AWS, GPU, or production incident. Add each
future L4 failure and recovery from observed logs and telemetry, with timestamps,
root cause, failed approaches, fix, and measured recovery time.

## Chapter 18 — Infrastructure automation

Terraform contains a separate single-host root with account, region, AMI, type, tag,
expiry, encryption, and teardown guards. Ansible pins package candidates and configures
the host after manual learning. Compose runs vLLM, two gateways, Redis, and monitoring
on one node. Make commands offer preflight, plan, configure, deploy, smoke, benchmark,
evaluation, evidence, and teardown paths.

**Completed once:** remote-state plan/apply, manual host install, real GPU computation
and manual model inference, Terraform destroy, and scoped resource-absence verification.
The first Compose deployment failed before the gateway replicas started. Ansible
convergence twice, a successful application deployment, and the final clean-room
create-to-destroy run remain. Static validation does not satisfy these gates.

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

**Executed across two bounded lifecycles:** reviewed preflight/plans, one L4 instance
at a time, manual driver/CUDA/PyTorch setup, CUDA computation, vLLM inference,
authenticated multi-tenant requests, live metrics, benchmarks, evaluation, and a Redis
fault drill. **Still pending for clean-room completion:** one complete reproduction
from the current documented clean state, export of all required evidence, final
scoped teardown, and independent resource-absence verification.

## Chapter 21 — Teardown

The first project GPU host was terminated by Terraform; its plan listed 14 deletes and
independent scoped inventory confirmed its GPU-root resources absent. A second bounded
host is currently active. The destroy command is scoped to the isolated root and checks
the reviewed plan digest. The guest and scheduled expiry are independent safeguards,
not reasons to omit explicit teardown and verification.

**Pending:** destroy only the current GPU root, verify EC2/EBS/network/IAM/scheduler
resource absence by project scope, retain separately scoped shared state/lock/Budget
resources unless their own procedure authorizes removal, and check billing settlement.
Never use account-wide deletion.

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
provenance validation, and no protected model release or rollback has run. Alert
delivery, dashboard/trace correlation, several failure scenarios, and exact recovery
durations remain unverified. The final GPU lifecycle has not yet been destroyed, and
settled project billing is not available. The results do not prove production SLOs,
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
The [evidence manifest](EVIDENCE_MANIFEST.md) classifies artifacts and their limits.
Current evidence includes the benchmark result files, three 1.5B evaluation records,
7B evaluation and probe reports, sanitized live host snapshot, and local plus live
Redis incident reports. Add the final CI run, latest PR head, exact destroy-plan digest,
AWS absence checks, and settled/estimated cost status after teardown. Include each
artifact near the claim it supports.

## Final completion checklist

- [ ] All 12 phase gates have truthful status and evidence.
- [ ] AWS and L4 execution is verified from actual command output and telemetry.
- [ ] Benchmark charts use retained measurements and show their limitations.
- [ ] Model evaluation, release, rejection, rollback, and recovery have real evidence.
- [ ] Every reported incident has genuine failure and recovery evidence.
- [ ] The final clean-room GPU reproduction succeeds once.
- [ ] Authorized resources are destroyed and independently checked absent.
- [ ] Final estimated and settled AWS costs are distinguished.
- [ ] Required PRs, CI, documentation, references, and PDF/Word exports are reviewed.
- [ ] The $25 cap and all remaining limitations are explicitly accounted for.

Until these checks pass, this file remains a draft rather than the final project
report.
