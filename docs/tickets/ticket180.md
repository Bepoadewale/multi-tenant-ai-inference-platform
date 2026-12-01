# Ticket 180 — Reject a distinct failed candidate through the GPU release API

## Objective

Create a repeatable way to rerun the archived v1 evaluation, then prove that the live release API rejects a distinct failed model before it creates a release plan.

## Research and design

The live route `POST /gpu-release/v1/plans` reads the supplied evaluation run from MLflow. It verifies run status, vLLM/content-policy tags, candidate model and revision, source commit, artifact digest, serving configuration, and deterministic metrics. The route returns HTTP 422 with `candidate did not pass deterministic evaluation` when the MLflow run records a failed gate. That check occurs before plan persistence. The helper therefore validates both the sanitized report and MLflow REST metadata before sending one request.

The helper reads the active champion manifest and its digest, and requires the evaluated candidate's model identity/revision/artifact to differ. It reads the signed `admin` token only from an owner-only identity file, never prints it, and expects the exact quality-rejection response. If the API unexpectedly accepts the candidate, the helper reports failure; do not approve any returned plan.

## Changes

- Archived the original v1 suite from the historical repository commit. Its SHA-256 matches `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`.
- Added `scripts/gpu_ec2_release_rejection.py`, a guarded one-request API test with MLflow/report/champion checks.
- Added `make gpu-ec2-release-rejection` and a focused host-action wrapper.
- Documented the sequential 7B evaluation, sanitized report capture, 1.5B champion restoration, authenticated smoke, and API rejection check.
- Added six unit tests for payload validation, candidate distinction, failed metrics, expected API status, and token non-disclosure.

## Local validation

- `PYTHONPATH=.:gateway/src .venv/bin/python -m pytest -q gateway/tests/test_gpu_ec2_release_rejection.py` — 6 passed.
- Ruff passed for the new helper and tests.
- `bash -n scripts/gpu-ec2-host-action.sh` passed.
- `make -n gpu-ec2-release-rejection` expanded to the expected guarded host command.
- `make gpu-docs-validate` passed for 170 Markdown files.
- `git diff --check` passed; the archived suite JSON parses and its digest matches the historical evidence.

## Security and cost

Only synthetic evaluation traffic is used. The helper checks owner-only token-file permissions and does not print credentials, prompts, or completions. The live API request is sent over loopback after host identity and L4 verification. The model swap has downtime and must use the existing restore-active path. No AWS resources or Terraform state were changed for this code package.

## Outstanding work and acceptance

**Accepted on 2026-12-01:** on the real L4, the pinned Qwen 7B AWQ candidate was evaluated against the archived v1 suite. It passed five cases and failed one deterministic structured-output check. MLflow run `b51819ee46d24fc1b72160341bac0799` records the failed gate. The guarded helper returned HTTP 422 with `candidate did not pass deterministic evaluation` and `rejected_before_plan_creation`. A read-only SQLite query confirmed zero release plans. The helper's output is recorded in the evidence manifest and the sanitized report remains at the host-only path `/var/tmp/gpu-lab/evaluation/qwen-7b-awq-v1-failure-20261201-retry2.json`.

**Recovery and verification:** the candidate was never routed through the gateways. The controller restored the recorded 1.5B champion; its authenticated smoke returned success. An independent SSM check then verified the active manifest and private `.env` model ID, revision, and artifact digest agree; both gateway health endpoints and vLLM health returned HTTP 200; all 13 Compose services were running; and the release-plan database remained empty. AWS read-only checks confirmed the same single L4 and the unchanged enabled expiry at `2026-12-02T01:58:00Z`. No Terraform or infrastructure mutation occurred.

**Troubleshooting retained:** an initial SSM wrapper used Bash `pipefail` directly under `/bin/sh` and exited before host changes. The first candidate attempt then used a readiness helper that waited for the two gateways even though they had intentionally been stopped; it timed out, and the shell recovery trap restored the champion and passed its authenticated smoke. The corrected run let Compose wait for vLLM and MLflow directly while gateways remained stopped. Its sanitized report was inspected through a separate read-only command; after confirming zero plans, the live rejection helper was run once and its 422 response was captured. No model output or bearer token was stored in public evidence.

**Still open:** the 7B v3 subjective review; independent release approval; sequential promotion and verified rollback. The experiment proves deterministic rejection for this distinct candidate only; it does not prove release approval or deployment safety.
