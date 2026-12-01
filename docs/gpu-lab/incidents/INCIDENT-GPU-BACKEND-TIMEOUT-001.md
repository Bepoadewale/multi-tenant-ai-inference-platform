# Incident drill: bounded inference backend timeout

**ID:** `INCIDENT-GPU-BACKEND-TIMEOUT-001`

**Date:** 2026-12-01, during the live L4 batch

**Phase:** 6, multi-tenant gateway; 10, incident response

**Environment:** one NVIDIA L4 with the private Compose stack and an isolated temporary gateway

**Status:** passed as a controlled timeout and recovery check.

## Purpose and expected behavior

This drill verifies that the gateway enforces a short upstream inference timeout,
returns a bounded error to the client, and releases admission state when vLLM does not
finish within the limit. A separate temporary gateway container used a one-second
`INFERENCE_BACKEND_TIMEOUT_SECONDS` value. The two normal gateway replicas and their
configuration were left unchanged.

## Fault injection and observed behavior

The research tenant sent a synthetic, non-streaming request for 1,024 output tokens to
the temporary gateway. The request returned HTTP 502 after 1.071 seconds, consistent
with the one-second upstream timeout plus request overhead. The research active-request
gauge and Redis active-lease count were both zero after the response. The temporary
gateway container was stopped and removed. Both normal gateway replicas and the
primary vLLM health endpoint returned HTTP 200, and a short authenticated inference
through the normal gateway returned HTTP 200.

## Detection and root cause

The observed symptom was the bounded 502 from the gateway. The injected cause was the
temporary gateway's one-second vLLM client timeout. This is different from a tenant
quota rejection (HTTP 429), an unavailable Redis admission service (HTTP 503), or an
invalid model permission (HTTP 403).

## Recovery and verification

The temporary gateway was removed after the request. The main two gateway replicas
and vLLM remained healthy. Redis lease count and the process-local active gauge both
returned to zero. Prometheus subsequently showed vLLM running requests, waiting
requests, and KV-cache usage at zero. Exact end-to-end recovery latency was not
measured.

## Limitations and production implications

- This tested one bounded timeout against a single-host L4, not a network partition or
  repeated timeout storm.
- The client response does not prove that every vLLM scheduler/kernel action stopped
  at the same instant. The later zero running/waiting/cache values show the engine was
  idle when sampled, but are not a per-request cancellation trace.
- The temporary gateway used the same Redis instance and tenant catalog. It did not
  establish cross-host high availability.
- Production timeout values must account for prompt length, output limits, queue
  time, and the service's latency objective; one second here is only a fault-injection
  value.

## Evidence

The sanitized evidence record shows HTTP 502 at 1.071 seconds, zero active requests,
zero Redis leases, HTTP 200 from both main gateways, and later normal inference. It
contains no prompt, response, token, cloud ID, or instance ID.
