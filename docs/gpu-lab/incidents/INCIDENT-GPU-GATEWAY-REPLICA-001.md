# Incident: one gateway replica stopped and recovered

**Incident ID:** `INCIDENT-GPU-GATEWAY-REPLICA-001`

**Date:** 2026-12-01 UTC

**Status:** Recovered; the tracked helper passed a real L4 run and independent post-check

**Environment:** one AWS `g6.xlarge` with one NVIDIA L4; both gateways share the same EC2 host

## Summary

Gateway 2 was deliberately stopped to check whether gateway 1 could continue serving a tenant request. Gateway 2 became unreachable. Gateway 1 completed authenticated inference through vLLM on the L4 with HTTP 200 and 35 reported tokens. Restarting gateway 2 exposed a timing gap: Docker reported the container started before its HTTP readiness endpoint had recovered. The first immediate probe received a connection reset. A separate recovery check waited for readiness, sent another authenticated L4 request through gateway 2, and verified all ten Redis admission counters and four gateway active-request gauges had returned to zero.

The first manual exercise was independently verified recovered by 17:34:27 UTC. The interval from the initial drill start at 17:30:45 UTC to that verification was about 3 minutes 42 seconds. This is an upper bound to verified recovery, not a precise service-restoration time; the restart trap may have restored the process earlier.

After the retry logic was fixed, the committed helper passed a live replay at 17:55:21 UTC in 4.656 seconds. It observed gateway 2 unreachable, got HTTP 200 L4 inference through gateway 1, restarted gateway 2, and got HTTP 200 L4 inference through gateway 2. A separate check at 17:56:45 UTC confirmed gateway 2 container health was `healthy`, both gateways and vLLM returned HTTP 200, an additional authenticated L4 request succeeded, and all ten Redis counters and four gateway gauges were zero.

## Expected behavior

- Stopping `gateway-2` should make only its local endpoint unavailable.
- `gateway-1` should remain ready and complete an authenticated L4 request.
- Restarting `gateway-2` should restore readiness and inference.
- Redis admission reservations and gateway active-request gauges should return to zero.

## Fault injection and observed behavior

The test used Docker Compose to stop only `gateway-2`, then restarted that service. No EC2, network, IAM, or Terraform resource was changed.

| Check | Observed result |
| --- | --- |
| Preflight | Both gateways and vLLM returned HTTP 200; token file mode was 0600. |
| Gateway 2 fault | Its readiness endpoint became unreachable after its container was stopped. |
| Service through gateway 1 | Authenticated vLLM/L4 inference returned HTTP 200; 35 total tokens were reported. No response content was saved. |
| First restart probe | Docker had started the container, but an immediate HTTP connection reset occurred before readiness. The check exited instead of retrying that socket error. |
| Independent recovery | Both gateway health endpoints and vLLM returned HTTP 200. Authenticated inference through gateway 2 returned HTTP 200 with 35 total tokens. |
| Admission cleanup | All ten Redis counters and four gateway active gauges were zero after recovery. |
| Host state | All 13 project Compose services were running in the read-only preflight and the post-recovery check confirmed the inference dependencies healthy. |

## Detection and investigation

The SSM command result showed that the outage path worked and gateway 1 served traffic. Its recovery phase failed on `ConnectionResetError` immediately after `docker compose start`. That exception is an operating-system socket error, not an HTTP readiness response. The inline wait loop caught URL and HTTP errors but omitted general `OSError`, so it never retried the expected startup race. A shell `trap` requested another gateway-2 start when the command exited. The independent recovery operation then waited for both gateway endpoints and vLLM before sending a request.

No alert or dashboard was consulted during this drill. This did not test external paging or prove a gateway loss alert exists.

## Root cause and fix

The service recovered; the first recovery check was too narrow. Container start and application readiness are separate events. The retry helper now catches `OSError` (including `ConnectionResetError`) and retries until a fixed 60-second deadline. The tracked helper also verifies successful inference through the surviving gateway, successful inference after recovery, and zero admission state. Unit tests cover the connection-reset retry and reject responses that do not prove L4 inference.

During an early helper attempt, the gateway returned HTTP 401. Sanitized token metadata showed that the four-hour synthetic research token had expired by 538 seconds. The service and admission state remained healthy. The identity generator reissued synthetic tokens with the existing Ed25519 keypair; the private/public key hashes did not change, the token file remained mode 0600, and the new test token had about 14,399 seconds remaining. The helper was updated to report HTTP status without recording response content. The later replay and independent check passed.

## Recovery verification

The independent SSM checks waited for both gateway health checks and vLLM readiness, completed real L4 inference through gateway 2, and checked Redis/gateway admission state. Both recovery after the manual exercise and the post-check after the tracked helper returned success. These checks permit the drill to be called recovered; the failed inline probe alone would not.

## Production implications and limits

This exercise shows one gateway container can be stopped while the other serves a request on the same host. It does not prove host-level high availability, fault tolerance to EC2 loss, load-balancer failover, zero downtime, sustained capacity, or physical tenant isolation. Both gateways and vLLM share the same EC2 instance, network namespace boundaries, Redis service, and L4.

## Evidence

See the [sanitized drill record](../evidence/incidents/2026-12-01-gateway-replica-failure.json), ticket #177, and the execution journal. SSM operation identifiers and raw outputs are retained in the private execution record, not copied here. Prompts, completion text, tokens, AWS account ID, instance ID, and addresses are not retained.
