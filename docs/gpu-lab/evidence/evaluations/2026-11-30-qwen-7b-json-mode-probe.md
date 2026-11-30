# Qwen 7B constrained JSON probe — 2026-11-30

- **Type:** one real AWS L4/vLLM request, executed through SSM. It is a focused probe,
  not a versioned evaluation run or release gate.
- **Model:** `Qwen/Qwen2.5-7B-Instruct-AWQ`, revision
  `b25037543e9394b818fdfca67ab2a00ecc7dd641`; snapshot digest
  `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`.
- **Runtime:** vLLM 0.34.0 image digest
  `cf5b2fdd087eb4f6d261736967cc5cde974bd22ff4df50365f8fa419b6b4c484`, L4,
  served model `gpu-default`, BF16 runtime configuration.
- **Request:** same synthetic structured-output task as the suite, with
  `response_format: {"type":"json_object"}`, temperature 0, and 128 output tokens.
- **Observed result:** response parsed as JSON and exactly equaled
  `{"name":"Ada","role":"engineer"}`; 47 input tokens, 18 output tokens, 918.95
  ms end-to-end. Only this metadata was retained; response text was not saved.
- **Limit:** this does not rerun the full evaluation suite or establish candidate
  acceptance, human review, release, or rollback.
