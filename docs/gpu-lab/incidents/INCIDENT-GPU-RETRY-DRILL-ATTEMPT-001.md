# Retry amplification drill attempts — inconclusive failure and recovery

## Incident identity and scope

- **Date:** 2026-12-01 UTC
- **Component:** gateway-to-vLLM failure handling and host recovery helper
- **Project phase:** 10, controlled incidents
- **Severity:** bounded laboratory test; no customer traffic
- **Status:** drill acceptance criteria not met; service recovered

## Expected behavior

A guarded synthetic client operation should make at most two gateway attempts while the named vLLM Compose service is unavailable. The helper should observe the bounded responses, distinct request IDs and backend-error metric delta, restore vLLM, verify tenant admission cleanup, and run authenticated inference smoke.

## What happened

The first attempt (SSM `caac7f6e-3ca8-4c9b-bfa7-666c37f8f113`, 21:32:33–21:33:12 UTC) exited with a generic runtime error. Its cleanup attempted vLLM restoration. Independent verification at 21:33:59 UTC found all 13 services running, vLLM and both gateways ready, and tenant admission state clear. The research backend-error counter was zero. The helper did not retain the assertion stage, so the exact cause and request outcomes are unknown.

The second attempt (SSM `7945ed37-a8f3-4cdf-9a11-6e3d0e776742`, AWS-recorded 21:50:13.020–21:50:48.020 UTC) exited because its restoration stage did not see vLLM readiness within four minutes. The recovery error masked the primary request-stage error. An independent read-only check at 21:51:36 UTC found vLLM and both gateways returning HTTP 200, all 13 services running, expected L4 identity, baseline GPU state, and zero Redis/gateway admission state. Later authenticated smoke passed three tenant inferences, streaming, spoofed tenant-header protection, invalid identity rejection, and unauthorized model rejection. A read-only metric query found the research backend-error counter at zero.

The difference between the helper's four-minute readiness timeout and the independent healthy check 48 seconds after the recorded command completion is unexplained. No exact 502 count, attempt count, request-ID count, or metric delta was established for the second attempt. At that point no third attempt had yet been run; the later follow-up is recorded below.

## Detection and investigation

The helper returned nonzero and named its restoration stage. Read-only SSM checks then verified service readiness, Compose state, GPU baseline, and tenant admission cleanup. A separate authenticated smoke verified API behavior. The gateway metric query did not show backend-error increments. No prompts, outputs, tokens, credentials, account identifiers, or private host logs were copied into this report.

## Root cause and alternatives

The root cause of the retry-drill assertion failure remains unknown. The known code defect is that the `finally` recovery path replaced the primary failure context when recovery also errored. A second uncertainty is the mismatch between the helper timeout and subsequent readiness observation. Possible causes include delayed/ambiguous SSM command completion or transient readiness behavior, but evidence is insufficient to select one. These are hypotheses, not findings.

## Recovery and prevention

Both attempts were followed by successful independent readiness and tenant smoke checks. A local code change preserves the original stage and error separately from recovery error, records recovery duration, and captures the last vLLM container state at timeout. Seven focused local tests passed. This improves future diagnosis but does not establish that the live drill passes. No additional fault injection is recommended until the preserved records and timing are reviewed and a new run is justified by the current expiry and budget.

## Impact and limits

The service recovered and later smoke passed. No infrastructure change or Terraform operation occurred. This controlled lab event does not establish production reliability, exact retry amplification, successful backend failure accounting, or the cause of the timing discrepancy. The GPU runtime/cost snapshot is separately recorded in `COST_REPORT.md`; it is an estimate, not settled billing.

## Follow-up attempt — 2026-12-01 22:30–22:32 UTC

After PR #187 merged, the host checkout was fast-forwarded from `3e79c09` to `c7e1564` after its tracked worktree passed a clean check. The first SSM source-update command used `set -o pipefail` under SSM's `/bin/sh` and failed on that shell option before any Git operation. The corrected command used POSIX `set -eu` and fast-forwarded `main`; no Compose service was changed.

The guarded retry attempt `76ebb4e2-331c-413e-bf46-f610908c240e` ran 22:30:58.949–22:31:33.949 UTC and failed during `bounded-gateway-attempts`: the response was not HTTP 502. The helper did not include the actual status, response headers, request IDs, or route metric delta, so those are unknown. It reported vLLM recovered in 32.469 seconds.

Independent read-only SSM check `15c70678-92e0-44a4-b385-a5fcce5eb115` ran 22:32:14.753–22:32:15.753 UTC. It verified the L4, all 13 Compose services, vLLM and both gateway health endpoints at HTTP 200, baseline GPU memory/utilization, zero tenant admission state, and research `backend_error` metric count zero. No tenant inference was run in this independent check.

Source inspection found that `Router.choose` raises HTTP 503 with `Retry-After: 5` if no target is healthy. That branch executes before backend dispatch and does not set `X-Request-ID` or increment the backend-error request counter. This is consistent with the live non-502 result but is not proof of the actual status because the helper omitted it. No route-rejection metric currently records this fail-fast path. A route-rejection counter, request-ID header, and corrected drill expectations are reasonable fixes; they were not implemented because the owner requested stopping. No additional retry attempt was made.

The drill remains incomplete. This is a bounded laboratory failure and recovery report, not evidence of the exact HTTP status, successful retry amplification, or production reliability.
