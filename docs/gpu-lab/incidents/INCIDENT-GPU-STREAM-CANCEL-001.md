# Incident drill: cancel live GPU inference streams

**ID:** `INCIDENT-GPU-STREAM-CANCEL-001`

**Date:** 2026-12-01

**Phase:** 6, multi-tenant gateway; 10, incident response

**Environment:** one AWS `g6.xlarge` with one NVIDIA L4, two gateways, Redis, and vLLM
**Status:** passed as a controlled laboratory drill; reproducible repository helper is being added for a second run.

## Purpose and expected behavior

This drill checks what happens when a client closes a streaming response after it has
received its first data event. The gateway should stop reading the vLLM stream, release
its process-local active-request gauge, remove the shared Redis concurrency lease, and
continue serving later requests. It tests application-level admission cleanup; it does
not test physical GPU isolation.

## Fault injection and observed behavior

Four signed customer-support requests were sent to the two loopback gateway replicas,
alternating ports 8081 and 8082. Each request asked for a 128-token streaming response.
The client read the first server-sent event and then closed its connection. Prometheus
reported the customer-support active-request gauge returned to zero, and Redis `HLEN`
of `inference:{customer-support}:active-leases` returned zero after each close. Each
request began with HTTP 200. A prompt and response body were never printed or stored.

The controlled interruption completed within the drill's four-second cleanup check
for all four attempts. A separate normal post-cancellation inference is specified by
the new `make gpu-ec2-cancel-stream` helper; it must pass on the repeat run before this
scenario is fully reproducible from the repository.

## Detection, investigation, and root cause

The drill used the gateway's `inference_gateway_active_requests` metric and Redis's
shared active-lease hash. These are direct cleanup signals: both must be zero after
the stream is closed. There was no unexpected service failure and no Prometheus alert
was expected. This drill intentionally injects a client disconnect, rather than an
unplanned production incident.

The implementation closes the upstream streaming client when the downstream response
is cancelled and releases the admission reservation in the gateway's cleanup path.
The observed zero gauge and zero Redis leases show that this behavior worked for the
four tested requests on this host. We did not collect per-request server logs or a
recovery-time distribution.

## Recovery and verification

No service restart was needed. After each disconnect, both admission signals returned
to zero. The complete repository helper will also send one short authenticated
request after the cancellations and require HTTP 200, providing a readiness check
that subsequent work can proceed.

## Limitations and production implications

- This was a controlled one-host test, not a customer incident.
- Two containers on one EC2 instance are not high availability.
- Redis leases provide shared logical accounting; they do not isolate GPU memory or
  compute time between tenants.
- Four cancellations do not cover network partitions, host loss, long-lived stream
  cancellation races, or cancellation during model prefill.
- The drill does not prove that vLLM immediately stops every already-enqueued GPU
  kernel after the client disconnects.
- The current evidence has no prompt or completion content and includes no secret or
  cloud identifiers.

## Evidence

The actual output recorded four HTTP 200 streams, each with a first data event, and
zero active requests and Redis leases after close. See the evaluation and telemetry
snapshot in [`2026-12-01-l4-qwen-evaluation-observability.json`](../evidence/evaluations/2026-12-01-l4-qwen-evaluation-observability.json)
for the same live stack's model provenance and Prometheus point-in-time metrics.
The exact cancellation output and any repeat-run result are recorded in the execution
journal and evidence manifest.
