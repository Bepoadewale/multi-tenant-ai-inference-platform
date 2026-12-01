# Sanitized evidence: bounded CUDA allocation failure and recovery

- **Captured:** 2026-12-01 20:41–20:42 UTC.
- **Incident:** `INCIDENT-GPU-MEMORY-ALLOCATION-001`.
- **Environment:** real AWS NVIDIA L4; existing Qwen 1.5B champion; host source
  `34aff70`.
- **Baseline:** 4,094 MiB GPU free at idle; 18,471 MiB in use.
- **Fault:** disposable PyTorch container measured 3,901 MiB free after CUDA
  initialization and attempted a 4,157 MiB tensor. It received
  `CUDAOutOfMemoryError` within a strict five-GiB allocation bound.
- **Recovery:** temporary container removed; GPU returned to 18,471 MiB used,
  4,094 MiB free, and zero utilization. Three tenant requests and one stream passed;
  all 13 Compose services stayed up.
- **Independent check:** Redis leases, reservations, and queued requests were zero
  for all three tenants; all active/queue gauges were zero on both gateways. The
  active model remained Qwen 1.5B; private host snapshot permissions were 0700/0600.
- **Limitations:** disposable-process allocation failure, not a vLLM process OOM,
  production alert, capacity guarantee, or physical isolation test.
- **SSM:** fault `77fb2161-038b-4924-95cb-0cd7001dd9cc`; independent check
  `7dfaa159-8755-45d7-90ca-d9418d1b5147`.
