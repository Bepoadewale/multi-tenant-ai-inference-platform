# Live rejection of a failed Qwen 7B candidate

**Captured:** 2026-12-01 19:33–19:43 UTC

**Phase:** 9, model evaluation and governed releases

**Repository source:** merged PR #180, `34aff7076181f03ef0739d2cdba192f0f7c1a728`

**AWS execution:** existing project L4 in `us-east-1b`; no infrastructure changes

**Model:** `Qwen/Qwen2.5-7B-Instruct-AWQ`

**Model revision:** `b25037543e9394b818fdfca67ab2a00ecc7dd641`

**Model artifact SHA-256:** `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`

**Suite:** archived `single-l4-qwen-smoke-v1`, SHA-256 `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`

**MLflow run:** `b51819ee46d24fc1b72160341bac0799`

## What happened

The candidate ran sequentially on the single L4 while both tenant gateways were stopped. It passed five deterministic cases and failed one structured-output case. The sanitized report marks the automatic gate `fail`, with `passed_count=5` and `failed_count=1`.

After restoring the active 1.5B champion, the guarded helper validated the host L4, champion manifest and digest, candidate provenance, failed report, matching MLflow metadata, and owner-only identity token file. It sent one authenticated request to the loopback GPU release API. The API returned:

```json
{
  "api_status": 422,
  "candidate_id": "Qwen/Qwen2.5-7B-Instruct-AWQ",
  "failed_count": 1,
  "rejection": "candidate did not pass deterministic evaluation",
  "result": "rejected_before_plan_creation"
}
```

A separate read-only query of the shared SQLite release store found zero plans. The rejected candidate was not promoted or routed to tenant gateways.

## Recovery and independent checks

The first evaluation attempt waited for gateway readiness while the gateways were intentionally stopped. It timed out; the shell recovery trap restored the 1.5B champion and its authenticated smoke passed. The retry removed that gateway readiness check and let Compose wait for the vLLM and MLflow services required by the evaluator.

The controller recovery returned status 0 and its authenticated smoke returned status 0. An independent follow-up verified:

- The active manifest and private `.env` agree on the 1.5B model, revision, and artifact digest.
- The private `.env` remained mode `0600`.
- Both gateway health endpoints and vLLM health returned HTTP 200.
- All 13 Compose services were running.
- The release store contained zero plans.
- The EC2 expiry tag and enabled EventBridge Scheduler target both remained at `2026-12-02T01:58:00Z` for the same instance.

The instance was still running at the verification time. Tracked runtime was approximately 23.76 cumulative GPU hours, and compute-only arithmetic approximately `$19.12` at `$0.8048/hour`; neither is settled billing. The `$40` project cap and 30-hour runtime ceiling remain binding.

## Command and operation record

- Host checkout to merged source: SSM `6ca1f229-b509-4fb3-b7c2-352cea107cd5`.
- Initial Bash wrapper failure before host changes: SSM `c7735e02-0782-4157-861a-aa6e6973d2fa`.
- Candidate startup, readiness timeout, and successful trap recovery: SSM `57b59f7e-3e72-48be-958d-b3f8c6579181`.
- Independent restored champion and 13-service verification: SSM `3311cf83-47c2-4b05-a123-8cb7fcb38e17`.
- Pinned v1 evaluation and automatic champion recovery: SSM `7a48bfd8-d34a-4c45-8887-d8674ca6d9d9`.
- Read-only zero-plan verification before the explicit helper call: SSM `090047a5-5ca5-483c-8b2b-9ee60617f9f4`.
- Live helper response with HTTP 422: SSM `ecea12da-2239-4386-893b-430018210469`.
- Final independent champion, service, and zero-plan verification: SSM `9c8f7314-efe1-4035-b01a-391ed136938d`.

The host retains the sanitized JSON report at `/var/tmp/gpu-lab/evaluation/qwen-7b-awq-v1-failure-20261201-retry2.json`. The report and evaluator stdout were not copied into public Git. No prompt, completion, token, Terraform state, or saved plan is included here.

## Limits

This is one deterministic quality-gate rejection on one L4 host. It does not establish subjective answer quality, independent human approval, candidate deployment, rollback, service high availability, physical GPU isolation, or settled AWS billing. The separate Qwen 7B v3 short-summary answer still needs human assessment.
