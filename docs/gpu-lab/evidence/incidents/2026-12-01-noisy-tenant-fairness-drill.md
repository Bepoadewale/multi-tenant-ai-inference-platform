# Controlled L4 noisy-tenant and cross-tenant service drill

## 1. Incident title and identifier

**Title:** Research concurrency rejection while customer support remains serviceable

**Identifier:** `INCIDENT-GPU-NOISY-TENANT-001`
**Classification:** Planned, reversible laboratory fault-injection drill. This was not a production incident or service outage.

## 2. Date and affected components

The trial ran on 2026-12-01 from 16:04:41.959 to 16:04:53.959 UTC. The independent recovery check completed at 16:06:36.392 UTC. It exercised the `research` and `customer-support` synthetic tenants, gateway replicas on ports 8081 and 8082, Redis-backed request admission, vLLM, and one NVIDIA L4 on `g6.xlarge` in `us-east-1b`.

The source was merged PR #172, commit `71964c487c2089b7ce0d3622e8f8adf52d6b6016`. Its current-head CI run [46682511851](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46682511851) passed all six required jobs, including the local clean-room job.

## 3. Expected behavior

The `research` tenant is limited to one active request. One bounded research inference should be admitted; a second should be rejected by the tenant request-admission layer. While the admitted research inference is still active, `customer-support` should complete a real vLLM request through the other gateway. Redis reservations, queues, GPU slot counters, and gateway active gauges should all return to zero.

## 4. Fault-injection procedure

The guarded host command was `GPU_EC2_NOISY_TENANT_CONFIRM=run make gpu-ec2-noisy-tenant`. The helper sent exactly three requests: a research request allowing up to 1,024 output tokens through gateway 8081, a second research request allowing 16 tokens through gateway 8082, and a customer-support request allowing 32 tokens through gateway 8082. It observed the first research request become active before issuing the other requests, sampled both tenant gauges while support inference ran, and required support to finish before research. The host wrapper limited the drill to three minutes.

The helper first verified the L4, service readiness, token file permissions, and that admission state was clear. It did not flush Redis. It retained no prompt or generated response text.

## 5. Observed result and detection

The helper returned `passed=true` in 12.613 seconds. The first research request returned HTTP 200 through `vllm-single-l4` with 655 total tokens. The competing research request returned HTTP 429 from `tenant_request_admission`, reason `tenant queue wait exceeded`. Customer support returned HTTP 200 through `vllm-single-l4` with 77 total tokens. The helper observed both tenants active at the same time and confirmed support finished before the research request.

The controlled admission rejection was the expected signal. No alert fired because the short, policy-compliant test did not indicate a service outage or sustained saturation. No dashboard or trace screenshot was captured; the sanitized result and independent SSM output are the retained evidence.

## 6. Investigation and root cause

There was no unexpected production-style failure to diagnose. The tested behavior came from the configured research concurrency and queue-wait limits in shared tenant admission. The helper explicitly rejects a GPU-slot capacity response as evidence, so the HTTP 429 cannot be mistaken for a different limiter.

The team considered two false-success explanations: the second tenant might only recover after research ended, or the second research request might be rejected by shared GPU capacity. The test checks both conditions directly. Neither occurred: support completed during observed research activity, and the rejection identified `tenant_request_admission`.

## 7. Deployment issue and fix

A first guarded deployment attempt (`bdce9896-714f-4c5b-ac03-b51f5819d9d6`) fast-forwarded the host checkout but stopped while updating the private `GPU_SOURCE_COMMIT` pin because a nested Python snippet had a quoting error. It failed before Docker Compose changed any service. The pin was then updated with a corrected command and preserved mode `0600`; guarded deployment operation `d5ebb7de-fd70-4b2f-9b72-0d3d5b7a7eb7` deployed the exact merged source successfully in 13 seconds.

## 8. Recovery verification

A separate SSM operation (`40e626b0-1966-48d1-bd93-31eaa1218f51`) independently verified that all 13 Compose services were running; gateway 8081, gateway 8082, and vLLM health endpoints returned HTTP 200; the host source and private source pin matched the merged commit; and the host still exposed one NVIDIA L4. All 10 inspected Redis counters and all four gateway active gauges were zero. The synthetic token file remained mode `0600`.

The recovery check completed 1 minute 54 seconds after the trial began. This is cleanup verification time, not a measured service recovery time, because the service remained healthy throughout.

## 9. AWS, cost, prevention, and limitations

No Terraform apply, instance replacement, expiry change, or new AWS resource occurred. The one L4 remained running under the enabled 19:40 UTC expiry. At 16:09 UTC, the budget guard passed and the applied G/VT quota was 4 vCPUs. The cumulative runtime was approximately 20.18 hours and compute-only arithmetic approximately USD 16.24 at USD 0.8048/hour. The 30-hour full-run estimate is USD 37.09 under the USD 40 project ceiling; a 40-hour estimate is USD 49.45 and exceeds that ceiling. These are estimates, not settled billing. Cost Explorer returned no December row for the project tag, which does not prove zero spend.

The startup gauge initialization prevents a fresh gateway from omitting idle tenant series. The helper stays fixed-size, refuses dirty admission state, verifies cleanup, and avoids saving request content. In production, tenant request limits still provide logical application controls only. They do not isolate GPU memory or compute hardware. The test covered one request pair and one other-tenant request on a single host; it does not prove arbitrary-load fairness, sustained capacity, hardware isolation, high availability, or production reliability.

## 10. Evidence references

- Sanitized machine-readable result: [`2026-12-01-noisy-tenant-live.json`](../multi-tenancy/2026-12-01-noisy-tenant-live.json)
- Live test SSM operation: `5acf9e1b-2c18-48d8-818a-a104f3e9085d`
- Independent recovery SSM operation: `40e626b0-1966-48d1-bd93-31eaa1218f51`
- PR #172: https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/172
- Current execution history: [`EXECUTION_JOURNAL.md`](../../EXECUTION_JOURNAL.md)
