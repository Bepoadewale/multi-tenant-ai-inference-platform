# Ticket #189 — Record the third retry-drill failure and pause point

## Objective

Preserve the live retry attempt and independent recovery accurately, diagnose the mismatch between the helper and gateway source, and leave a resumable checkpoint.

## Observed result

After PR #187 merged and the clean host checkout was updated to `c7e1564`, guarded SSM command `76ebb4e2-331c-413e-bf46-f610908c240e` ran 22:30:58.949–22:31:33.949 UTC. It failed at the bounded gateway-attempt assertion because the response was not the expected HTTP 502. The helper reported vLLM restored in 32.469 seconds but did not retain the actual HTTP status, response headers, request IDs, or route metric delta.

Read-only check `15c70678-92e0-44a4-b385-a5fcce5eb115` at 22:32:14–22:32:15 UTC confirmed the L4, all 13 Compose services, vLLM and both gateway health endpoints at HTTP 200, zero admission state, and research backend-error counter zero. It did not run tenant inference.

## Source finding and uncertainty

`Router.choose` raises HTTP 503 with `Retry-After: 5` if no model target is healthy, before backend dispatch. That path does not add an `X-Request-ID` header or increment the existing backend-error request counter. This explains why the helper's expected 502/backend-error delta may be incompatible with the platform's fail-fast routing behavior. The actual live status was not captured, so 503 is an inference, not an observed result.

## Decision and remaining work

The retry drill is not accepted. The owner asked to stop at the checkpoint. No route metric/header fix, further live injection, or expiry change was made. On explicit resume: add route-rejection observability and request correlation; update the helper to verify the expected route-unavailable response, retry hint, distinct IDs, metric delta, and no backend dispatch; run focused CI; only then consider another bounded GPU attempt under the remaining budget.

The larger project remains incomplete: model review/promotion/rollback, dashboard/trace exports and cost correlation, clean-room reproduction, evidence export, scoped teardown, settled billing, and final report/guide/handbook/interview/PDF deliverables remain.

