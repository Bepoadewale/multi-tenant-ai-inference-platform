# Live tenant request-concurrency check across both gateways

- **Capture time:** 2026-12-01, approximately 13:45 UTC.
- **Phase:** 6 (multi-tenant inference) and Phase 10 (controlled recovery and cleanup).
- **PR and source:** PR #170, merged as `3bad66f9bcf7b8b94eeb85c0425ac697e56da0f1`.
- **Execution type:** real AWS Systems Manager command on the project's single
  `g6.xlarge` with one NVIDIA L4, in `us-east-1`.
- **SSM drill operation:** `d4276805-4817-409c-bfa1-0c4a70ec8573`.
- **Independent post-check:** `93794839-ecbb-48bf-960c-741233b6ae36`.
- **Host source:** clean checkout at `3bad66f`; the private Compose provenance pin
  matched the source. The 13 Compose services remained running and healthy where a
  health check is configured. Gateway 8081, gateway 8082, and vLLM readiness returned
  HTTP 200 after deployment and after the trial.

## What was tested

The synthetic `research` tenant is configured for one concurrent request and one
logical GPU slot. The helper started two identical authenticated requests at a shared
barrier, one through each gateway. The gateway now applies the Redis-backed tenant
request admission before reserving shared GPU capacity, so the competing request can
be attributed to the correct limit.

One request returned HTTP 200 through the vLLM L4 backend and reported 294 total
tokens. The other returned HTTP 429 with rejection layer `tenant_request_admission`
and reason `tenant queue wait exceeded`. The test did not accept a GPU-slot rejection
as proof of the tenant request-concurrency ledger.

After both requests completed, the helper reported zero active tenant leases, zero
reservations, zero queued requests, zero shared GPU allocations, and zero queued GPU
capacity requests. Both gateway active-request gauges were zero. A separate SSM check
re-read the Redis keys and both gateway metrics and found the same zero values. The
L4, serving containers, private token-file mode, and 19:40 UTC guest expiry timer were
also checked. No prompt or completion text was saved.

## Deployment and troubleshooting record

The first guarded deployment attempt stopped before Compose changed services because
the private `GPU_SOURCE_COMMIT` pin still named the prior source (`7162f42`). The host
was clean and the existing services remained healthy. After verifying the exact
private pin and mode `0600`, only that pin was advanced to the merged source; the
guarded deployment then succeeded. A preflight found the short-lived synthetic
research token had expired, so the repository identity generator issued fresh tokens
using the existing Ed25519 key pair. The private and public key hashes stayed the
same, and `tokens.json` remained mode `0600`.

Several post-deployment diagnostic probes initially failed because the host identity
environment was omitted, a gateway readiness probe used a nonexistent path, and a
local SSM command string was malformed. These were diagnostic-only attempts; they did
not change host or AWS resources. The corrected independent check used `/healthz` for
both gateways, `/health` for vLLM, parsed Compose's JSON status output, and verified
all counters and gauges after the trial.

## Limits

This is one bounded two-request test on one shared GPU host. It demonstrates that the
separate logical tenant request-concurrency limit rejected a competing request across
two gateway replicas and that admission state cleared afterward. It does not establish
sustained-load capacity, physical GPU isolation, high availability, or production
reliability. The host continued to run both gateways on the same EC2 instance.
