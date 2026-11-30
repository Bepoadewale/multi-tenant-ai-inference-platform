# Ticket 139 — Make GPU host configuration repeatable

## Objective

Make the Ubuntu GPU host playbook avoid reporting changes on an immediate second run
when the pinned driver, repositories, container runtime, and Python environment are
already configured. Replace deprecated top-level Ansible fact use. Validate the fix on
the existing authorized L4 host before claiming idempotency.

## Current state

The first live Ansible pass installed the NVIDIA driver, CUDA Toolkit, Docker Engine,
NVIDIA Container Toolkit, and isolated PyTorch environment. After reboot, the second
pass verified the L4 and GPU computation but reported three changes. The captured task
names were the NVIDIA CUDA apt metadata refresh and two GPG key import commands. APT
and keyring files were present after the run. The second run had zero failures but does
not satisfy the project's idempotency acceptance criterion.

PR #139 is intended to be a focused change stacked on PR #138. The L4 instance is
stopped while local source and CI work proceeds. No live rerun has occurred with this
change yet.

## Research and diagnosis

Ansible command tasks support `creates` as an idempotency guard. The two GPG key tasks
also set `changed_when` based on exit code zero. That override can report a change even
when `creates` skipped the command; this matches the observed task names, but a live
rerun is required to confirm the behavior. The CUDA package metadata task always asks
APT to refresh with `cache_valid_time: 0`; the second run reported it as changed even
though the keyring package itself was unchanged.

Ansible 2.21.6 also warned that top-level injected facts such as `ansible_kernel` and
`ansible_distribution_release` are deprecated. The supported nested fact mapping is
`ansible_facts[...]`.

## Proposed implementation

- Register the CUDA repository keyring package task and refresh its signed package
  metadata only when that keyring package is newly installed or changed.
- Let the `command` module's `creates` guard report whether GPG key conversion ran;
  remove the custom `changed_when` overrides.
- Read distribution, architecture, kernel, and release through `ansible_facts[...]`.
- Keep package versions and repository key checksums pinned.
- Do not weaken the playbook's host identity or exactly-one-L4 assertions.

## Acceptance criteria

- Ansible syntax validation passes.
- A first run can install the host stack and stop for the required reboot.
- After reboot, GPU/compiler/PyTorch/Docker checks pass.
- An immediate subsequent run reports zero changes, zero failures, and all validation
  tasks pass.
- No secret, AWS identifier, raw state, or credential-bearing log is committed.
- The journal records the actual run outputs and any remaining change notifications.

## Commands and validation

- Used the pinned Ansible 2.21.6 executable prepared in the PR #138 worktree to run
  `ansible-playbook playbooks/configure-gpu-host.yml --syntax-check` from this branch's
  `infrastructure/ansible` directory: passed.
- The full local suite passed: 291 tests passed, 2 skipped. Ruff and documentation-link
  validation passed. The first collection attempt failed because generated ONNX model
  fixtures were absent in this worktree; after creating the expected ignored fixtures
  with the repository generator, the full suite passed. The existing Starlette/httpx
  deprecation warning remains.
- `git diff --check`: passed.
- No AWS API mutation, GPU execution, or deployment was performed for this PR yet.
- GitHub Actions run `46402766486` passed all six required jobs on PR head
  `d5457928972c2d103d349c78af193ebaab6bba51`. PR #139 remains draft until a real
  post-reboot repeat run demonstrates `changed=0` on the authorized GPU host.

## Issues and alternatives

The second live run exposed nonzero Ansible changes that the earlier static checks
could not detect. A third pass against the same already-configured host is the preferred
validation because it tests the exact repeated-run behavior. Rebuilding another VM or
using a simulated Ansible result would not establish this acceptance criterion.

## Security and cost

The play still targets only the approved Ubuntu host and requires the project account,
instance ID, region, type, and L4 checks for host operations. The instance is stopped
while this local code/CI work occurs. Restart only after checking Terraform/AWS state,
expiry, project budget estimate, and the 12-hour cumulative runtime cap. No additional
AWS resource or spend is part of static validation.

## Evidence and outstanding work

The prior real run and its limitations are recorded in
[`ticket138.md`](ticket138.md) and the sanitized evidence file. This PR has only syntax
and diff validation so far. A post-reboot repeated Ansible run, zero-change rerun, CI,
PR review, and documentation of the actual task recap remain outstanding.

## Acceptance status

**In progress.** The code addresses specific repeat-run signals from the L4, but no
idempotency claim is made until a real post-reboot run returns `changed=0`.
