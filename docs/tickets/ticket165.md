# Ticket 165 — Keep platform source provenance separate from model releases

## Objective

Ensure a model promotion or rollback changes only model-serving settings. The guarded
`GPU_SOURCE_COMMIT` value must continue to identify the platform checkout so that a
later deployment can verify its source, while each model manifest retains the commit
used to evaluate that model candidate.

## Starting evidence

- The active champion manifest records source `c32b446`; the clean host checkout and
  private `GPU_SOURCE_COMMIT` now identify source `7a5a8ce`.
- `scripts/gpu_release_controller.py` included `GPU_SOURCE_COMMIT` in the model
  environment update map. Restoring the older champion would therefore rewrite the
  host pin to `c32b446`, causing the next guarded deployment preflight to reject the
  checkout mismatch.
- A real earlier 7B AWQ evaluation report records a deterministic structured-JSON
  failure. The local release manifest builder correctly rejects it with
  `candidate did not pass deterministic evaluation gates`.
- An authenticated attempt to submit that historical run through the live release API
  returned HTTP 503 because the current MLflow store no longer contains the old run;
  a read-only lookup returned `RESOURCE_DOES_NOT_EXIST`. No release plan was created.
  The sanitized evaluation report remains in the repository and is the source for the
  local gate check. This did not test a live release API quality rejection.

## Proposed change

- Exclude `GPU_SOURCE_COMMIT` from model-serving environment updates.
- Before applying a candidate, require its evaluation source commit to match the single
  valid platform source pin in the private environment file.
- Preserve the host source pin during both candidate application and champion restore.
- Add regression tests for pin preservation, malformed or duplicate pins, candidate
  source mismatch, and rollback behavior.
- Clarify the platform-source and model-evaluation provenance distinction in the GPU
  release runbook.

## Validation

- Release controller, release API, and release-control suites: 32 passed.
- Ruff check passed for the changed Python files.
- Documentation link validation passed across 159 Markdown files.
- `git diff --check` passed.
- No AWS resource or host configuration has been changed for this ticket.

## Remaining work

The source fix is local and must pass PR checks before the real candidate evaluation,
independent approval, sequential release, and rollback proceed. Candidate quality
rejection can be demonstrated using an evaluation produced in the current MLflow
store; the historical 7B report cannot be submitted through that store because its
run record is absent.
