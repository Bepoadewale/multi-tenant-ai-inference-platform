# Cross-gateway quota probe — initial live attempt

- **Time:** 2026-12-01 11:08 UTC.
- **Execution:** real AWS `g6.xlarge`, one NVIDIA L4, source `6856521`.
- **SSM operation:** `50525902-89dd-47bd-9d76-5dda0a751701`.
- **Requests:** the research tenant sent one bounded request through each gateway.
  The observed responses were one HTTP 200 and one HTTP 429.
- **Cleanup:** before validating the response pair, the helper observed the research
  tenant's Redis active lease, reservation, and queue counts at zero, and both
  gateway active-request gauges at zero. Its exit trap returned the host checkout to
  merged source `7162f42`.
- **Outcome:** this run did not pass the test because the helper did not recognize
  the 429 reason. It is not proof of which quota layer rejected the request and is
  not recorded as successful cross-gateway quota evidence.
- **Privacy:** no prompt, completion, authorization token, account number, endpoint,
  or IP address is retained.

The gateway source has two Redis-backed admission checks: tenant GPU-slot capacity
is checked before the request concurrency ledger. The earlier helper expected only
the second layer and did not record the rejection body. The next helper version
tracks both counter sets and maps known rejection details to safe categories. The
unknown reason from this attempt remains unknown; source review alone does not prove
which path ran.
