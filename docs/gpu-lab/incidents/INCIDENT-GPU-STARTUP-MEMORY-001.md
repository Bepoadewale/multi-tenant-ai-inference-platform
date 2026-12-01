# Incident drill: failed vLLM startup under single-GPU memory pressure

**ID:** `INCIDENT-GPU-STARTUP-MEMORY-001`

**Date:** 2026-12-01, during the live L4 batch

**Phase:** 5, vLLM startup; 4, GPU memory; 10, incident response

**Environment:** one NVIDIA L4 with the Compose vLLM service already serving Qwen 1.5B

**Status:** actual startup failure and recovery observed; the experiment exposed a test-command mistake and was stopped safely.

## Expected behavior and what was attempted

The intent was to demonstrate a candidate model startup failure without replacing the
currently serving model. The command attempted to override `GPU_MODEL_ID` for a
one-off Compose vLLM service. Compose interpolates the service command from its env
file before applying `docker compose run -e`, so the attempted override did not change
the model command. The one-off process attempted to start another copy of the pinned
Qwen model while the primary copy was already loaded on the same L4.

This command mistake is recorded because it changed the actual fault scenario. Do
not reuse this override procedure; a later candidate model release must replace the
single serving process sequentially.

## Observed failure

The second vLLM engine failed during startup and exited with code 1. Its private log
reported: `No available memory for the cache blocks` and explained that the KV cache
uses GPU memory left after weights, activations, CUDA graphs, and warm-up. The main
model was already using most of the L4 framebuffer. The failed process was removed by
the one-off Compose `--rm` behavior. This was a real single-GPU memory-pressure
failure, caused by attempting a second model server, not by the intended missing-model
path.

## Detection, investigation, and root cause

The failure was detected from the one-off process exit code and its recorded root
error. The resource conflict was a second vLLM process sharing the same 24-GiB-class
L4 while the champion process remained loaded. The attempt did not first prove that
memory was available for two model copies; it should not have been made with the
primary model resident. Compose's env interpolation also meant the test did not
exercise the proposed invalid model ID.

## Recovery and verification

The one-off process exited and its container was automatically removed. The primary
vLLM endpoint and both gateway replicas returned HTTP 200. A new signed tenant
inference through the primary gateway returned HTTP 200. `nvidia-smi` then showed
18,471 MiB in use and zero GPU utilization; Prometheus reported zero running requests,
zero waiting requests, and zero KV-cache usage at a later idle sample. The main model
did not require a reload. Exact recovery time was not recorded.

## Corrective action and prevention

- Do not start a second vLLM process on the L4 while the serving model is loaded unless
  a measured memory budget proves that both copies fit with KV-cache and runtime
  overhead. For this 1.5B BF16 configuration, use a sequential replacement.
- To test an invalid Compose interpolation value, provide a separate reviewed env
  file or use a Compose override that changes the service command before creating the
  container. Do not rely on `docker compose run -e` to rewrite a command already
  interpolated from `.env`.
- Before a real candidate replacement, stop tenant gateways, preserve the verified
  champion manifest, replace the only vLLM process, and use the release controller's
  rollback path if candidate readiness or inference checks fail.
- This experiment is evidence of memory pressure and retained-service recovery. It
  does not demonstrate the release controller's candidate rollback, which remains to
  be tested.

## Limitations

The accidental duplicate startup was a controlled but avoidable test setup error. It
caused no observed outage, but it was not a production-quality fault-injection
procedure. We did not induce host-level GPU out-of-memory termination or crash the
primary serving model. The logs are kept privately and were not committed.

## Evidence

The sanitized record reports startup exit code 1, primary vLLM and both gateways at
HTTP 200, successful post-failure inference, container removal, and the later GPU and
vLLM idle snapshot. It contains no model text, tokens, GPU UUID, account/instance ID,
or host name.
