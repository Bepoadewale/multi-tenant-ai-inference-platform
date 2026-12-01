# Incident drill: bounded model-artifact cache write reaches ENOSPC

**Incident ID:** `INCIDENT-GPU-MODEL-CACHE-ENOSPC-001`
**Date:** 2026-12-01 20:46 UTC
**Phase:** 5, model artifacts; 10, incident response
**Environment:** L4 host's pinned vLLM image and existing read-only model-cache volume

## Purpose and safety boundary

This drill checked how a model-artifact cache write fails when its target storage is
too small. It mounted the existing model-cache Docker volume read-only as a source
and copied a large cached weight file into a separate 16 MiB temporary `tmpfs` inside
a disposable container. The small write limit existed only in container memory. It
did not fill the host disk, write to the persistent model volume, or affect the
serving vLLM container.

## Baseline and fault injection

The read-only preflight confirmed the pinned vLLM image was already present, the
model-cache volume was mounted by the serving process, and a cached `safetensors`
artifact was available. The largest source artifact was 3,811 MiB. The disposable
container mounted the model-cache volume read-only and exposed a 16 MiB `tmpfs` as
its write target. It attempted to copy the artifact using the same image's Python
runtime, with network access disabled.

## Observed failure and detection

The temporary cache accepted 16 MiB and then raised `ENOSPC` (no space left on
device). The drill classified the error and bounded the temporary write; it did not
save the partial artifact as public evidence. The container was removed with
`--rm`, which discarded the partial `tmpfs` file.

## Recovery and independent verification

The authenticated post-test smoke passed three tenant inferences and one stream;
both gateways and vLLM returned readiness HTTP 200, authorization checks behaved as
expected, and all 13 Compose services remained running. GPU memory returned to the
idle reading of 18,471 MiB used and 4,094 MiB free.

A separate SSM check found zero Redis active leases, reservations, and queued
requests for all three tenants; zero active-request and queue-depth gauges on both
gateways; Qwen 1.5B still configured; and the original model-cache volume still
present. It also captured a sanitized host snapshot privately with directory mode
0700 and file mode 0600.

## Root cause and operational lesson

The target cache had only 16 MiB of capacity while the chosen model weight file was
about 3.7 GiB. The write therefore failed after filling the target. A real model
loader can fail for the same reason if its cache directory, temporary extraction
area, or attached volume lacks space. Operators should check the exact filesystem
used by the loader (`df -h` and `df -i`), distinguish host disk from container
`tmpfs` and Docker overlay storage, preserve the known-good model cache, and avoid
global image or volume pruning.

## Limitations

This reproduces the artifact-write `ENOSPC` failure only in a bounded container
`tmpfs`. It does not fill the host filesystem, modify the persistent model volume,
cause a real vLLM load failure, or establish a production disk alert. It does not
demonstrate physical GPU isolation or high availability. The source volume was
read-only, and the temporary target disappeared with the disposable container.

## Evidence

- Fault-and-smoke SSM invocation: `daa8729c-8eb5-426c-a6a8-7f1b57c2e571`.
- Independent recovery and private snapshot check:
  `07f3dc01-7303-451b-9afa-069ecd04650b`.
- Sanitized summary: [`2026-12-01-model-cache-enospc-recovery.md`](../evidence/incidents/2026-12-01-model-cache-enospc-recovery.md).
