# Ticket 82 — Validate the GPU expiry schedule target

**Status:** [PR #82](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/82) is open and rebased onto `main` after PR #81 merged as `4fa8d97`. Earlier implementation head `3c50b00` passed all six jobs in run `46143239396`; that result predates this rebase. Current-head CI is required; no AWS operation.

## Objective

Verify the saved Terraform plan schedules the exact project-scoped one-time action
that terminates the single GPU EC2 instance. A matching deadline alone does not prove
that the schedule will shut the host down.

## Current state

PR #81's validator checked the schedule's UTC expression, enabled state, one-time
flexible window, and date. It did not inspect the saved plan's schedule group or
target action. A plan could therefore pass the summary while invoking a different AWS
operation. After PR #81 merged, its review surfaced two further P2 gaps: the checked
network group was not bound to the instance, and the expiry action/input/role were not
bound to the exact project instance. This PR checks the project group and action; PR
#83 checks the expiry resource bindings, and PR #84 checks the full network topology.

## Design and implementation

- Require the schedule name and group to match the project's exact GPU environment.
- Require the target ARN to be EventBridge Scheduler's AWS SDK integration for
  `ec2:TerminateInstances`.
- Keep the exact UTC deadline, enabled state, and flexible time window disabled.
- Print the operation in the summary so a human reviewer can see what the expiry does.
- Add negative fixtures for an unrelated group and a Lambda invocation target.

## Acceptance criteria

- [x] Accept a plan with the project group and EC2 termination action.
- [x] Reject a schedule in an unrelated group.
- [x] Reject a schedule invoking a different AWS action.
- [x] Keep the exact reviewed deadline and one-time schedule checks.
- [x] Pass the focused plan and wrapper tests, Ruff, and diff checks.
- [x] Publish PR #82 on top of #81 and pass all six checks on earlier implementation head `3c50b00`.
- [ ] Pass CI on the current restacked head `5ff9d3e`.
- [ ] Receive owner review; no merge or AWS apply is authorized by this ticket.

## Validation and troubleshooting

```bash
uv run --with pytest --with ruff --no-project --python 3.12 \
  pytest -q gateway/tests/test_gpu_ec2_plan_summary.py gateway/tests/test_gpu_ec2_scripts.py
uv run --with ruff --no-project --python 3.12 ruff check \
  scripts/gpu_ec2_plan_summary.py \
  gateway/tests/test_gpu_ec2_plan_summary.py \
  gateway/tests/test_gpu_ec2_scripts.py
git diff --check
```

The initial edit to the schedule condition missed a boolean `or`; the syntax review
found it before the test run, and it was fixed. The focused suite passed 35 tests and
Ruff reported no issues on the earlier implementation branch. After rebasing onto `main`, the same 35 tests pass, Ruff passes, and `make
gpu-docs-validate` checks 33 files. Terraform formatting, validation, and 12 mocked
Terraform cases pass. Current-head CI remains pending.

## Security, cost, and evidence limits

The checked fixture represents the expected Terraform JSON shape, and the project's
Terraform mock test separately checks the configured expiry role and one-time
schedule. These tests do not prove the actual AWS provider's plan JSON shape, that
EventBridge Scheduler fires, or that an EC2 instance terminates. A real plan and
controlled expiry drill remain part of the approved GPU lifecycle. No AWS calls,
Terraform mutations, GPU execution, model downloads, or spend occurred.
