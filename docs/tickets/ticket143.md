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
  zero updates. The monitored apply destroyed all 14 resources. The independent
  verifier and remote Terraform state check found the GPU environment absent.

## Validation

- Real AWS/GPU: L4 and CUDA container visibility passed; vector-add correctness
  passed; PyTorch reported CUDA 13.0, one L4, and synchronized matrix multiplication
  passed.
- Real Ansible: first apply `changed=3`, second apply `changed=0`, zero failures.
- `make gpu-docs-validate`: passed for 138 Markdown files before the final status
  update; rerun on the final PR head.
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
digest. The model was not redownloaded during this phase. AWS records the final
instance termination at 19:27:20 UTC. Total tracked L4 runtime is 6h 00m 38s and
compute-only estimate is `$4.84`. This estimate uses the researched `$0.8048/hour`
rate; it omits IPv4, EBS, shared bootstrap resources, taxes, and adjustments. Cost
Explorer does not yet provide settled project attribution. The reviewed destroy plan,
14-resource apply result, scoped resource verifier, terminated-instance query, and
empty remote GPU state independently confirm teardown.

## Evidence

See `docs/gpu-lab/evidence/gpu-configuration/2026-11-30-fresh-l4-validation.md`,
`docs/gpu-lab/EVIDENCE_MANIFEST.md`, and the matching execution-journal entry. Raw SSM
logs, Terraform plans/state, account identifiers, and credentials remain outside the
public repository.

## Outstanding work

- Complete other GPU-dependent phases and the final project documentation.

## Acceptance status

**Accepted.** The host, Ansible, and teardown checks passed. All six required CI jobs
passed in run `46499449308`. Automated review reported no findings on the substantive
changes. PR #143 merged as `15efedc` on 2026-11-30 at 19:56:06 UTC; the local and
remote source branches were removed after merge verification.
