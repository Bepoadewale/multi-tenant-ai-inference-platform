# Ticket 168: Verify explicit GPU access for the pinned vLLM container

## Objective

Demonstrate that the cached, digest-pinned vLLM image cannot see the L4 when Docker
does not receive GPU access, and can see exactly one L4 when launched with
`--gpus all`. Keep the existing inference containers running and leave no temporary
containers behind.

## Current state

The project L4 was read-only reconciled on 2026-12-01 at 12:46 UTC: one `g6.xlarge`
was running in `us-east-1b`, Systems Manager was Online, and the EC2 expiry tag and
enabled Scheduler both retained `2026-12-01T19:40:00Z`, targeting that same instance.
There was no Terraform mutation active. PR #167 had merged. The project cap remains
`$40`; the 30-hour cumulative plan is approximately `$37.09`. This preflight did not
extend the expiry or alter infrastructure.

## Implementation

- Added `scripts/gpu_ec2_container_gpu_visibility.py` with fail-closed host identity
  and L4 checks, root and explicit-run guards, a pinned-image check, no-pull behavior,
  and isolated temporary Docker runs on a networkless container.
- The negative run explicitly uses the NVIDIA runtime with
  `NVIDIA_VISIBLE_DEVICES=none` and the `utility` driver capability. This withholds
  GPU devices while keeping `nvidia-smi` and NVML available; stdout or stderr must
  contain a recognized no-device result and the command must exit nonzero. Missing
  executables and unrelated startup errors do not count as the expected result.
- The positive run must report exactly one L4.
- Added `make gpu-ec2-gpu-visibility` and a host-action wrapper.
- Added unit tests for pin validation, expected failure classification, exact GPU
  identity, and Docker cleanup verification.

## Validation

- `uv run --frozen pytest -q gateway/tests/test_gpu_ec2_container_gpu_visibility.py`:
  9 passed, including timeout cleanup and orchestration checks for the no-GPU then
  explicit `--gpus all` paths.
- Ruff, shell syntax, `git diff --check`, and `make gpu-docs-validate` passed.
- Code head `1557816f1f4baa6f8052e39ab76d6eb0d720aab2` passed all six CI jobs in run
  [46646499787](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46646499787).
  The final documentation head `e5a6d44e17c02cb9a18b306ff369f6bf1dcb7c1a` also passed
  all six jobs in run
  [46648033414](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46648033414).
  Its fresh Ubuntu 24.04 `local-e2e` job completed the recorded
  `make install`, `make bootstrap-local`, `make smoke`, `make demo-flagship`,
  `make verify`, and `make clean-local` sequence. This is local CPU and scoped-cleanup
  evidence only; it does not run the EC2 GPU helper. The validation record is in
  `docs/governance/VALIDATION.md`.
- Initial test collection exposed an import-path issue in the new helper. The import
  and host wrapper `PYTHONPATH` were corrected, then the focused suite passed.
- Codex review found that a timed-out Docker client might leave its daemon-managed
  container running. Each run now has a unique project-scoped name and a `finally`
  cleanup that force-removes only that container and verifies its absence. A timeout
  regression test covers this cleanup path. A second test verifies the expected Docker
  flags and order. Updated CI passed the required checks and review on the merged head.
- A follow-up review found that `runc` can hide the NVIDIA utility itself, making the
  no-device result inconclusive. The negative control now uses NVIDIA's runtime,
  `NVIDIA_VISIBLE_DEVICES=none`, and `NVIDIA_DRIVER_CAPABILITIES=utility`, as specified
  by NVIDIA's runtime documentation. The focused orchestration test asserts these flags.
- A further review required the no-GPU command to fail as well as emit a recognized
  diagnostic. The helper now requires a nonzero exit and scans both stdout and stderr;
  the orchestration fixture exercises the stdout case with exit code 1.
- The latest review identified Docker's `No such container` message after automatic
  `--rm` cleanup. Cleanup verification now recognizes that Docker diagnostic (and the
  prior equivalent wording); the timeout test now models the actual container-specific
  message. Focused tests pass.

## Actual host preflight

- SSM operation `8d6fd5b9-fba0-4065-adc9-42e70768b97c` succeeded with the host source
  clean at `7162f42`, a digest-pinned vLLM image present in the local Docker cache, and
  `nvidia-smi` identifying one L4.
- SSM operation `3e68b6c1-3424-438f-8583-fec03b3087fc` ran `nvidia-smi` inside the
  already-serving vLLM container and returned `NVIDIA L4`.
- An earlier read-only preflight attempt stopped because SSM's `/bin/sh` rejected
  `pipefail`; no host checks or mutations occurred. The retry used POSIX shell syntax.
- These checks prepared the host for the isolated drill and independently identified
  the host and existing serving-container GPU access.

## Safety, cost, and evidence

The helper uses only an already-cached digest-pinned image with `--pull=never`, sets
`--network none`, and uses `--rm`. It does not stop or restart Compose services and
does not issue Terraform operations. It captures container output internally and
prints only sanitized classifications. Each Docker run is capped at 20 seconds, cleanup
operations are capped at 10 seconds each, and the host wrapper allows up to three
minutes so it does not kill the helper before its cleanup path completes.

## Live L4 result

- PR #168 merged as `6f2965c` after all six CI checks passed in run
  [46648033414](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46648033414).
  The review found no major issues. Its fresh-runner clean-room result is in
  `docs/governance/VALIDATION.md`.
- Immediately before execution, the EC2 tag and enabled Scheduler matched at
  `2026-12-01T19:40:00Z`; the one L4 was running in `us-east-1b`, SSM was Online, and
  no Terraform mutation was active. The image was cached, the host checkout was clean
  at `7162f42`, and all 13 Compose containers were running with both gateways, vLLM,
  Redis, and MLflow healthy.
- SSM operation `77d87f01-f441-4a5a-b5fd-d8d66fa6df7b` executed merged source
  `6f2965c`. The isolated no-GPU control emitted a recognized no-device diagnostic and
  exited 6. The explicit `--gpus all` control reported exactly one `NVIDIA L4`.
  Both cases passed; the sanitized helper result is preserved in the incident report.
- The helper removed both temporary containers, left serving Compose container states
  unchanged, and restored the checkout to `7162f42`. Independent SSM operation
  `b3db3e0c-37ee-4530-94f3-67f87eec5c0c` confirmed zero drill containers, the L4,
  the clean source checkout, and the same 13 running services with inference, Redis,
  gateway, and MLflow health checks passing.
- Detailed findings and limits are in
  [the incident report](../gpu-lab/evidence/incidents/2026-12-01-container-gpu-visibility-drill.md).

## Official references

- [Docker `run` reference: GPU access with `--gpus`](https://docs.docker.com/reference/cli/docker/container/run/)
- [NVIDIA Container Toolkit: GPU enumeration and runtime environment](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html)
- [AWS Systems Manager: `aws:runShellScript` command plugin](https://docs.aws.amazon.com/systems-manager/latest/userguide/documents-command-ssm-plugin-reference.html)

## Acceptance status

The container GPU visibility drill acceptance criteria passed on the real NVIDIA L4:
the no-device outcome was observed with a nonzero exit, explicit GPU access exposed
exactly one L4, only the named temporary containers were used and removed, serving
services remained healthy, and the original host checkout was restored. This closes
this one incident category. It does not close the remaining Phase 6, 9, 10, 11, or 12
acceptance gates.
