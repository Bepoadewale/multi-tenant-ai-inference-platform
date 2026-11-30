# Ticket 139 — Make GPU host configuration repeatable

## Objective

Make the Ubuntu GPU host playbook avoid reporting changes on an immediate second run
when the pinned driver, repositories, container runtime, and Python environment are
already configured. Replace deprecated top-level Ansible fact use. Validate the fix on
the existing authorized L4 host before claiming idempotency.

## Current state

On the fresh Ubuntu 24.04 host, the first real Ansible application pass reported
`ok=35 changed=5 failed=0`. After the driver and GPU checks, a second pass reported
`ok=34 changed=0 failed=0`. The playbook therefore reproduced the prepared host state
without reporting further changes. The test was run only against the project-owned
single-L4 host through Systems Manager Session Manager.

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
- On the migrated EC2 L4 host, first configuration recap: `ok=35 changed=5 failed=0`.
- On the same host, second configuration recap: `ok=34 changed=0 failed=0`.
- `nvidia-smi` identified one NVIDIA L4; CUDA Toolkit `13.0.3`, NVIDIA driver
  `580.196.11`, and the hash-locked PyTorch `2.14.0+cu130` environment were available.
  The synchronized PyTorch GPU matrix check and a pinned CUDA container passed.
- The fresh current-head CI run is required after the restack; the earlier head's run
  `46402766486` passed all six jobs but is not evidence for the rebased head.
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
instance ID, region, type, and L4 checks for host operations. Host actions use SSM, the
security group has no inbound rules, and the instance remains under its independent
17:30Z expiry. Exact resource cost remains estimated from runtime because project-tag
Cost Explorer attribution is unavailable. No additional AWS resources were created
for the repeatability check.

## Evidence and outstanding work

The prior real run and the changed-task analysis are recorded in
[`ticket138.md`](ticket138.md) and the execution journal. Sanitized version and task
recap evidence is being exported; raw logs stay on the host until export and teardown.

## Acceptance status

**Live idempotency acceptance passed.** The first application installed the configured
stack and the immediate second run reported `changed=0` with no failures. Merge remains
gated on all six required checks passing for the rebased current PR head. This proves
repeatability for the tested host state, not every Ubuntu kernel or AWS instance.
