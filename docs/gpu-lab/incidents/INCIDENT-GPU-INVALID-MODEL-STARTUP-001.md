# Incident drill: unavailable model artifact blocks candidate startup

**Incident ID:** `INCIDENT-GPU-INVALID-MODEL-STARTUP-001`
**Date:** 2026-12-01 20:22 UTC
**Phase:** 5, vLLM; 9, model releases; 10, incident response
**Environment:** one AWS `g6.xlarge` with NVIDIA L4; Qwen 1.5B champion already serving
**Status:** observed failure and independently verified recovery

## Purpose

This drill checks what happens when a new model candidate cannot be found in the
local artifact cache. It uses a temporary container with network access disabled,
so a missing model cannot be downloaded from an external service. The active model,
tenant gateways, Compose configuration, and Terraform state are left untouched.

## Expected behavior

The candidate server should exit instead of reporting readiness when the requested
model artifact is unavailable. The failure should not stop the champion or leave an
orphaned container. Authenticated inference through the champion should continue.

## Preconditions and fault injection

At 20:22:33 UTC, the guarded host check confirmed the intended AWS account and
instance, NVIDIA L4, a clean host checkout at `34aff70`, the active guest expiry
timer, 13 running Compose services, HTTP 200 readiness for vLLM and both gateways,
and mode `0600` on the private `.env` file.

The test launched a disposable container from the exact pinned vLLM image already
present on the host. It used a deliberately nonexistent model ID, offline Hugging
Face settings, Docker `--network none`, one GPU, one sequence, a 128-token context,
and a 0.1 GPU-memory-utilization setting. The process had a 180-second bound. The
container used `--rm`; no persistent model configuration or serving container was
changed.

## Observed failure and detection

The candidate process exited with status `1` after about 12 seconds. The captured
failure class was `LocalEntryNotFoundError`: the artifact was absent locally and the
offline configuration prohibited downloading it. The drill retained the error
class and exit status only; it did not retain raw library logs or request text.
Alert history was not queried, so the drill makes no alerting claim.

The container was absent after exit. The running Qwen 1.5B champion remained
configured in the private environment and continued serving. No customer or
synthetic tenant request was sent to the failed candidate. Alert history was not
queried for this isolated one-off process, so this drill makes no alerting claim.

## Recovery and independent verification

The same guarded command then ran the repository's bounded authenticated smoke
through the existing gateways. Four requests succeeded: three tenant inferences
and one streaming response. Tenant-header spoofing remained scoped, an invalid
identity returned `401`, and a tenant's unauthorized model request returned `403`.
Both gateways and vLLM returned readiness `200`; all 13 Compose services remained
running.

A separate SSM invocation independently checked the post-test state. For each of
the `customer-support`, `internal-engineering`, and `research` tenants, Redis active
leases, reservations, and queued requests were all zero. All three active-request
and queue-depth gauges were zero on each gateway. The active model was still
`Qwen/Qwen2.5-1.5B-Instruct`. The independent host evidence collector wrote a
sanitized snapshot outside the public repository with directory mode `0700` and
file mode `0600`.

## Root cause and troubleshooting

The candidate's model identifier had no corresponding local snapshot. With offline
mode enabled, the model loader correctly refused to fetch an artifact and raised
`LocalEntryNotFoundError`. This is a candidate-artifact availability failure, not a
GPU out-of-memory failure, driver fault, tenant request failure, or production
incident.

During preflight, an initial check used the stale expected source revision and
stopped before any container ran. A read-only diagnosis found the host was clean at
`34aff70`. A second probe used `/health` for the gateways and returned `404`; source
inspection identified the correct `/healthz` route. Later independent checks found
shell-quoting errors in the metrics parser and a host snapshot guard whose expected
identity variables had not been exported. Those checks made no serving or
infrastructure changes. The corrected read-only check confirmed the expected zero
admission state and captured the private snapshot successfully. These command
corrections are retained in the execution journal.

## What this demonstrates and what it does not

This proves that one pinned vLLM image fails closed for a missing offline model
artifact and that the already-running champion remains healthy afterward. It also
proves that this test's temporary container is removed and tenant admission state
settles to zero.

It does not demonstrate the release controller's sequential rollback after replacing
the active serving process, approval of a candidate, a production alert, GPU
hardware isolation, host high availability, or general model quality. The candidate
was isolated from tenant traffic, so no inference downtime was introduced.

## Evidence

- SSM fault-and-smoke invocation: `f571498c-02a4-4e07-9de4-5538171192a7`.
- Independent admission, gauge, champion, and host-snapshot check:
  `6f610d6e-7cbd-4202-b066-88d952ae8c59` verified state before the snapshot step;
  a separate guarded snapshot invocation `88f1aa4a-e828-4354-8342-4191eeae7083`
  completed successfully.
- Sanitized evidence summary:
  [`2026-12-01-invalid-model-startup-recovery.md`](../evidence/incidents/2026-12-01-invalid-model-startup-recovery.md).
- Private sanitized host snapshot is retained on the host under
  `/var/tmp/gpu-lab/evidence/`; no raw logs, secrets, prompt content, or private
  configuration were copied into Git.
