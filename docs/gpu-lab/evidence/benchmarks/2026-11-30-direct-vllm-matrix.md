# Direct vLLM matrix evidence — 2026-11-30

## Capture record

- **Capture date:** 2026-11-30 (UTC; raw host timestamps are retained in private result files).
- **Phase / pull request:** Phase 8 / PR #140.
- **Execution:** real AWS EC2 `g6.xlarge` with one NVIDIA L4, run through Systems Manager Session Manager.
- **Model:** `Qwen/Qwen2.5-1.5B-Instruct`, revision `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`, served as `gpu-default`.
- **Runtime:** vLLM `0.34.0`, pinned image `sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`, driver `580.196.11`, CUDA `13.0`, PyTorch `2.14.0+cu130`.
- **Runtime configuration:** `max-num-seqs=2`, `max-model-len=8192`, GPU memory utilization `0.85`.
- **Source SHA in benchmark metadata:** `1a4353bdb83ffb285bde61a5902279cdf77c1ea5`. The host-side version probe was corrected to call the image's `python3`; that probe-only correction does not alter the workload or measurements.
- **Workload:** 11 combinations: short 256/64 tokens at concurrency 1, 2, 4, and 8; medium 1,024/128 at concurrency 1, 2, 4, and 8; long context 4,096/128 at concurrency 1, 2, and 4. Each repetition used 100 measured requests after five warm-ups; each case was repeated three times.
- **Result integrity:** the first short/concurrency-1 result was retained but excluded because a command was accidentally sent to its foreground terminal. The same case was rerun in a separate output directory with the same bounded workload. The summary therefore contains 33 included aggregates (3,300 successful measured requests), one excluded original sample, and one valid replacement sample.
- **Failure count:** zero failed requests across the 33 included runs.

## Observed result

At concurrency one, output throughput was about 70–73 tokens/s. Concurrency two raised it to about 133–141 tokens/s while P50 time per output token stayed around 13.8–14.8 ms. Moving from concurrency two to four or eight added little throughput, but P50 time to first token rose sharply because vLLM was configured to schedule at most two sequences at a time. This is direct-server queueing evidence for this model, host, and workload; it is not a production capacity claim.

For the replacement short/concurrency-1 run, the observed P50 time to first token was 22.75 ms, P50 time per output token was 13.50 ms, P95 inter-token latency was 14.29 ms, P95 end-to-end latency was 876.26 ms, and output throughput was 73.25 tokens/s. It completed 100 measured prompts with zero failures.

The full per-case aggregate record is [`direct-vllm-summary.json`](../../benchmark-results/direct-vllm-summary.json); the figure generated from the same record is [`direct-vllm-summary.png`](../../benchmark-results/direct-vllm-summary.png). Raw vLLM per-request arrays and logs remain in the private host evidence directory and are not in public Git.

## What this proves

- The pinned Qwen model generated real responses using the NVIDIA L4 through vLLM.
- The runner exercised the documented input shapes, warm-up count, repetition count, and client concurrency values.
- The system completed the included 3,300 direct-server requests without reported request failures.
- Time to first token increased substantially above the engine's two-sequence setting while output throughput stopped improving much.

## What this does not prove

- It does not measure authenticated gateway overhead, tenant fairness, quota rejection, or physical GPU isolation.
- Client concurrency above two does not mean those requests execute simultaneously on the GPU; the server's `max-num-seqs` is two.
- The three repetitions are a small laboratory sample, not a confidence interval or production SLO.
- It does not establish multi-model capacity, 7B model performance, settled AWS billing, or production reliability.
