# Ticket 143 — Fresh L4 host validation and Triton lock repair

## Objective

Record the fresh Ubuntu NVIDIA L4 host's manual setup, GPU checks, and Ansible
idempotency. Correct the PyTorch dependency lock after its hash check rejected the
Triton wheel published by the official PyTorch CUDA 13.0 package index.

## Starting state

PR #142 was merged as `1fac8a5`. One `g6.xlarge` was running in `us-east-1d` with a
project expiry at 2026-11-30 22:30 UTC. Cumulative tracked L4 runtime before this
lifecycle was 5h 30m 56s. The $25 total project AWS ceiling remained in force.

## Research and design

The PyTorch install uses `pip --require-hashes`, so every permitted wheel must have a
digest in `benchmarks/cuda_performance/requirements-torch.lock`. During the first
install, the official PyTorch CUDA index returned the Triton 3.8.0 wheel with digest
`07a88b13e4f7e8b1769094238ab75109a5db2a8160a24ddc49c24d2efa44cb58`, which was not
listed in the lock. The index's HTTPS package page provided this wheel URL and digest.
The fix adds that published digest; it does not disable hash validation.

## Work performed

- Manually installed the pinned NVIDIA driver, CUDA Toolkit, Docker Engine, and NVIDIA
  Container Toolkit on Ubuntu 24.04.
- Verified the L4 with `nvidia-smi`, CUDA compiler version, a digest-pinned CUDA
  container, a repository CUDA vector-add program, and hash-locked PyTorch matrix
  multiplication.
- Ran the pinned Ansible playbook in check mode, then twice in apply mode. The second
  apply reported `changed=0`.
- Added sanitized evidence, execution-journal details, and current phase status.
- Prepared a scoped destroy-only Terraform plan with 14 deletes, zero additions, and
  zero updates. The monitored apply and independent cleanup verification are recorded
  in the journal and will be updated before merge.

## Validation

- Real AWS/GPU: L4 and CUDA container visibility passed; vector-add correctness
  passed; PyTorch reported CUDA 13.0, one L4, and synchronized matrix multiplication
  passed.
- Real Ansible: first apply `changed=3`, second apply `changed=0`, zero failures.
- `make gpu-docs-validate`: passed for 137 Markdown files.
- `git diff --check`: passed.
- `make gpu-cuda-plan`: passed without GPU operations.
- `make gpu-ansible-validate`: not available on the Mac because the local pinned
  Ansible virtual environment is absent; the playbook was syntax-checked and executed
  on the EC2 host.
- `make verify`: stopped at lint because local `.venv` has no Ruff package. CI is
  required to validate the complete suite.

## Issues and resolution

1. Initial PyTorch install failed closed on an unlisted Triton wheel digest. Confirmed
   the published digest from the official PyTorch index, added it to the lock, then
   repeated the hash-verified install and GPU test successfully.
2. Plain `nvcc` was not on the default PATH. Used the installed absolute compiler path
   and recorded the path requirement.
3. An initial CUDA SSM payload used Bash-only `pipefail` under `/bin/sh`; it failed
   before compiling. Reissued the bounded command through Bash and the vector-add
   program passed.

## Security and cost

The host used SSM with no inbound security-group rules. The CUDA image was pinned by
digest. The model was not redownloaded during this phase. The compute-only estimate
uses tracked runtime and the researched `$0.8048/hour` rate; it omits IPv4, EBS,
shared bootstrap resources, taxes, and adjustments. Cost Explorer does not yet provide
settled project attribution. The instance was destroyed from an exact, reviewed plan;
independent absence verification is required before stating teardown is complete.

## Evidence

See `docs/gpu-lab/evidence/gpu-configuration/2026-11-30-fresh-l4-validation.md`,
`docs/gpu-lab/EVIDENCE_MANIFEST.md`, and the matching execution-journal entry. Raw SSM
logs, Terraform plans/state, account identifiers, and credentials remain outside the
public repository.

## Outstanding work

- Confirm the Terraform destroy terminal result and independently verify the GPU root
  and project instance, volume, network, IAM, and expiry resources are absent.
- Update exact runtime and compute estimate after teardown.
- Complete other GPU-dependent phases and the final project documentation.

## Acceptance status

**In progress.** Host and Ansible checks passed; scoped teardown and CI are not yet
verified.
