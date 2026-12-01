# GPU host Ansible configuration

This playbook prepares the one approved Ubuntu 24.04 L4 host after the manual
installation lesson has been completed. It installs a headless NVIDIA driver,
CUDA Toolkit compiler, Docker Engine, and NVIDIA Container Toolkit. It does not
provision AWS resources, download a model, start inference, change the security
group, or reboot the machine. It also installs the project's hash-locked PyTorch CUDA
environment into an isolated Python 3.12 virtual environment.

The play runs against the local machine. Run it from an EC2 shell opened through
AWS Systems Manager Session Manager after checking that you are on the project
host. Do not run it on the Mac workstation: the `local` connection would configure
the workstation running Ansible.

## What it changes

- Checks Ubuntu 24.04 amd64, installs only `pciutils` if the base image lacks it,
  then requires exactly one L4 in `lspci` before changing the GPU stack.
- Installs matching kernel headers, Python 3.12 development headers, build tools,
  and repository helpers. The Python headers let Triton compile its CUDA driver
  helper; without `python3.12-dev`, the first Triton kernel launch fails at
  `Python.h` even though PyTorch and CUDA otherwise work.
- Adds the official NVIDIA CUDA and NVIDIA Container Toolkit repositories using
  pinned key checksums and package versions.
- Adds the official Docker repository and installs pinned Engine and Compose
  packages.
- Configures Docker's NVIDIA runtime and restarts Docker only if its daemon file
  changed.
- Checks the driver, `nvcc`, Docker runtime, and pending reboot state.
- After reboot, runs a small synchronized matrix multiplication through the separate
  PyTorch environment and confirms exactly one L4 is visible.
- Check mode verifies the target OS and visible L4 and previews base OS prerequisites.
  It skips vendor repository setup, GPU packages, Docker runtime changes, PyTorch
  installation, and checks that require those packages. Ansible cannot accurately
  simulate that dependent install chain as a dry run. Review the pinned role defaults
  and use the normal guarded run to apply and verify those components.
- The `gpu_expiry` role installs and verifies the instance's local `systemd` shutdown
  timer. For an active-host renewal, Terraform updates the AWS Scheduler deadline and
  resource expiry tags without changing cloud-init or replacing the instance; then
  `make gpu-ec2-renew-expiry` runs the pinned Ansible play to move the guest timer to
  the same reviewed deadline. The Scheduler remains an independent safeguard if the
  Ansible step fails.

Package and repository key values are dated candidates, not a promise that those
versions will still be available. Before any paid batch, refresh the package index,
verify signatures and compatibility, then review the exact changes. The role does
not automatically reboot; the operator must use the documented Session Manager
reboot step and rerun the playbook.

## Validate without a GPU

From `infrastructure/ansible`, install the hash-locked dependencies into the local
Python 3.12 environment and run syntax validation:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
ANSIBLE_CONFIG=ansible.cfg ansible-playbook playbooks/configure-gpu-host.yml --syntax-check
```

Use `.venv/bin/ansible-playbook` in place of the bare command above if the virtual
environment is not activated. From the repository root, `make gpu-ansible-validate`
prefers this pinned local environment and otherwise uses the executable installed by
CI. It prints a setup instruction and exits if Ansible is not installed.

Syntax checking parses the playbook but does not run tasks, fetch packages, access
AWS, or prove the packages work with an L4. CI runs this check.

## Run on the EC2 host after manual setup

First complete the manual steps in `docs/gpu-lab/GPU_BATCH_RUNBOOK.md`. Then copy the
repository checkout and run the following through Session Manager, as root:

```bash
cd /path/to/multi-tenant-ai-inference-platform/infrastructure/ansible
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.lock
ANSIBLE_CONFIG=ansible.cfg .venv/bin/ansible-playbook \
  playbooks/configure-gpu-host.yml --check --diff
```

Review the check-mode report for the target host and base OS prerequisites. Check mode
does not preview every vendor package change. After reviewing the pinned versions in
`roles/gpu_host/defaults/main.yml`, run it once without `--check`, reboot manually if the play reports a pending
reboot, reconnect, and run it again. The second run should report no package or
configuration changes. `--check` is not a complete simulation for every APT or
external command, so it does not replace review or the cost/runtime gates.

Ansible's return to `changed=0` is necessary but not sufficient: verify `nvidia-smi`,
`nvcc --version`, `docker info`, and a digest-pinned CUDA container as described in
the runbook. On the bounded EC2 L4 host, the playbook and small PyTorch GPU computation
were executed; the second Ansible run reported `changed=0`. This is one host and one
configuration cycle, not proof of fleet-wide configuration reliability. See the
[implementation status](../../docs/gpu-lab/IMPLEMENTATION_STATUS.md) and execution
journal for the recorded versions and limitations.

After this manual learning pass, the repository has an optional guarded wrapper:

```bash
GPU_EC2_CONFIGURE_CONFIRM=apply make gpu-ec2-configure
```

Run it from the repository root on the exact approved EC2 host in a root shell. Set
`EXPECTED_AWS_ACCOUNT_ID` and `GPU_EC2_INSTANCE_ID` from the approved deployment
record in that shell first. The wrapper checks Instance Metadata Service v2, region,
instance type, and one visible NVIDIA L4, then runs this local playbook with a
90-minute timeout. It does not create cloud resources or reboot. The confirmation
string is an accidental-use guard, not AWS authorization. Review `--check --diff`
before the first actual run and capture the two real play summaries privately.
