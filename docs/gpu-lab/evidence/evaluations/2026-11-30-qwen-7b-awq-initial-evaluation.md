# Initial Qwen 7B AWQ evaluation — 2026-11-30

## Capture record

- **Phase / PR:** Phase 9 / proposed PR #141.
- **Execution:** real model evaluation on the AWS `g6.xlarge` NVIDIA L4 through
  vLLM; the sanitized report was recorded in the private, temporary MLflow service.
- **Model:** `Qwen/Qwen2.5-7B-Instruct-AWQ`, revision
  `b25037543e9394b818fdfca67ab2a00ecc7dd641`.
- **Artifact snapshot digest:**
  `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`.
- **vLLM image:** `vllm/vllm-openai@sha256:cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`.
- **Evaluation:** suite `single-l4-qwen-smoke-v1`, SHA-256
  `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`;
  MLflow run `3c080877884742f2830f7b0918671437`.
- **Report:** [sanitized evaluation JSON](2026-11-30-qwen-7b-awq-initial-evaluation.json).
  It contains case identifiers, outcomes, timings, usage counts, and safe runtime
  provenance, but no prompt or completion text.

## Results

The automatic gate **failed**: five deterministic checks passed, the structured JSON
check failed, and one subjective summary case remains for human review. The exact
failure was `structured-json`: the model response was not valid JSON under the original
unconstrained request. Arithmetic, numbered instructions, the word problem, required
technical terms, and malformed-input rejection passed.

The candidate was rejected by the release gate. A follow-up uses vLLM's JSON-object
response mode for this task while preserving the exact expected-object assertion. A
separate real L4 request using that mode produced syntactically valid JSON and matched
the expected object. That one-request probe is not a rerun of the full versioned suite,
does not pass the suite's candidate gate, and does not replace the rejection evidence.

## What this proves

- The pinned 7B AWQ model loaded and answered the complete seven-case suite on the L4.
- The report preserves the deterministic failure, and the release gate rejected the
  candidate rather than masking it.
- The runtime can produce the expected JSON object when vLLM JSON mode is requested.

## What this does not prove

- It does not show the revised evaluation suite has passed; that suite must run with a
  new suite hash and new MLflow report.
- It does not establish human approval, model release, rollback, broad model quality,
  production capacity, or settled AWS cost.
