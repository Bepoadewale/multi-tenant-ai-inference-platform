# Ticket 94 — Test bootstrap plan boundaries

## Objective

Strengthen the static safety checks that approve the project's Terraform bootstrap
saved plan. A malformed plan must not silently pass a safeguard because of numeric
coercion or an untested resource setting.

## Starting state

PR #93 merged as `575c1a6` at 10:44:04 UTC; all six required checks passed in run
`46253239603`. The repository already had bootstrap unit tests in
`gateway/tests/test_gpu_ec2_bootstrap_scripts.py`; an earlier assumption that no such
tests existed was incorrect. The existing suite covered several resource and action
checks but had limited negative coverage for specific Budget, storage, and teardown
invariants.

## Finding and implementation

The saved-plan validator converted each Budget threshold with `int()`. That meant a
value such as `50.5` became `50` and could satisfy the allowed `{50, 80, 100}` threshold
set. The validator now requires the plan's threshold to be a numeric value equal to one
of those exact approved values; booleans and strings are rejected.

Additional parameterized tests cover Budget bounds, alert type/threshold/recipient,
DynamoDB billing mode, S3 public-access blocking, bucket ownership, encryption and
versioning, and project-scoped teardown resource names/references.

## Commands and validation

- First direct `python3.12 -m pytest` attempt failed because pytest is not installed in
  the global interpreter. This environment has no project `.venv`; no global packages
  were installed.
- A first focused `uv run --no-project --with pytest --with ruff` run reached the new
  tests and reported 27 passed / 1 failed. The test expected a different error-message
  phrase than the validator actually emitted; the implementation was correct and the
  test expectation was corrected.
- Final focused run:
  `uv run --no-project --with pytest --with ruff python -m pytest -q gateway/tests/test_gpu_ec2_bootstrap_scripts.py`
  — 29 passed.
- Ruff passed for `scripts/gpu_ec2_bootstrap_plan_summary.py` and
  `gateway/tests/test_gpu_ec2_bootstrap_scripts.py`.
- `git diff --check` passed.
- No AWS command, remote plan, apply, resource, GPU execution, model download, or spend.

## Security and cost

The tests use in-memory plan fixtures and fake AWS/Terraform executables. They do not
contact AWS or expose an email address. The $25 limit and separate apply authorization
remain unchanged.

## Acceptance criteria

- [x] Reject unsafe non-exact Budget threshold values.
- [x] Add regression coverage for material bootstrap plan invariants.
- [x] Focused tests, lint, and whitespace validation pass.
- [ ] Required PR checks and review pass; merge PR #94.

## Outstanding work

The Budget recipient, remote backend, exact cloud plan, live capacity, actual expiry
behavior, independent teardown, and explicit apply authorization are still launch gates.
This package proves only local validator behavior.
