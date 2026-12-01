# Ticket 168: Verify explicit GPU access for the pinned vLLM container

## Objective

Demonstrate that the cached, digest-pinned vLLM image cannot see the L4 when Docker
does not receive GPU access, and can see exactly one L4 when launched with
`--gpus all`. Keep the existing inference containers running and leave no temporary
containers behind.

## Current state

The project L4 was read-only reconciled on 2026-12-01 at 11:39 UTC: one `g6.xlarge`
was running in `us-east-1b`, Systems Manager was Online, and the EC2 tag and Scheduler
both retained the 19:40 UTC expiry. PR #167 had merged. The project budget remains
`$40`; the 30-hour cumulative plan is approximately `$37.09`. This check does not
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
- Added unit tests for pin validation, expected failure classification, and exact GPU
  identity. Live AWS execution and the incident report are pending PR merge.

## Validation

- `uv run --frozen pytest -q gateway/tests/test_gpu_ec2_container_gpu_visibility.py`:
  9 passed, including timeout cleanup and orchestration checks for the no-GPU then
  explicit `--gpus all` paths.
- Ruff, shell syntax, `git diff --check`, and `make gpu-docs-validate` passed.
- PR head `1557816f1f4baa6f8052e39ab76d6eb0d720aab2` passed all six CI jobs in run
  [46646499787](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/actions/runs/46646499787).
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
  flags and order. Fresh CI is required for the updated head.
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
  message. Focused tests pass. A fresh CI run on this correction is pending.

## Actual host preflight

- SSM operation `8d6fd5b9-fba0-4065-adc9-42e70768b97c` succeeded with the host source
  clean at `7162f42`, a digest-pinned vLLM image present in the local Docker cache, and
  `nvidia-smi` identifying one L4.
- SSM operation `3e68b6c1-3424-438f-8583-fec03b3087fc` ran `nvidia-smi` inside the
  already-serving vLLM container and returned `NVIDIA L4`.
- An earlier read-only preflight attempt stopped because SSM's `/bin/sh` rejected
  `pipefail`; no host checks or mutations occurred. The retry used POSIX shell syntax.
- These checks prove the image is available and its utility works in the existing
  serving container. They do not prove the isolated no-GPU failure or the one-shot
  positive GPU-access run.

## Safety, cost, and evidence

The helper uses only an already-cached digest-pinned image with `--pull=never`, sets
`--network none`, and uses `--rm`. It does not stop or restart Compose services and
does not issue Terraform operations. It captures container output internally and
prints only sanitized classifications. Each Docker run is capped at 20 seconds, cleanup
operations are capped at 10 seconds each, and the host wrapper allows up to three
minutes so it does not kill the helper before its cleanup path completes.

The read-only host preflight and in-container GPU query are documented above; no
isolated failure/recovery result is claimed. If the image lacks `nvidia-smi`, the test
will stop as inconclusive; it will not pull a different image or change the serving
stack to force a pass.

## Official references

- [Docker `run` reference: GPU access with `--gpus`](https://docs.docker.com/reference/cli/docker/container/run/)
- [NVIDIA Container Toolkit: GPU enumeration and runtime environment](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/docker-specialized.html)
- [AWS Systems Manager: `aws:runShellScript` command plugin](https://docs.aws.amazon.com/systems-manager/latest/userguide/documents-command-ssm-plugin-reference.html)

## Outstanding work

Record the successful project-scoped clean-room CI run in `docs/governance/VALIDATION.md`
before marking this PR ready. Pass fresh CI and review after the cleanup fix, merge the
implementation, then perform one fresh host/expiry/image preflight and execute the
bounded drill on the running L4. Save actual sanitized output and incident evidence,
update the evidence manifest, journal, phase tracker, and goal, and keep this incident
category open unless both branches are observed.
