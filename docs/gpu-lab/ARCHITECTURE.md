# Single-L4 GPU Lab Architecture

**Status: IMPLEMENTED AND EXECUTED in a bounded lab (2026-11-30).** These diagrams describe the isolated EC2 profile as it ran on one L4 host. The GPU host and its scoped resources have since been destroyed; the diagrams do not imply a currently running service or production availability.

## AWS topology used during the lab

```mermaid
flowchart LR
  Operator[Administrator workstation] -->|SSM Session Manager; no inbound SSH| SSM[AWS Systems Manager]
  SSM --> EC2[One g6.xlarge or justified g6.2xlarge EC2]
  EC2 --> Subnet[Single public subnet; security group has no inbound service rules]
  Subnet --> IGW[Internet Gateway]
  IGW -->|outbound HTTPS| Internet[Public internet and AWS public service endpoints]
  EC2 --> Disk[Encrypted gp3 root/data volume]
  EC2 -->|outbound TCP 80/443| Packages[Ubuntu, Docker, model registry, image registry]
  EC2 -. no NAT Gateway .-> Internet
  Tags[Project tags + expiry guard] -. governs .-> EC2
  TF[Terraform workstation] -->|encrypted state + S3 lock file| State[S3 versioned private state bucket]
  TF -. repository-required lock .-> Lock[Repository DynamoDB lock table]
  Expiry[Boot-scheduled bounded shutdown timer] -. instance shutdown terminates EC2 .-> EC2
```

The private versioned state bucket and repository-scoped DynamoDB lock table were
created by the separately managed bootstrap root and retained after the GPU root was
destroyed. The GPU root used a unique `gpu-ec2/` state-key namespace and both S3's
native lock file and DynamoDB locking contract. The one-time Scheduler expiry and the
guest timer were configured to stop the instance. Terraform's destroy plan also
removed the project VPC, subnet, routes, security group, internet gateway, IAM,
schedule, and GPU instance. The independent verifier found the scoped resources
absent. The public subnet had outbound internet access, no inbound service rules, no
NAT Gateway, and no SSM interface endpoint; retain the documented exposure trade-off.
Session Manager access uses an instance role and outbound TCP 443; it does not need
an inbound SSH rule. Package mirrors may also need outbound TCP 80. The public subnet
still has an egress path, so limit it to the test window and document that the
instance has a public address even when no inbound service port is open.

## Host and request path used during the lab

```mermaid
flowchart LR
  Client[Customer support / engineering / research clients] -->|Ed25519 signed identity| Gateway[Existing FastAPI gateway]
  Gateway --> Auth[Server-side identity and model authorization]
  Auth --> Redis[Redis shared quotas and bounded admission]
  Redis --> Route[Approved model route]
  Route --> VLLM[vLLM OpenAI-compatible server]
  VLLM --> GPU[NVIDIA L4]
  GPU --> VLLM --> Gateway --> Client
  Gateway --> Meter[Metadata-only tenant usage]
  Gateway --> OTel[OpenTelemetry traces and metrics]
  VLLM --> Metrics[vLLM metrics]
  GPU --> DCGM[DCGM Exporter]
  Host[Node Exporter] --> Prom[Prometheus]
  Metrics --> Prom
  DCGM --> Prom
  OTel --> Tempo[Tempo]
  Prom --> Grafana[Grafana]
  Prom --> Alerts[Alertmanager]
```

This is a one-host lab. The gateway, Redis, inference server, and monitoring services may share the same EC2 host if the measured RAM, CPU, disk, and GPU capacity support it. Two processes or containers on one host do not provide infrastructure high availability. Redis admission is logical tenant policy, not physical GPU isolation. The host uses one L4; no GPU partitioning, multi-node execution, Kubernetes, or managed database/cache is part of this design.

## Proposed Linux and GPU software stack

```mermaid
flowchart BT
  GPU[NVIDIA L4 device] --> Kernel[NVIDIA kernel driver]
  Kernel --> DriverAPI[CUDA driver API and device nodes]
  DriverAPI --> Runtime[Container CUDA runtime libraries]
  Runtime --> Torch[PyTorch and vLLM CUDA kernels]
  Toolkit[Optional host CUDA Toolkit and nvcc] -. builds kernels .-> Torch
  Toolkit -. must match supported driver family .-> DriverAPI
  NCT[NVIDIA Container Toolkit] --> Docker[Docker Engine with NVIDIA runtime]
  Docker --> Runtime
  OS[Ubuntu 24.04 x86_64 + matching kernel headers] --> Kernel
```

This drawing separates the host driver from CUDA user-space libraries. The final
vLLM container supplies its own CUDA runtime and PyTorch dependencies; the host CUDA
Toolkit is mainly needed for compiling CUDA C++ experiments. The driver must still
support the container's CUDA runtime.

The repository now pins researched candidates so a future run can be reproduced:

| Layer | Pinned candidate | What is established |
| --- | --- | --- |
| Host OS | Ubuntu 24.04 x86-64 Canonical AMI | Installed on the first L4 host; kernel `7.0.0-1018-aws` booted and exposed the GPU. Host is now destroyed. |
| NVIDIA driver | `580.196.11-1ubuntu1` | Installed; `nvidia-smi` identified the L4. Reported driver version was 580.196.11. |
| Host CUDA Toolkit | `13.0.3-1` | Installed; `nvcc --version` reported 13.0.3. CUDA matrix work ran, but its strict FP16 correctness threshold needs repair before timing claims. |
| NVIDIA Container Toolkit | `1.20.2-1` | Installed and configured; a CUDA container successfully accessed the L4. |
| Docker | Engine `5:29.9.3-1~ubuntu.24.04~noble`; Compose `5.8.1-1~ubuntu.24.04~noble` | Installed and used. Manual vLLM container inference worked. The first Compose profile failed at the vLLM healthcheck because it called `python`, which the image lacks; `python3` fix is pending PR #137 validation. |
| Standalone CUDA PyTorch lab | PyTorch `2.14.0+cu130`, CPython 3.12, Linux x86-64 | Ran on the L4; real CUDA tensor allocation and synchronized matrix multiplication completed with finite output. |
| Model server | vLLM OpenAI image `v0.34.0`, pinned to AMD64 image digest `sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484` | Loaded on L4. Manual health, model listing, completion, and stream succeeded. Compose integration did not pass. |
| Initial model | `Qwen/Qwen2.5-1.5B-Instruct` revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` | Downloaded and loaded; cached snapshot digest is recorded in ticket #137. Hub metadata reports Apache-2.0. |

These pins were exercised together on one L4 host, with the Compose health check as
the known exception. The first host has been destroyed; refresh package availability,
signatures, image digest, model license and digest, current driver/runtime support,
and price immediately before the next authorized batch. That run must validate the
fixed Compose profile or capture a reasoned version change in
the journal and update the locks before proceeding. See
[`RESEARCH_NOTES.md`](RESEARCH_NOTES.md), the [host install manifest](GPU_HOST_INSTALL_MANIFEST.md),
and the [GPU batch runbook](GPU_BATCH_RUNBOOK.md) for sources and steps.

## Proposed identity, authorization, and tenant quotas

```mermaid
sequenceDiagram
  participant C as Tenant client
  participant G as Gateway replica
  participant I as Ed25519 verifier
  participant K as Model and tenant policy
  participant R as Shared Redis admission
  participant V as vLLM
  C->>G: Request + signed bearer token
  G->>I: Verify issuer, audience, expiry, signature
  I-->>G: Server-derived tenant and roles
  G->>K: Check model grant and route
  K-->>G: Approved target + quota limits
  G->>R: Atomically reserve request, tokens, concurrency
  R-->>G: Admit, bounded queue, or reject
  G->>V: Forward only admitted model request
  V-->>G: Tokens and measured usage
  G->>R: Release concurrency and reconcile usage
  G-->>C: OpenAI-compatible response or stream
```

Tenant headers remain untrusted input: only the verified signed identity supplies
the tenant. Redis is shared across gateway replicas so each replica sees the same
admission state. A Redis error must fail closed. These are application-level limits;
all tenants still share one physical GPU.

The existing Redis code is a baseline, not this final lifecycle. Its current release
does not reconcile actual tokens, and its active request count is not a per-request
lease. The GPU adapter must not make usage or crash-recovery claims until it can reserve
by request ID, settle or release that reservation idempotently, and recover abandoned
concurrency reservations after a bounded lease.

## Proposed request reservation lifecycle

```mermaid
stateDiagram-v2
  [*] --> Authenticated
  Authenticated --> Rejected: invalid identity or model grant
  Authenticated --> Reserved: atomic Redis reservation
  Authenticated --> Rejected: quota full or Redis unavailable
  Reserved --> Running: request reaches vLLM
  Running --> Settled: final measured usage reconciled once
  Running --> Cancelled: client or server cancels
  Cancelled --> Settled: partial usage measured/reconciled
  Running --> Failed: backend failure or timeout
  Failed --> Settled: known usage reconciled; otherwise bounded reservation policy
  Reserved --> Expired: worker dies before start
  Running --> Expired: lease expires after worker crash
  Settled --> [*]
  Rejected --> [*]
  Expired --> [*]
```

Every transition must be safe to repeat, so a retry or cleanup path cannot decrement
concurrency twice or count the same token usage twice. Unknown usage after a process
crash needs an explicit conservative accounting policy. The diagram describes the
intended reservation lifecycle. L4 execution verified shared Redis admission and
fail-closed outage behavior, but did not prove every expiration, crash, or duplicate
settlement transition under fault injection.

## LLM request execution on the L4

```mermaid
flowchart LR
  Text[Prompt text] --> Tokenizer[Tokenizer creates input token IDs]
  Tokenizer --> Prefill[Prefill computes prompt attention]
  Weights[Model weights] --> Prefill
  Prefill --> KV[KV cache stores prior key/value tensors]
  KV --> Decode[Decode next token repeatedly]
  Weights --> Decode
  Decode --> Sample[Sampling chooses next token]
  Sample -->|continue| KV
  Sample -->|stop or max output| Stream[Return token pieces]
  Prefill --> GPU[NVIDIA L4 compute and VRAM]
  Decode --> GPU
```

The KV cache is per-running sequence state on the GPU. It avoids recomputing
attention projections for earlier input/output tokens, which can lower decode work,
but consumes more VRAM as context length and concurrent sequences grow. This is why
model weights alone do not determine whether a request fits on the L4.

## GPU observability flow (implemented; trace correlation not verified)

```mermaid
flowchart LR
  L4[NVIDIA L4] --> DCGM[DCGM Exporter]
  Host[Linux host] --> Node[Node Exporter]
  VLLM[vLLM metrics] --> Prom[Prometheus]
  Gateway[Gateway metrics] --> Prom
  Redis[Redis metrics] --> Prom
  DCGM --> Prom
  Node --> Prom
  Prom --> Grafana[Grafana dashboards]
  Prom --> Alertmanager[Alertmanager]
  Gateway --> OTel[OpenTelemetry traces]
  VLLM -. trace headers if supported .-> OTel
  OTel --> Tempo[Tempo]
```

The L4 run verified all six Prometheus scrape targets and observed live DCGM, vLLM,
and tenant-labeled gateway metrics. A controlled Redis outage fired the
`RedisTargetUnavailable` alert. Exact image versions and metrics are recorded in the
deployment manifests and evidence. Request-correlated vLLM traces and complete
dashboard evidence were not verified. Prompt and completion text must not be labels
or trace attributes.

## Why one EC2 host instead of Kubernetes

The learning objective is one full L4 and one disposable inference host. A standalone
EC2 instance exposes the operating-system driver setup, container GPU wiring, and
single-GPU resource limits directly. Docker Compose already exists in the repository
and can run one host's services without adding a scheduler. An EKS cluster would add
a control plane, cluster networking, GPU scheduling/operator setup, and node lifecycle
that do not help validate one accelerator. The repository's EKS contract remains
available for a separate future project. This EC2 lab has a single host failure
domain, no high availability, and no physical tenant isolation.

## Proposed model lifecycle

```mermaid
flowchart LR
  Source[Official model revision] --> Verify[License + revision + artifact digest]
  Verify --> Eval[Versioned deterministic evaluation]
  Eval --> Plan[Immutable release plan]
  Plan --> Approve[Independent approval]
  Approve --> Sequential[Stop known model; load candidate on single L4]
  Sequential --> Check[Readiness + smoke + telemetry]
  Check -->|pass| Champion[Record candidate as champion]
  Check -->|fail| Restore[Reload known-good model/configuration]
```

Sequential deployment and recovery are the default because one GPU may not have room for two loaded models. A zero-downtime or concurrent canary claim requires separate measured memory and execution evidence.

## Provisioning and teardown

```mermaid
flowchart LR
  Preflight[Verify account, region, quotas, pricing, tags, existing resources] --> Source[Terraform isolated root]
  Source --> Plan[Format, validate, exact saved plan review]
  Plan --> Approval[Confirm exact resources, runtime and total <= $25]
  Approval --> Apply[Apply through recorded run monitor]
  Apply --> Configure[Manual setup, then Ansible]
  Configure --> Deploy[Compose, inference, tests, benchmarks]
  Deploy --> Export[Sanitize and export evidence]
  Export --> Destroy[Terraform destroy of this root only]
  Destroy --> Check[Provider-side absence checks]
```

No mutation is allowed before a documented price/quota/capacity and resource-lifetime plan fits the initial ceiling. Budget alerts alone are not a spending cap. This profile must use an independent expiry/cleanup safeguard and terminate compute between execution batches.

## Existing CPU architecture retained

The existing, executed local CPU system is mapped in [the flagship system map](../architecture/flagship-system-map.md). The new EC2 path is separate from the planned EKS Terraform and Kubernetes contract. Later diagrams must distinguish these paths and cite evidence for every component marked as executed.
