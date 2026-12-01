# Incident drill: bounded CUDA allocation exceeds L4 free memory

**Incident ID:** `INCIDENT-GPU-MEMORY-ALLOCATION-001`
**Date:** 2026-12-01 20:41 UTC
**Phase:** 4, GPU memory; 10, incident response
**Environment:** one NVIDIA L4 with the Qwen 1.5B vLLM champion already serving

## Purpose and safety boundary

This drill checked how a separate GPU process behaves when it requests more device
memory than the L4 has available. A disposable container allocated one bounded
tensor. It did not stop or reconfigure vLLM, gateways, Compose, Terraform, or the
host. The container had a five-gibibyte allocation cap and was removed automatically.

## Baseline and fault injection

The read-only preflight verified the expected L4, 13 running services, healthy
gateways and vLLM, the active guest expiry timer, and the Qwen 1.5B model. Before the
container started, `nvidia-smi` showed 4,094 MiB free, with 18,471 MiB used. After
PyTorch initialized CUDA inside the isolated container, it measured 3,901 MiB free.
The test attempted a touched FP32 tensor requiring 4,157 MiB, exactly 256 MiB above
that process's measured free memory. It refused to run if the observed headroom or
requested size exceeded the configured test bounds.

## Observed failure and detection

The temporary process raised `CUDAOutOfMemoryError` while allocating the tensor.
The error was caught inside the disposable process; no host or serving-process
out-of-memory termination occurred. The container exited, and Docker `--rm` removed
it. No model weights or persistent files were changed.

## Recovery and independent verification

After the process exited, `nvidia-smi` again reported 18,471 MiB used, 4,094 MiB
free, and zero GPU utilization. The bounded authenticated smoke then passed three
tenant inferences and one stream through the existing gateways; identity denial,
model authorization, and tenant-header scoping also passed. All 13 Compose services
remained running.

An independent SSM check confirmed zero Redis active leases, reservations, and
queued requests for all three tenants; zero active-request and queue-depth gauges
on both gateways; the active Qwen 1.5B model; and a private sanitized host snapshot
with directory mode 0700 and file mode 0600.

## Root cause and operational lesson

The second process requested 4,157 MiB when its CUDA runtime reported only 3,901
MiB free. CUDA correctly rejected the allocation. `nvidia-smi` can report memory
that a running inference engine has reserved for model weights, runtime overhead,
and its KV cache; a separate process cannot assume that memory is available just
because it is not being actively used for arithmetic.

In production, an allocator error like this can come from an oversized batch,
excessive context, a second model server, or too many concurrent sequences. A safe
response is to stop or reduce the offending workload, inspect both allocated and
reserved memory, confirm the serving process is still healthy, and verify tenant
admission state before resuming traffic.

## Limitations

This is a controlled CUDA allocation failure in a disposable process. It does not
show the serving vLLM process itself running out of memory, prove a production alert,
establish a memory-capacity limit for all workloads, or demonstrate physical tenant
isolation or high availability. No request or completion content was retained.

## Evidence

- Fault-and-smoke SSM invocation: `77fb2161-038b-4924-95cb-0cd7001dd9cc`.
- Independent Redis, gauge, GPU, and host snapshot check:
  `7dfaa159-8755-45d7-90ca-d9418d1b5147`.
- Sanitized summary: [`2026-12-01-gpu-memory-allocation-recovery.md`](../evidence/incidents/2026-12-01-gpu-memory-allocation-recovery.md).
