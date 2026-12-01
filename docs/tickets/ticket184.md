# Ticket #184 — Record bounded L4 GPU and model-cache pressure drills

## Objective

Create safe, reproducible resource-pressure failures using disposable containers,
observe the actual errors, and verify that the live L4 inference platform recovers.

## Current state

**Live runs passed; documentation PR in progress.** A bounded PyTorch allocation
exceeded the measured free GPU memory and raised `CUDAOutOfMemoryError`. A separate
artifact-cache copy into a 16 MiB temporary `tmpfs` raised `ENOSPC`. Both containers
were removed; the champion and 13 services remained healthy; authenticated smoke and
independent recovery checks passed.

## Design and safety boundary

- Keep the running Qwen 1.5B model, gateways, Compose stack, and Terraform state
  untouched.
- For GPU pressure, allocate only 256 MiB above measured free GPU memory, with a
  five-GiB cap. Catch the process-local CUDA OOM and exit the disposable container.
- For cache pressure, mount the existing model-cache volume read-only and write into
  a separate 16 MiB container `tmpfs`; do not fill the host filesystem or modify the
  persistent cache.
- Do not publish raw host logs, prompts, outputs, tokens, or private config.

## Commands and validation

- GPU fault SSM `77fb2161-038b-4924-95cb-0cd7001dd9cc`: the container measured
  3,901 MiB free and requested 4,157 MiB; `CUDAOutOfMemoryError` was observed.
- GPU recovery SSM `7dfaa159-8755-45d7-90ca-d9418d1b5147`: all three tenants'
  Redis leases/reservations/queues and both gateways' active/queue gauges were zero;
  the model, 13 services, GPU memory, and private snapshot were independently
  verified.
- Cache fault SSM `daa8729c-8eb5-426c-a6a8-7f1b57c2e571`: a 3,811 MiB cached
  artifact filled the 16 MiB temporary cache and produced `ENOSPC`; the partial
  cache disappeared with the container.
- Cache recovery SSM `07f3dc01-7303-451b-9afa-069ecd04650b`: the persistent volume
  remained present; Redis/gateway state was clear; the champion and 13 services
  remained healthy; a private host snapshot was captured.
- `make gpu-docs-validate` and `git diff --check` are required before publication.

## Troubleshooting history

The initial read-only search command for a cached artifact had incorrect shell/AWK
escaping and failed before the test. A simpler read-only Python metadata check then
found three safetensors files and a largest artifact of 3,996,422,976 bytes. After
the successful cache drill, a follow-up diagnostic had a local base64 table typo and
produced shell errors. The output was discarded as invalid. A separate corrected
read-only host check verified the L4, 13 services, active 1.5B model, and all three
health endpoints. The final corrected independent cache check verified admission
state, gateway gauges, cache volume, and private host snapshot. None of the failed
diagnostic commands requested a service stop, file deletion, Terraform operation,
or AWS resource change.

## Security and cost

No request content, authentication secrets, private environment values, raw logs,
Terraform state, or model weights entered Git. The cache source was mounted
read-only; the only partial file was inside a disposable container's bounded tmpfs.
No cloud resources or expiry settings changed. The tests fit inside the existing
30 cumulative GPU-hour and $40 limits.

## Evidence

- [GPU memory incident](../gpu-lab/incidents/INCIDENT-GPU-MEMORY-ALLOCATION-001.md)
- [Cache `ENOSPC` incident](../gpu-lab/incidents/INCIDENT-GPU-MODEL-CACHE-ENOSPC-001.md)
- [GPU memory summary](../gpu-lab/evidence/incidents/2026-12-01-gpu-memory-allocation-recovery.md)
- [Cache summary](../gpu-lab/evidence/incidents/2026-12-01-model-cache-enospc-recovery.md)
- [Goal](../goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md)

## Outstanding work

Retry amplification is the only one of the four prioritized controlled incident
categories still unexecuted. Human review/release approval and rollback, observability
exports, GPU clean-room, evidence export, teardown, final cost, and final educational
deliverables remain separate project gates.

## Acceptance

- [x] Actual GPU allocation failure observed within a strict bound.
- [x] Model-cache `ENOSPC` observed in isolated temporary storage.
- [x] Both temporary containers removed automatically.
- [x] Champion, gateways, GPU memory, and model-cache source recovered/retained.
- [x] Tenant smoke and independent admission checks passed.
- [x] Sanitized evidence and troubleshooting history recorded.
- [ ] CI and PR review complete.
