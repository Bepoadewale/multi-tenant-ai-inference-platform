# Sanitized evidence: bounded model-cache write failure and recovery

- **Captured:** 2026-12-01 20:46–20:49 UTC.
- **Incident:** `INCIDENT-GPU-MODEL-CACHE-ENOSPC-001`.
- **Environment:** real L4 host; pinned vLLM image; existing model-cache volume
  mounted read-only; host source `34aff70`.
- **Source artifact:** largest cached safetensors file was 3,811 MiB.
- **Fault:** a disposable, network-disabled container copied the read-only artifact
  into a 16 MiB `tmpfs`; the write reached 16 MiB and returned `ENOSPC`.
- **Recovery:** temporary container and its partial tmpfs were removed. The
  persistent model-cache volume remained present; vLLM, both gateways, and all 13
  Compose services stayed healthy. Three tenant requests and one stream passed.
- **Independent check:** Redis leases, reservations, and queue counts were zero for
  each tenant; both gateways' active and queue gauges were zero; the 1.5B model
  remained configured; GPU memory returned to 18,471 MiB used and 4,094 MiB free;
  private snapshot permissions were 0700/0600.
- **Limitations:** container-local tmpfs exhaustion only; no host disk or persistent
  volume exhaustion, real vLLM model-load error, production alert, or physical
  isolation was demonstrated.
- **SSM:** fault `daa8729c-8eb5-426c-a6a8-7f1b57c2e571`; independent check
  `07f3dc01-7303-451b-9afa-069ecd04650b`.
