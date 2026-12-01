# Ticket 179 — Replay the 7B human-review case and verify recovery

## Objective

Repeat the pinned 7B AWQ evaluation so the owner can review the subjective summary, restore the recorded champion, and preserve sanitized evidence of the evaluation and recovery.

## Relevant implementation

The single NVIDIA L4 cannot serve both model versions concurrently. The gateways were stopped before changing the three model identity/digest fields in the host environment. The pinned 7B AWQ artifact was checked against its recorded digest before deployment. A shell recovery trap invoked the release controller's `restore-active` path regardless of evaluator outcome.

## Outcome

- Qwen 7B AWQ loaded on the live L4 and the v3 evaluator completed.
- Six deterministic checks passed, zero failed. The evaluator returned exit code 2, correctly signaling that its subjective short-summary case needs a human assessment.
- The MLflow replay is `4cb70e7caf4b4648b4a3657d805c552a`.
- The summary was shown directly for human review and not retained in the repository or sanitized evaluation artifact.
- The recorded 1.5B champion was restored. Authenticated smoke passed both gateway readiness checks, vLLM readiness, spoofed-header policy, invalid identity rejection, unauthorized-model rejection, three tenant inference requests, and streaming.
- A separate SSM invocation independently verified the L4, readiness, active/configured 1.5B model revision, and all 13 Compose services.
- No release plan was created and no model was promoted.

## Failed approaches and warnings

- The first read-only SSM command lacked the guard's expected account and instance variables; it failed before any host operation. The corrected guard passed.
- A first interactive command exceeded the remote `sh` input limit and reported `File name too long`; it made no service change. The retry used Bash and chunked input without writing a remote script file.
- MLflow emitted non-fatal warnings because the container could not resolve UID 65532 and did not have Git available. Evaluation and artifact publication still succeeded.
- Docker warned that the existing model-cache volume was not created by the current Compose project. The volume was left unchanged.

## Validation and evidence

- The pinned snapshot digest matched the recorded SHA-256.
- The candidate vLLM readiness endpoint returned HTTP 200 before evaluation.
- The champion restore and authenticated smoke passed.
- Independent post-check SSM command: `fb6e9020-c9cc-4f4e-a4bd-8819b7bb08b5`.
- Evidence is in the [replay record](../gpu-lab/evidence/evaluations/2026-12-01-qwen-7b-awq-v3-human-review-replay.json), the [evaluation notes](../gpu-lab/evidence/evaluations/2026-12-01-qwen-7b-awq-v3-evaluation.md), and the execution journal.
- Documentation validation passed for 169 Markdown files; the evidence JSON parses; `git diff --check` passed.

## Security, cost, and limitations

Only synthetic evaluation traffic was used. No credentials, prompts, or generated summary text were committed. The service experienced temporary downtime during sequential candidate evaluation. No Terraform or AWS resource mutation occurred. Runtime and compute cost remain estimates; the existing 30-hour runtime ceiling and `$40` cap remain binding.

## Acceptance status

**Accepted:** the repeatable evaluation, safe restore, authenticated smoke, and independent post-check are evidenced.

**Pending:** the owner must assess whether the short summary faithfully represents the prompt without unsupported claims. Overall model-release acceptance is incomplete.
