# Single-L4 Inference Benchmark Report

**Status:** the real NVIDIA L4 direct-vLLM matrix and authenticated gateway comparison
completed on 2026-11-30. The pinned
Qwen 2.5 1.5B model served 100 measured prompts per run after five warm-ups across
short, medium, and long-context inputs, with client concurrency up to eight. One
terminal-affected planned run was excluded and repeated in an isolated output
directory; the resulting sanitized data contains 33 included runs, 3,300 completed
requests, and zero request failures. These are lab measurements from one virtualized
L4 host, not production SLOs. The benchmark-window compute allocation is calculated
below; full telemetry correlation and settled project-cost reconciliation remain
pending.

## Purpose

The lab measures whether one NVIDIA L4 can serve the selected model with useful
latency and throughput while the gateway enforces synthetic tenant controls. It
separates direct vLLM behavior from the full gateway path. It also captures the cost
and reliability trade-offs needed to decide what to optimize next.

The benchmark code and workloads are in:

- [`run_vllm_matrix.py`](../../benchmarks/gpu_inference/run_vllm_matrix.py) for the
  direct serving matrix.
- [`run_gateway_benchmark.py`](../../benchmarks/gpu_inference/run_gateway_benchmark.py)
  for authenticated tenant requests and the exploratory direct/gateway comparison.
- [`workloads.json`](../../benchmarks/gpu_inference/workloads.json) for the
  context-bounded synthetic workload shapes.
- [`CUDA performance lab`](../../benchmarks/cuda_performance/README.md) for
  synchronized PyTorch and vector-add experiments.

## Evidence boundary

The current run was performed on one EC2 `g6.xlarge` with an NVIDIA L4, driver
580.196.11, CUDA 13.0, PyTorch 2.14.0+cu130, vLLM 0.34.0, and the pinned Qwen revision
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. The benchmark metadata records source
commit `1a4353b`; the runtime-version probe was patched on the host to use the image's
`python3` executable, with the repository fix reviewed separately. The raw result
files were private on the EC2 host and are not part of the retained repository
evidence; the host has since been destroyed. The committed summary contains aggregate
metrics only and excludes the terminal-affected sample. It is not a benchmark of the
gateway.

| Result class | Current state | May be reported as |
| --- | --- | --- |
| Workload matrix | 33 planned direct-serving runs completed, plus one isolated replacement run | Actual vLLM measurements on the L4; one terminal-affected original sample is retained but excluded |
| Gateway benchmark | Completed on the L4 through both loopback gateway replicas | An exploratory five-request sequential comparison and 18-request concurrent tenant run are recorded; small samples do not establish production SLOs |
| Direct vLLM serving | 3,300 included requests across 11 input/concurrency cases | P50/P95/P99 metrics and measured throughput are recorded in the sanitized JSON |
| Authenticated GPU requests | Three signed tenants served through both gateway replicas, including streaming | Authorization smoke passed; separate gateway benchmark and quota/failure tests remain |
| GPU memory/utilization | DCGM and vLLM metrics are present in Prometheus; sampler captured time-series during the direct matrix | Full workload/telemetry join and capacity conclusions remain pending |
| CUDA matmul, Triton, and Nsight Systems | CUDA precision checks, Triton vector add, and a separate Nsight Systems capture of CUDA C++ vector addition ran on the L4 | Kernel and CUDA API timeline summaries are captured; this is not an LLM profile, and Nsight Compute is unavailable |
| AWS cost | Benchmark-window compute allocation and complete lifecycle estimate are in `COST_REPORT.md` | These are estimates, not project-tagged settled billing; IPv4, storage, shared bootstrap resources, tax, and other adjustments are excluded |

## Direct vLLM results from the L4 batch

Each row below is the median of three included repetitions. Each repetition sent 100
measured prompts after five warm-ups. Whiskers in the linked chart show the minimum
and maximum of the three repetition-level aggregates; they are not confidence
intervals. Short input is 256 tokens, medium is 1,024 tokens, and long context is 4,096
tokens. Requested outputs were 64 tokens for short and 128 tokens for the other shapes.
The vLLM engine used `max-num-seqs=2`, so client concurrency above two primarily
measures queueing plus batched execution, not the number of active GPU sequences.

| Input shape | Input/output tokens | Client concurrency | P50 time to first token (ms) | P50 time per output token (ms) | P95 inter-token latency (ms) | P95 end-to-end latency (ms) | Output throughput (tokens/s) | Failed requests |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Short | 256 / 64 | 1 | 22.91 | 13.54 | 14.32 | 878.98 | 73.00 | 0 |
| Short | 256 / 64 | 2 | 40.50 | 13.79 | 14.59 | 910.68 | 141.03 | 0 |
| Short | 256 / 64 | 4 | 930.73 | 13.87 | 14.64 | 1,809.28 | 141.77 | 0 |
| Short | 256 / 64 | 8 | 2,740.88 | 13.90 | 14.66 | 3,621.34 | 141.51 | 0 |
| Medium | 1,024 / 128 | 1 | 26.94 | 13.61 | 14.38 | 1,760.13 | 72.89 | 0 |
| Medium | 1,024 / 128 | 2 | 42.34 | 14.00 | 14.75 | 1,824.58 | 140.72 | 0 |
| Medium | 1,024 / 128 | 4 | 1,841.95 | 14.03 | 14.77 | 3,633.98 | 141.24 | 0 |
| Medium | 1,024 / 128 | 8 | 5,474.64 | 14.05 | 14.80 | 7,267.54 | 141.01 | 0 |
| Long context | 4,096 / 128 | 1 | 40.65 | 14.01 | 14.70 | 1,826.37 | 70.20 | 0 |
| Long context | 4,096 / 128 | 2 | 50.40 | 14.78 | 15.54 | 1,938.99 | 132.69 | 0 |
| Long context | 4,096 / 128 | 4 | 1,952.43 | 14.82 | 15.60 | 3,839.28 | 133.45 | 0 |

The main result is that concurrency 2 nearly doubles output throughput relative to
concurrency 1, while P50 time per output token stays near 14 ms. Increasing client
concurrency from 2 to 4 or 8 adds little output throughput because the engine is
configured for two active sequences, but it sharply increases time to first token and
end-to-end latency as requests wait. Long prompts reduce output throughput from about
141 tokens/s to about 133 tokens/s at concurrency 2 and slightly raise decode time.
These observations support measuring queue time and enforcing admission limits before
the GPU is saturated. They do not establish production capacity or a universal tenant
quota.

The isolated replacement run for the terminal-affected short/concurrency-1 case
reported P50 time to first token 22.75 ms, P50 time per output token 13.50 ms, P95
inter-token latency 14.29 ms, P95 end-to-end latency 876.26 ms, and output throughput
73.25 tokens/s. It completed 100 prompts with zero failures and is included as the
third valid repetition. See
[`direct-vllm-summary.json`](benchmark-results/direct-vllm-summary.json), its compressed
copy, and the [measured chart](benchmark-results/direct-vllm-summary.png). The
reproducible plotting code is
[`plot_gpu_benchmark_summary.py`](../../scripts/plot_gpu_benchmark_summary.py).

## Authenticated gateway comparison

The authenticated runner executed on the same L4 host against direct vLLM and both
loopback gateway replicas. The sequential comparison used five very short requests in
each phase with eight output tokens. The concurrent phase sent 18 requests at client
concurrency six, split evenly across the customer-support, internal-engineering, and
research identities. It retained only status codes, timings, tenant names, and
runtime-reported token counts; the report confirms `content_saved: false`.

| Phase | Requests | Successful | Rejected | P50 latency (ms) | P95 latency (ms) | P50 client-side wait (ms) | Successful requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct sequential baseline | 5 | 5 | 0 | 51.262 | 54.195 | 104.642 | 19.260 |
| Gateway sequential baseline | 5 | 5 | 0 | 102.424 | 104.643 | 208.338 | 9.783 |
| Authenticated concurrent gateway | 18 | 6 | 12 | 107.559 | 220.862 | 133.991 | 13.742 |

The small sequential sample produced a rough gateway-minus-direct P50 difference of
51.162 ms. Treat this as an observation only: the two phases were not isolated from
model scheduling, cache state, background containers, or warm-up effects. The
concurrent phase recorded HTTP 200 for one of six customer-support requests, two of
six internal-engineering requests, and three of six research requests; the other 12
responses were HTTP 429. Prometheus's cumulative `single-l4-logical` capacity series
showed 12 rejected decisions across those tenants and one queued customer-support
decision at collection time. The metrics come from both gateway processes and Redis
backs their shared admission state. This demonstrates bounded logical admission under
load on the lab host. It does not provide physical GPU isolation, guarantee tenant
fairness, or prove a server-side latency SLO. See the sanitized
[`gateway benchmark report`](benchmark-results/gateway-benchmark-20261130.json) and
its compressed copy.

## Benchmark-window compute allocation

The 33 included direct-vLLM aggregates record 3,300 successful measured requests,
5,318,100 prompt tokens, 345,600 generated tokens, and 3,157.599 seconds of benchmark
run duration in total. The excluded terminal-affected original is not counted; its
isolated replacement is included. The recorded On-Demand compute rate is `$0.8048` per
hour. Allocating only the sum of the recorded run durations gives:

```text
benchmark hours = 3,157.599 seconds / 3,600 = 0.87711 hours
compute estimate = 0.87711 hours × $0.8048/hour = $0.7059
cost / 1M input tokens = $0.7059 × 1,000,000 / 5,318,100 = $0.133
cost / 1M output tokens = $0.7059 × 1,000,000 / 345,600 = $2.043
cost / 1M total tokens = $0.7059 × 1,000,000 / 5,663,700 = $0.125
cost / successful request = $0.7059 / 3,300 = $0.000214
```

These are compute-only estimates for the measured benchmark windows. They do not
include warm-up work if it fell outside recorded run duration, service idle time,
driver/model setup, other inference and evaluation, public IPv4, encrypted disk,
shared state/lock/Budget resources, tax, billing adjustments, or the cost of failed
and rejected requests. They are not invoice rates and should not be compared with a
production provider price without matching the same cost boundary and workload.

For a deliberately conservative lifecycle allocation, assigning all tracked L4
compute across the project to the 345,600 output tokens in this matrix yields about
`$14.00 per million output tokens` (`$4.84 × 1,000,000 / 345,600`). That allocation
also charges CUDA work, installation, model load, incidents, and other experiments to
this one benchmark, so it is an upper-bound allocation exercise rather than a marginal
serving cost. Tracked L4 runtime across three lifecycles is 6h 00m 38s, with a
compute-only estimate of `$4.84`; full project costs and settled billing remain
unknown. The sanitized run aggregates in
[`direct-vllm-summary.json`](benchmark-results/direct-vllm-summary.json) provide the
token and duration totals used above.

## First L4 attempt — 2026-11-30

Manual vLLM inference succeeded on the pinned L4 host. A direct chat request returned
HTTP 200 in 0.274403 seconds with 37 input and 3 output tokens. One stream reached its
first content in 0.040393 seconds and ended in 0.066582 seconds with 38 input and 3
output tokens. These are single observations from short synthetic prompts. They do not
support percentile latency, throughput, concurrency, cost-per-token, or SLO claims.

The CUDA matrix experiment used an FP32 reference computed from the same inputs after
conversion to FP16. The old elementwise comparison failed on 257 of 1,048,576 values;
the maximum absolute difference was 0.0293731689453125. The process exited before it
wrote any timing file. Separate diagnostics reported FP16 relative L2 errors of
0.0002077, 0.0002068, and 0.0003025 for sizes 256, 512, and 1024; BF16 relative L2
errors were 0.001662, 0.0016608, and 0.0024164. PR #138 proposes a relative L2 gate
plus a maximum-error to reference-RMS gate and records both metrics. Those diagnostics
inform the proposed limits but do not prove the new gate passes on the L4. Rerun it
before accepting timings. The second batch measured BF16 maximum error divided by
reference RMS at `0.0218`, above the then-current `0.02` limit. The limit is now `0.03`
with tests that still reject `0.031`; this is a workload-specific validation setting,
not a general BF16 accuracy guarantee. No timings were written. See
[ticket #138](../tickets/ticket138.md).

## Experiment questions and current findings

The completed direct and gateway measurements answer several of these questions. The
remaining host/GPU telemetry join, cost allocation, and capacity conclusions still
need teardown-time reconciliation and must remain labeled as incomplete.

1. **Input length:** the 4,096-token input lowered output throughput at concurrency two
   from about 141 to 133 tokens/s and increased time per output token from 14.00 to
   14.78 ms. This is one 1.5B model, one L4, and three repetitions per shape.
2. **Output length:** this matrix does not isolate output length; it changes context
   shape and requested output length between some workloads. Do not infer an
   output-length effect from these rows.
3. **Concurrency:** with `max-num-seqs=2`, concurrency two nearly doubled throughput
   versus one. Concurrency four and eight added little throughput but sharply
   increased TTFT and end-to-end latency from queueing.
4. **Gateway overhead:** the five-request sequential P50 difference was about 51 ms.
   The sample is exploratory and not isolated from scheduling, cache state, or
   background load, so it is not a stable overhead estimate.
5. **Host/GPU telemetry:** metrics were sampled, but the complete per-run join and
   interpretation remain outstanding.
6. **First visible limit:** this matrix shows queueing above the configured two active
   sequences; it does not establish which production bottleneck would occur first.
7. **Cost:** the benchmark-window compute estimate is `$0.000214` per successful
   direct request and `$2.043` per million output tokens. The conservative full-second-
   lifecycle allocation is about `$14.00` per million output tokens. Both exclude important
   costs and are explained above; settled project billing remains unavailable.
8. **Overload:** the authenticated concurrent run returned 12 HTTP 429 responses out
   of 18. Shared logical-capacity counters recorded the rejections; cancellation and
   reservation-leak recovery drills remain outstanding.

## Fixed workload plan

The direct serving matrix prepares 100 measured prompts per run after five warm-up
requests, with three repetitions for each selected case. Its default is 11 cases:

| Shape | Input tokens | Output tokens | Concurrency levels |
| --- | ---: | ---: | --- |
| Short | 256 | 64 | 1, 2, 4, 8 |
| Medium | 1,024 | 128 | 1, 2, 4, 8 |
| Long context | 4,096 | 128 | 1, 2, 4 |

Concurrency 16 is opt-in after lower levels demonstrate adequate memory and error
margin. The profile currently sets vLLM `--max-num-seqs=2`; client concurrency above
two measures waiting and scheduling around that engine cap. It does not mean all
client requests run simultaneously on the GPU. The context window candidate is 8,192
tokens; actual rendered token counts must be checked before sending a workload.

The authenticated gateway benchmark uses three synthetic identities and a bounded
request set. Its client timeout is 15 seconds and the runner permits at most 60
requests; the executed concurrent phase sent 18 requests at concurrency six. It
records status, latency, token usage, and client-side semaphore wait, but not prompts,
completions, bearer tokens, response bodies, or raw error details.

## Method

Before the paid run:

1. Recheck the AWS account, applied quota, instance offering, signed package indexes,
   model revision/license/digest, vLLM image digest, Terraform state, and current
   all-in cost estimate.
2. Ensure the exact reviewed plan, expiry, $25 ceiling, and evidence-export steps are
   approved. The GPU batch must fit the current remaining budget and authorized
   runtime.
3. Run `make gpu-benchmark-plan` and `make gpu-gateway-benchmark-plan` on the local
   workstation. These commands do not contact AWS or an inference service.
4. On the authorized EC2 host, verify one L4, pinned software, and healthy vLLM,
   gateways, Redis, and monitoring before the benchmark.
5. Record host and model metadata; perform warm-ups; synchronize CUDA kernel timing
   experiments; run the serving matrix with its fixed bounds; export sanitized
   results before teardown.
6. Stop or reduce load on GPU memory pressure, rising queue, repeated timeout, or
   budget/runtime reserve risk. Do not extend the instance window implicitly.

vLLM's serving client measures API-level request behavior, not individual CUDA kernel
duration. Kernel-level comparisons use the separate synchronized CUDA C++, PyTorch,
and Triton lab. Nsight Systems captured one short CUDA timeline, and optional
Nsight Compute counters are kept out of normal timing runs because replay and counter
collection affect execution. A bounded Triton result and a separate profiled CUDA C++
vector-add result are recorded below. Nsight Compute is unavailable on this host. The
exact commands and counter-permission limits are in the
[CUDA lab guide](../../benchmarks/cuda_performance/README.md).
Direct-versus-gateway P50 differences are exploratory because requests can observe
different scheduling, cache, and network state; they are not a pure gateway-overhead
measurement. Client semaphore wait is generated by the benchmark client, not the
server's queue.

## Required run metadata

| Field | Value |
| --- | --- |
| Capture timestamp (UTC) | 2026-11-30; run timestamps span 13:08:35–14:13:27 UTC |
| Source commit | `1a4353bdb83ffb285bde61a5902279cdf77c1ea5` |
| AWS region and instance type | `us-east-1`, `g6.xlarge` |
| GPU model and reported memory | NVIDIA L4, 23,034 MiB |
| NVIDIA driver / CUDA driver API | Driver `580.196.11`; `nvidia-smi` reports CUDA compatibility `13.0` |
| CUDA Toolkit / PyTorch | CUDA Toolkit `13.0.3` (`nvcc 13.0.88`); PyTorch `2.14.0+cu130`, runtime CUDA `13.0` |
| vLLM image digest and version | vLLM `0.34.0`, `sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484` |
| Model ID, revision, license, artifact digest | `Qwen/Qwen2.5-1.5B-Instruct`; revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`; Apache-2.0; `model.safetensors` SHA-256 `dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee` |
| Precision / context / sequence cap | BF16; maximum context 8,192 tokens; `max-num-seqs=2`; GPU memory utilization `0.85` |
| Warm-up and repetitions | Five warm-ups and 100 measured requests per repetition; three repetitions per case |
| Request shape / concurrency / duration | 11 cases: 256/64 tokens at concurrency 1, 2, 4, 8; 1,024/128 at 1, 2, 4, 8; 4,096/128 at 1, 2, 4. Included run durations total 3,157.599 seconds. |
| Instance start/stop and cumulative GPU hours | This matrix recorded 0.87711 benchmark hours; cumulative project L4 runtime is 6h 00m 38s across three lifecycles. |
| Estimated full-batch cost and assumptions | Benchmark-window compute allocation `$0.7059` at `$0.8048/hour`; it excludes idle/setup and other services. Full lifecycle compute-only estimate is `$4.84`, not settled billing. |
| Actual settled billing | Pending AWS billing settlement |

## Results

The table in “Direct vLLM results from the L4 batch” reports the median of three
run-level aggregates for each of 11 workload cases. Across the 33 included runs, the
sanitized file records 3,300 successful requests, 5,318,100 input tokens, 345,600
output tokens, and 3,157.599 seconds of measured run duration. The ranges below are
minimum to maximum across those 33 run-level aggregates; they are not per-request
percentiles or confidence intervals. See the committed JSON for per-case values and
the chart generated from those values.

| Shape | Concurrency | Successful requests | Failures | TTFT P50/P95/P99 | TPOT / ITL | Output tokens/s | Peak VRAM | GPU utilization |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| All 33 included runs, min–max of run-level aggregates | 1–8 | 3,300 total | 0 | TTFT P50: 22.682–5,476.111 ms; P95: 23.798–5,496.041 ms; P99: 27.144–5,499.927 ms | TPOT P50: 13.497–14.828 ms; P95: 13.537–14.859 ms; P99: 13.547–14.870 ms; P95 ITL: 14.293–15.610 ms | 64.188–141.860 | Not retained in the sanitized run summary | Not retained in the sanitized run summary |

Report each value with units, sample count, repetition count, and source artifact.
Include failed runs and partial results. Do not replace a failed sample with a
successful rerun without retaining the original result.

## Cost calculations

Record the complete batch cost estimate as:

```text
estimated batch cost = instance hours × current hourly rate
                     + public IPv4 cost
                     + gp3 storage/runtime charges
                     + Terraform state and lock storage requests
                     + scheduled expiry charges
                     + data transfer and image/model download allowance
                     + applicable tax and contingency
```

Use settled billing when it is available. If billing has not settled, label the
result “estimated” and show the assumption dates. Do not call AWS Budget alerts a
spending limit.

```text
estimated cost per successful request = full batch cost / successful requests
estimated cost per 1M input tokens    = allocated batch cost / measured input tokens × 1,000,000
estimated cost per 1M output tokens   = allocated batch cost / measured output tokens × 1,000,000
```

If the same shared GPU cost is divided by input tokens and then output tokens,
present those as two separate allocation views; do not add them as independent
charges. State the allocation method, include failed requests in full batch cost,
and report cost per successful evaluation task as a separate outcome metric.

## Analysis template

For every experiment, answer:

- **Question:** what operational decision was this run intended to inform?
- **Design:** what input shape, repetitions, warm-up, concurrency, and timing method
  were used?
- **Result:** what did the raw data show, with units and sample count?
- **Explanation:** why did the behavior occur? Which phase or resource was limiting?
- **Expectation:** did this match the prediction? What evidence supports that view?
- **Next change:** what single controlled variable should be tested next?
- **Limits:** what sample size, virtualization, cache, or measurement issue affects
  confidence?

## Evidence links to fill after execution

| Artifact | Status |
| --- | --- |
| Sanitized direct vLLM aggregate JSON | Captured: 33 planned results plus one isolated replacement; one uncertain raw result marked excluded |
| Sanitized authenticated gateway report | Captured; 18 concurrent requests, six successes, 12 logical capacity rejections |
| GPU/host telemetry samples | Prometheus and DCGM metrics were sampled during the run; no sanitized time-aligned run/telemetry join is committed. The host has been destroyed, so do not claim a completed correlation. |
| Benchmark charts generated from actual data | Direct vLLM chart generated from included raw aggregates |
| Exact commands and source SHA | Captured in per-run metadata; benchmark run used source SHA `1a4353b` |
| Cost estimate and settled billing status | Benchmark-window compute allocation and full project compute-only estimate recorded above; project-tagged settled billing unavailable |
| Evidence manifest entry and PR/commit | See evidence manifest, direct benchmark evidence note, and this report's reconciliation PR |

## Current static evidence

- Direct vLLM benchmark command matrix and context checks: see the
  [benchmark preparation guide](../../benchmarks/gpu_inference/README.md).
- Authenticated client safety and bounds: see [ticket #60](../tickets/ticket60.md)
  and [interview preparation](INTERVIEW_PREPARATION.md).
- Current price assumptions and runtime-based project estimates: see
  [cost report](COST_REPORT.md). Cost Explorer remains estimated and account-wide.
- The direct matrix is real L4 execution. Its evidence was exported before the
  project GPU root was destroyed and independently verified empty. It does not measure gateway overhead,
  establish production SLOs, prove physical tenant isolation, or represent settled AWS
  billing. Sanitized GPU evidence was exported before the authorized host was
  destroyed and the scoped cleanup was independently verified.

## Triton vector-add experiment — 2026-12-01

**Question:** Does the pinned Triton installation compile and execute a simple custom
kernel on the L4, and does its result match a PyTorch reference?

**Design:** After a failed first attempt identified missing Python development headers,
the host received Ubuntu's `python3.12-dev` package manually. On the standard Ubuntu
24.04 `g6.xlarge` with one NVIDIA L4, driver 580.196.11, CUDA 13.0, PyTorch
2.14.0+cu130, and Triton 3.8.0, the guarded repository command ran one bounded case:
1,048,576 FP32 elements, 256 elements per block, three warm-ups, ten timed repeats,
and a 60-second maximum runtime. CUDA events measured kernel execution, and each sample
was synchronized. The kernel output passed an exact comparison against PyTorch.
Sanitized samples are in
[`2026-12-01-triton-vector-add.json`](evidence/benchmarks/2026-12-01-triton-vector-add.json).

| Measure | Observed result |
| --- | ---: |
| Median kernel time | 0.037376 ms |
| Median effective byte rate | 313.5367 GiB/s |
| Correctness | Passed exact PyTorch comparison |
| Repetitions | 10, after 3 warm-ups |

The effective byte rate counts two reads and one write for every FP32 element. It is
not a measurement of physical DRAM traffic; the arrays may be served partly from cache,
and the derived number can exceed the device's DRAM bandwidth. This small single-kernel
result does not predict LLM serving performance. The command initially failed because
`/usr/include/python3.12/Python.h` was missing; adding `python3.12-dev` fixed compilation.
PR #157 adds that package to Ansible; automated host installation and a post-merge run
remain to be verified. PyTorch also warned that NumPy was absent from its separate venv;
Triton compilation and this kernel still succeeded. No GPU utilization sample was
captured during the very short Triton run.

### Post-merge automation check — 2026-12-01

After PR #157 merged as `1929e93`, the guarded Ansible configuration ran twice on the
same verified host. Both runs ended with `ok=34`, `changed=0`, `failed=0`, and
`unreachable=0`. The `python3.12-dev` package had already been installed manually to
repair the first Triton compile, so these successful no-change runs verify the Ansible
role's converged and repeatable state, but do not demonstrate Ansible installing the
package from an absent state. Removing the package simply to replay that transition
would add unnecessary host risk; the remaining limit is recorded honestly.

The merged `gpu-ec2-triton` wrapper then ran the same bounded workload: 1,048,576 FP32
values, block size 256, three warm-ups, ten synchronized CUDA-event samples, and a
60-second limit. Exact PyTorch comparison passed. The record now includes the verified
L4, `g6.xlarge`, `us-east-1`, driver `580.196.11`, CUDA `13.0`, PyTorch `2.14.0+cu130`,
Triton `3.8.0`, and source SHA `1929e93bac41e338c489cecef99400cfafd4b84c`.

| Measure | Post-merge observed result |
| --- | ---: |
| Median kernel time | 0.066 ms |
| Median effective byte rate | 177.5568 GiB/s |
| Correctness | Passed exact PyTorch comparison |
| Repetitions | 10, after 3 warm-ups |

This short result differs from the earlier 0.037376 ms sample. The runs are too small
to establish a performance trend; the effective byte rate remains cache-sensitive and
does not measure DRAM traffic. The standalone PyTorch environment still emits a warning
that NumPy is missing, but Triton compilation and execution passed. Sanitized samples
and host metadata are in
[`2026-12-01-triton-vector-add-post-ansible.json`](evidence/benchmarks/2026-12-01-triton-vector-add-post-ansible.json).

## Nsight Systems vector-add experiment — 2026-12-01

**Question:** Can Nsight Systems on the configured L4 capture a real CUDA launch and
show how much time the sample spends in CUDA API calls versus the GPU kernel?

**Design:** CUDA Toolkit 13.0's `nvcc` was installed at `/usr/local/cuda/bin/nvcc` but
was not on the root SSM shell's `PATH`. The first `make gpu-cuda-vector-add` attempt
failed with `nvcc: No such file or directory`. Adding that existing directory to the
command's `PATH` compiled and ran the repository's L4-guarded CUDA C++ vector-add. The
program used 1,048,576 FP32 elements, 5 warm-ups, and 20 measured repeats. Nsight
Systems 2025.3.2.474 profiled the same bounded program with CPU sampling and context
switch tracing disabled. The exact command, raw-report path, and sanitized summary are
in [`2026-12-01-nsys-vector-add.json`](evidence/benchmarks/2026-12-01-nsys-vector-add.json).

| Profile result | Observed |
| --- | ---: |
| CUDA kernel launches | 25 |
| Total GPU kernel time | 170,815 ns |
| Kernel median / range | 6,784 ns / 6,688–7,423 ns |
| CUDA API `cudaMalloc` time | 114,983,131 ns across 3 calls |
| CUDA API `cudaMemcpy` time | 1,103,485 ns across 3 calls |
| GPU copy-engine transfer | 8.389 MB host-to-device; 4.194 MB device-to-host |
| Correctness | Passed CPU/GPU comparison |

The API summary attributes most traced API time to the three `cudaMalloc` calls in
this short process. That includes first-use allocation/context effects and should not
be generalized to steady-state serving. The profile includes 5 warm-up and 20 measured
kernel launches; its timing is instrumented and must not be compared as a controlled
speedup against the unprofiled run. The byte-rate calculation remains cache-sensitive.
There are no NVTX ranges in this program, so the NVTX summary was skipped. Nsight
Compute was not found in the host `PATH`; no performance-counter data is claimed.
The raw `.nsys-rep` and SQLite files stay outside the repository in a mode-0700
directory.
