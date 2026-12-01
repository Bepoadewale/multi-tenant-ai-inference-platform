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

The difference between the helper's four-minute readiness timeout and the independent healthy check 48 seconds after the recorded command completion is unexplained. No exact 502 count, attempt count, request-ID count, or metric delta is established. No third attempt was run.

## Detection and investigation

The helper returned nonzero and named its restoration stage. Read-only SSM checks then verified service readiness, Compose state, GPU baseline, and tenant admission cleanup. A separate authenticated smoke verified API behavior. The gateway metric query did not show backend-error increments. No prompts, outputs, tokens, credentials, account identifiers, or private host logs were copied into this report.

## Root cause and alternatives

The root cause of the retry-drill assertion failure remains unknown. The known code defect is that the `finally` recovery path replaced the primary failure context when recovery also errored. A second uncertainty is the mismatch between the helper timeout and subsequent readiness observation. Possible causes include delayed/ambiguous SSM command completion or transient readiness behavior, but evidence is insufficient to select one. These are hypotheses, not findings.

## Recovery and prevention

Both attempts were followed by successful independent readiness and tenant smoke checks. A local code change preserves the original stage and error separately from recovery error, records recovery duration, and captures the last vLLM container state at timeout. Seven focused local tests passed. This improves future diagnosis but does not establish that the live drill passes. No additional fault injection is recommended until the preserved records and timing are reviewed and a new run is justified by the current expiry and budget.

## Impact and limits

The service recovered and later smoke passed. No infrastructure change or Terraform operation occurred. This controlled lab event does not establish production reliability, exact retry amplification, successful backend failure accounting, or the cause of the timing discrepancy. The GPU runtime/cost snapshot is separately recorded in `COST_REPORT.md`; it is an estimate, not settled billing.
