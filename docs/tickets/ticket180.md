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

**Prepared:** archived suite, API helper, tests, and runbook.

**Pending:** execute the v1 suite on the L4, independently restore and verify the 1.5B champion, then observe HTTP 422 from the live release API for the distinct failed candidate. If the model does not fail the archived deterministic gate, do not fabricate a failure or send a release request. The 7B v3 subjective review and overall independent release/promotion/rollback gates also remain open.
