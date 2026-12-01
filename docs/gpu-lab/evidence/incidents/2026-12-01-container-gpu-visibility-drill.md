# Incident drill: explicit GPU visibility in Docker — 2026-12-01

## Summary

- **Drill ID:** `GPU-VISIBILITY-2026-12-01-01`
- **Date:** 2026-12-01, 12:48–12:49 UTC
- **Phase:** 10
- **Implementation:** PR #168, merged as `6f2965ca28a18f90f7aa14f5dca177c5565557f9`
- **Host platform source:** `7162f42`
- **Execution:** real AWS EC2 NVIDIA L4, invoked through AWS Systems Manager Run Command
- **SSM operation:** `77d87f01-f441-4a5a-b5fd-d8d66fa6df7b`
- **Independent post-check:** `b3db3e0c-37ee-4530-94f3-67f87eec5c0c`
- **Result:** passed; no serving service or infrastructure configuration was changed

## Expected behavior

The cached, digest-pinned vLLM image should not see a GPU when Docker starts it with
the NVIDIA runtime and `NVIDIA_VISIBLE_DEVICES=none`. The NVIDIA utility capability
keeps `nvidia-smi` available so that it can report the missing device. The same image
started with `--gpus all` should see exactly one NVIDIA L4. Both containers use
`--network none`; the helper must remove them even if a Docker client times out.

## Preconditions

The read-only AWS preflight confirmed the expected account and `us-east-1`, exactly one
running tagged `g6.xlarge` in `us-east-1b`, SSM Online, and a matching enabled expiry
schedule and instance tag at `2026-12-01T19:40:00Z`. No Terraform mutation was active.
The host checkout was clean at `7162f42`, the pinned image was already cached, and
`nvidia-smi` identified one L4 on the host. All 13 Compose containers were running;
the gateway replicas, vLLM, Redis, and MLflow health checks were healthy. No prior drill
container existed.

## Procedure

The host fetched merged `main`, verified exact source `6f2965c`, and temporarily checked
out that commit. The guarded command was:

```bash
GPU_EC2_GPU_VISIBILITY_CONFIRM=run make gpu-ec2-gpu-visibility
```

The wrapper checked the EC2 instance identity and L4, used only the cached image
specified by the digest-pinned `VLLM_IMAGE`, made no image pull, and bounded the drill
to three minutes. It ran the no-GPU control and the explicit `--gpus all` control with
networking disabled.

## Observed result

The helper returned this sanitized result from the real host:

```json
{
  "container_network": "none",
  "gpu": "NVIDIA L4",
  "image_cached": true,
  "image_digest_pinned": true,
  "inference_services_changed": false,
  "instance_type": "g6.xlarge",
  "passed": true,
  "region": "us-east-1",
  "temporary_containers_removed": true,
  "with_gpu_access": "one_l4_visible",
  "without_gpu_access": "no_devices_reported_with_nonzero_exit",
  "without_gpu_exit_code": 6
}
```

The negative control recognized a no-device diagnostic and returned exit code 6. The
positive control reported exactly one `NVIDIA L4`. The helper removed both uniquely
named temporary containers. It did not stop, recreate, or restart the Compose stack.

The helper retained only a sanitized classification and exit code; the raw
`nvidia-smi` diagnostic text was not exported. No prompt, completion, credential, or
environment value was collected.

## Detection and root cause

This was a planned fault-injection drill, not an unplanned service incident. The
control deliberately removed GPU device visibility from one isolated container. The
root cause of the negative result was the explicit `NVIDIA_VISIBLE_DEVICES=none`
setting; this verified that container startup alone does not grant access to the L4.
The recovered path explicitly requested `--gpus all`.

No Prometheus alert fired and no dashboard or trace changed because the serving
containers remained healthy and the test container ran separately. No inference
request failed during the exercise.

## Recovery verification

The helper compared the serving Compose container list and statuses before and after;
they were identical. Its cleanup check found zero drill containers and its `finally`
path restored the host checkout to `7162f42`. A separate SSM operation at 12:49 UTC
again found one host-visible L4, zero drill containers, the clean checkout at
`7162f42`, and the same 13 running Compose containers. Gateway 1, gateway 2, vLLM,
Redis, and MLflow remained healthy.

The combined negative test, positive test, and restoration completed in approximately
one second according to the SSM invocation timestamps. This is only the duration of
this short laboratory drill; it is not a service recovery-time objective.

## Limitations and production implications

- This proves container GPU visibility behavior on one EC2 L4 host. It does not prove
  physical isolation, GPU partitioning, multi-host recovery, or production reliability.
- The vLLM service and all other lab containers were already healthy. No inference
  outage or actual user-facing incident occurred.
- The `NVIDIA_VISIBLE_DEVICES=none` control validates absent device access, not a
  broken driver, invalid CUDA runtime, or GPU out-of-memory condition.
- In production, readiness checks should confirm the expected accelerator is visible
  inside each model container before routing traffic to it. Alerts should distinguish
  a host GPU failure from a container launch configuration failure.
- No AWS resource, Terraform state, Scheduler entry, expiry setting, model artifact,
  or serving service was changed.
