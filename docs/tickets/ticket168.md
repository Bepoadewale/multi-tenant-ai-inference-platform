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
- The negative run explicitly uses Docker's `runc` runtime without GPU device
  requests and must fail with a recognized no-device/NVML error. Missing executables
  and unrelated startup errors do not count as the expected result.
- The positive run must report exactly one L4.
- Added `make gpu-ec2-gpu-visibility` and a host-action wrapper.
- Added unit tests for pin validation, expected failure classification, and exact GPU
  identity. Live AWS execution and the incident report are pending PR merge.

## Validation

- `uv run --frozen pytest -q gateway/tests/test_gpu_ec2_container_gpu_visibility.py`:
  7 passed.
- Ruff, shell syntax, `git diff --check`, and `make gpu-docs-validate` passed.
- Initial test collection exposed an import-path issue in the new helper. The import
  and host wrapper `PYTHONPATH` were corrected, then all seven tests passed.

## Safety, cost, and evidence

The helper uses only an already-cached digest-pinned image with `--pull=never`, sets
`--network none`, and uses `--rm`. It does not stop or restart Compose services and
does not issue Terraform operations. It captures container output internally and
prints only sanitized classifications. The live test is bounded to one minute.

No live result is claimed by this ticket revision. If the image lacks `nvidia-smi`,
the test will stop as inconclusive; it will not pull a different image or change the
serving stack to force a pass.

## Outstanding work

Run CI and review, merge the implementation, then perform one fresh host/expiry/image
preflight and execute the bounded drill on the running L4. Save actual sanitized
output and incident evidence, update the evidence manifest, journal, phase tracker,
and goal, and keep this incident category open unless both branches are observed.
