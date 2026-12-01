# Qwen 7B AWQ v3 evaluation on the single L4

- **Date:** 2026-12-01 10:12 UTC.
- **Execution:** real AWS `g6.xlarge` with one NVIDIA L4; host operated through Systems Manager.
- **Platform source:** `7162f42e00a39743342bdbf30bbb00b55de16f03` (merged main, PR #165).
- **MLflow run:** `0fd7a88766d246f89b6afed6c3f15da6` in the current instance's MLflow store.
- **Model:** `Qwen/Qwen2.5-7B-Instruct-AWQ`, revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`.
- **License and format:** the model card reports Apache 2.0 and 4-bit AWQ; its metadata lists 7.61 billion parameters. The pinned vLLM 0.34.0 image loaded the model successfully on this L4. See the [Qwen model card](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-AWQ) and [vLLM 0.34 AWQ documentation](https://docs.vllm.ai/en/v0.34.0/features/quantization/auto_awq/).
- **Model artifact digest:** `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`, computed from the downloaded pinned snapshot on the host.
- **Runtime:** vLLM image `vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`; BF16, 8,192 maximum context and batched tokens, two sequences, 0.85 GPU memory fraction, tensor parallel size 1.
- **Suite:** `single-l4-qwen-smoke-v3`, SHA-256 `225aa989955b8a5d39490aae39f57f82f3998c1aba72bb61ed7aded8813c79dc`.
- **Result:** six deterministic cases passed, zero failed, and the automatic gate passed. The short-summary case is subjective and is explicitly marked for human review. The evaluator returned exit code 2 for that required review; this is not a deterministic failure. No release plan was created.
- **Recovery:** the recorded 1.5B champion was restored through the release controller. The platform source pin remained `7162f42`. The authenticated post-restore smoke passed: three tenant inferences across both gateways, spoofed tenant-header check, invalid identity rejection, unauthorized-model rejection, and streaming.
- **Privacy:** the report contains case IDs, status, token counts, latency, pass flags, and completion hashes. It contains no prompts or generated text. The complete sanitized report is in [2026-12-01-qwen-7b-awq-v3-evaluation.json](2026-12-01-qwen-7b-awq-v3-evaluation.json).

## Per-case measurements

| Case | Result | Input tokens | Output tokens | Latency |
| --- | --- | ---: | ---: | ---: |
| Factual arithmetic | Pass | 42 | 9 | 411.83 ms |
| Structured JSON | Pass; exact object matched | 47 | 18 | 877.76 ms |
| Three instructions | Pass | 51 | 48 | 924.39 ms |
| Short summary | Human review required | 68 | 30 | 596.88 ms |
| Word problem | Pass | 54 | 25 | 494.70 ms |
| Technical explanation | Pass | 56 | 39 | 757.02 ms |
| Invalid JSON request | Pass; HTTP 400 | Not applicable | Not applicable | 2.66 ms |

These seven checks form a small evaluation suite. They are not a general model-quality, safety, throughput, or production-readiness measurement.
