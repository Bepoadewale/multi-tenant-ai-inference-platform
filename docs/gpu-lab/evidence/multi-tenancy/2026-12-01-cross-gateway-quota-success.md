# Cross-gateway research-tenant quota enforcement — 2026-12-01

- **Execution:** real AWS `g6.xlarge`, one NVIDIA L4, region `us-east-1`.
- **Platform source:** `7162f42e00a39743342bdbf30bbb00b55de16f03`.
- **Test helper source:** `1fff1f9`.
- **SSM operation:** `41a31852-7a67-4b6e-976f-1a9c74804149` — Success at
  2026-12-01 11:19:07 UTC.
- **Workload:** two simultaneous requests from the signed `research` tenant, one
  through gateway 8081 and one through gateway 8082.
- **Results:** gateway 8081 returned HTTP 429 with
  `simulated GPU tenant capacity quota exceeded`; gateway 8082 returned HTTP 200
  from `vllm-single-l4` and reported 294 total tokens. The gateway results contain no
  prompt or generated text.
- **Cleanup:** all six Redis counters were zero after the requests: request active
  leases, request reservations, request queue, shared pool allocations, tenant pool
  allocations, and capacity queue. Both gateway active-request gauges were zero.
- **Host recovery:** the helper's exit trap restored the clean host checkout to
  platform commit `7162f42`. No model, Compose service, Terraform state, or expiry
  setting was changed.

This proves that the two gateway replicas share the Redis-backed tenant GPU-slot
capacity limit for this bounded overlap, and that the accepted request reached real
L4 inference. The slot-capacity check runs before the separate request-concurrency
ledger, so this run does not prove that ledger rejected a request. It also does not
prove physical GPU isolation, high availability, or sustained-load behavior.
