

# Ticket #187 — Preserve the retry failure when recovery also fails

## Objective

Make the bounded retry drill report the original failure stage and its recovery outcome separately, so a future investigation is diagnosable without another blind interruption.

## Current state

PR #186 is merged as `3e79c09`. Its live follow-up attempt still exited with a recovery readiness timeout. The process ended at 21:50:48 UTC according to the SSM record; an independent read-only check at 21:51:36 UTC found vLLM and both gateways ready, all 13 services running, the L4 at baseline, and tenant admission state clear. A later authenticated smoke passed. The gap between the recorded command result and independent readiness is unexplained. The original request-stage detail was masked by recovery reporting. There was no third attempt.

## Change under review

- Keep the original failure stage and message separate from recovery failure.
- Include measured recovery duration and last observed vLLM container state in a readiness timeout.
- Report both failures without replacing the primary cause.
- Add focused tests for primary failure preservation and combined recovery failure reporting.

## Validation

Seven focused tests passed locally, along with Ruff lint/format checks before the documentation checkpoint. Re-run `make gpu-docs-validate`, `git diff --check`, Ruff, and the focused test before publishing. CI must pass before merge. No cloud operation is part of this PR.

## Failure cases and limits

Both live attempts are inconclusive failures. The first returned a generic runtime error and independent recovery was healthy. The second reported a vLLM readiness timeout in the restoration path; independent checks shortly afterward found the stack healthy. No HTTP failure statuses, request count, metric delta, or retry amplification factor are established from these attempts. The fix improves diagnostics; it does not prove the underlying live drill will pass.

## Next actions

- [ ] Finish local docs/source validation.
- [ ] Commit and open focused PR #187.
- [ ] Pass required GitHub CI.
- [ ] Leave live fault injection for a later session after reviewing current AWS expiry, runtime, cost, and preserved diagnostics; do not repeat blindly.
