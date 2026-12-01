# Ticket 166 — Re-evaluate the 7B AWQ candidate on merged platform source

## Objective

Run the current Qwen 7B AWQ candidate evaluation against the merged release-controller source and the current MLflow store, preserve sanitized evidence, restore the champion, and verify the gateway afterward.

## Starting state

- PR #165 merged as `7162f42`; its fix keeps platform checkout provenance separate from model-release values.
- AWS identity matched the recorded project account. The single `g6.xlarge` in `us-east-1b` was running, SSM was Online, and Scheduler plus guest timer expiry remained `2026-12-01T19:40:00Z`.
- The host checkout was clean at `7a5a8ce`, its private source pin matched, and the 1.5B champion was active. The 7B AWQ snapshot was not cached; 31 GiB was free on the root filesystem.
- The previous 7B v1 evaluation failed structured JSON. A later one-request constrained-JSON probe passed, but had not passed the full current suite.
- Model-card research verified Apache 2.0 licensing and 4-bit AWQ. vLLM 0.34 documents AWQ support; the exact pinned image had also loaded this model in prior real L4 work.

## Changes and execution

- Fast-forwarded the host to merged source `7162f42`, updated only its private `GPU_SOURCE_COMMIT` pin, and ran guarded `make gpu-ec2-deploy`. Both gateway replicas and vLLM passed readiness.
- Ran the release controller's actual champion restore. It preserved the `7162f42` platform source pin and verified the active model snapshot and services.
- Ran the authenticated smoke with the required expected-account and instance environment. It passed tenant inference, model authorization, invalid-identity, spoofed-header, and streaming checks across both gateways.
- Stopped both gateways during candidate inference, loaded pinned `Qwen/Qwen2.5-7B-Instruct-AWQ` revision `b25037543e9394b818fdfca67ab2a00ecc7dd641`, computed the full snapshot digest, and ran suite v3. No candidate traffic was routed to tenants.
- MLflow run `0fd7a88766d246f89b6afed6c3f15da6` was exported from the current store. The sanitized JSON is retained at `docs/gpu-lab/evidence/evaluations/2026-12-01-qwen-7b-awq-v3-evaluation.json`.
- The release controller restored the recorded 1.5B champion after evaluation. The source pin remained `7162f42`, and the authenticated four-request smoke passed again.
- The combined candidate-evaluation and restore SSM command completed successfully as `7e718906-2735-42c6-9ed9-e578497d8462`.
- No release plan or approval was created. The candidate's automatic checks passed, but the subjective summary still requires human review.

## Result and evidence

- Suite `single-l4-qwen-smoke-v3`, SHA-256 `225aa989955b8a5d39490aae39f57f82f3998c1aba72bb61ed7aded8813c79dc`.
- Six deterministic checks passed, zero failed; `automatic_gate=pass`.
- One short-summary case is marked `human_review_required=true` and has no pass/fail assertion. The evaluator's exit code 2 means human review remains; it does not mean an automatic case failed.
- Model artifact digest: `cda2c325d8901c67da8c1f477f7382f3d369b93c1ea57212f5cfe2ca88959bee`.
- The evidence report contains no prompt or generated text.

## Troubleshooting history

- The first read-only SSM command had a nested-shell quoting error after confirming the host checkout was clean; no host setting changed.
- The first post-restore smoke omitted host identity variables from the smoke process. It stopped with a guarded `ValueError`; rerunning with both identity variables passed.
- The first candidate-preparation script had an escaped-newline syntax error before it changed model settings. Its recovery path restored the champion and verified readiness.
- The AWS CLI's default SSM waiter exhausted its short retry window while the real model load/evaluation remained in progress. A single 60-second monitor watched the same command to completion; no duplicate model operation was sent.
- An MLflow artifact-export attempt used `localhost:5000`, which the server correctly rejected under its allowed-host list. Using the configured Compose service name `mlflow:5000` succeeded.
- The evaluation command's exit code 2 was initially ambiguous from truncated SSM output. The exported report confirmed the deterministic gate passed and the code represented the required subjective human review.

## Cost, security, and limitations

- Tracked cumulative L4 runtime was about 14h20m by 10:18 UTC. Compute-only arithmetic is approximately `$11.55` at `$0.8048/hour`; this is not settled billing. The current 19:40 UTC expiry was not extended.
- The existing `$40` cost cap and 30-hour planning boundary remain in force. The user's 40-hour request remains pending a corresponding cap clarification; no 40-hour expiry was applied.
- Evaluation used synthetic tasks and one shared L4. It does not demonstrate hardware tenant isolation, production safety, or general quality.

## Remaining work

### Current-store quality-gate rejection control (2026-12-01 10:33–10:36 UTC)

- Evaluated the current 1.5B champion artifact on the L4 against the historical
  synthetic v1 suite, using current platform source `7162f42` and the current MLflow
  store. SSM operation `f232b9f8-9b17-4eac-854a-23c4ce97a776` succeeded; MLflow run
  is `b9d56b0afc6b44458eddd0874849c6e0`.
- Four deterministic checks passed and two failed (structured JSON and required
  technical terms). The automatic quality gate failed. The report was exported by
  SSM operation `a7de0750-17da-4598-8b49-f5a01b95afda`.
- The local manifest builder rejected the current report with
  `candidate did not pass deterministic evaluation gates`. No release plan was
  created and the release API was not asked to reject it.
- This demonstrates a real current-store gate rejection, but the model artifact is
  identical to the serving champion. The model/gateway remained active and unchanged;
  this is not distinct-candidate rejection or a release API test. See the sanitized
  [report](../gpu-lab/evidence/evaluations/2026-12-01-qwen-1.5b-v1-current-store-rejection.md).
- First attempt failed before inference because the temporary suite file was mode
  `0600` and unreadable to the unprivileged evaluator container. Changing only that
  synthetic file to `0644` allowed the bounded evaluation to complete.

Human review of the subjective 7B case, independent release approval, actual
sequential promotion and rollback, remaining tenant/incident/observability gates,
final teardown, and educational deliverables remain open. Distinct-candidate
rejection and live release-API rejection remain unproven.
