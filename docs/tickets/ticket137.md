# Ticket 137 — Fix the live single-GPU Compose health check

## Objective

Make the single-GPU Compose configuration match the pinned vLLM 0.34 container
runtime. Record what the first real NVIDIA L4 batch proved, what failed, and what must
be validated in the next batch.

## Current state

- Base: merged `main` at `c642df3` after PR #136.
- Implementation commit: `f061acd` on `codex/fix-gpu-compose-vllm-healthcheck`.
- PR: [#137 — fix: align single-GPU vLLM health check with pinned image](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/137), currently draft pending clean L4 revalidation.
- GPU infrastructure: the first L4 host has been destroyed; Terraform GPU-root state
  is empty and independent scoped inventory found no active project GPU resources.
- Remaining: publish this change in PR #137, pass CI/review, merge, then redeploy the
  Compose stack on a new bounded L4 batch. No Compose GPU gateway success is claimed.

## Starting state and evidence

The first authorized `g6.xlarge` run used standard Ubuntu 24.04 and the pinned single-
GPU deployment profile. The instance launched at 07:20:58 UTC and Terraform destroy
completed at 08:35:56 UTC on 2026-11-30, for 1 hour, 14 minutes, 58 seconds of instance
lifecycle time. The source fix was committed after that runtime, so the live failure
was observed on the pre-fix source.

The host identified one NVIDIA L4. The installed versions were NVIDIA driver
580.196.11, CUDA Toolkit 13.0.3, Docker Engine 29.9.3, NVIDIA Container Toolkit
1.20.2, and PyTorch 2.14.0+cu130. A CUDA container saw the GPU. PyTorch allocated
CUDA tensors, performed a synchronized matrix multiplication, and returned finite
results. This is actual GPU computation, not a static check.

The public model `Qwen/Qwen2.5-1.5B-Instruct` was fetched at revision
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`; its cached snapshot digest was
`652f86cb10fcfa9e511f91dbd6c2269bba0192e2019a7d479da1fddd4acee278`. vLLM 0.34.0
loaded it in BF16 with an 8,192-token context limit and at most two sequences. The
manual server's health and model-list endpoints passed. A non-streaming chat request
returned HTTP 200 in 0.274403 seconds with 37 prompt tokens and 3 completion tokens.
A streaming request returned HTTP 200, reached first content in 0.040393 seconds,
finished in 0.066582 seconds, and ended with the expected SSE `[DONE]` record. These
are single-request observations, not benchmark claims or service-level objectives.

## Finding and implementation

The manual vLLM server worked, but the Compose deployment could not progress beyond
the vLLM health check. Docker reported that `python` did not exist in the pinned image.
The container's `/health` endpoint itself returned HTTP 200. The vLLM startup log also
warned that `--model` is deprecated in vLLM 0.34.

The change in `deployments/single-gpu/compose.yaml`:

- Uses `python3` for the health check's HTTP request.
- Passes the model ID as the positional argument expected by the pinned vLLM version.
- Adds a regression assertion so the Compose command and health check remain aligned
  with that image.

The gateway replicas remained in `Created` state during the failed deployment. The
health-check change has not yet been deployed to a real L4 and must not be described as
a validated Compose or gateway deployment until that happens.

## Failed experiments and troubleshooting

- The first model-serving Compose attempt failed at the health check with an OCI exec
  error equivalent to `exec: "python": executable file not found in $PATH`. We
  checked Docker's container health history and called the service's health endpoint;
  this isolated the issue to the check's executable, not model loading or the HTTP
  endpoint.
- vLLM logs showed the command-line deprecation warning. The pinned version's current
  syntax uses the model ID positionally; the Compose command now follows that syntax.
- A CUDA matrix benchmark was attempted, but its FP16 elementwise comparison was too
  strict. It rejected 257 of 1,048,576 elements, with maximum absolute difference
  0.0293731689453125. The program stopped before writing timing results. Follow-up
  diagnostics reported relative L2 errors of roughly 0.00021, 0.00021, and 0.00030
  for FP16 matrix sizes 256, 512, and 1024; BF16 errors were roughly 0.00166, 0.00166,
  and 0.00242. No benchmark performance result is accepted. Fix the numerical test
  against an FP32 reference and use appropriate absolute/relative error bounds before
  rerunning.
- The first benchmark invocation rejected an output path located inside its temporary
  source directory. That invocation did no benchmark work; the path was corrected for
  the next attempt, which then exposed the tolerance problem above.
- Initial installation preparation found that the standard image did not include
  `python3-venv`; package availability was checked and the package installed before
  creating the isolated environment.
- A first attempt to create the private host `.env` stopped with a local Python
  `NameError`; the script was corrected and the final file was mode 0600. No secret
  value is recorded here.
- The first host-action attempt failed closed because expected account and instance
  values were not provided. No service started in that attempt. A later attempt used
  the exact expected values.
- A first private evidence transfer bundle was invalid and is not used as evidence.
  The actual logs and response summaries were subsequently copied individually and
  passed gzip integrity checks.

## Validation

Local validation on commit `f061acd`:

- `.venv/bin/pytest -q gateway/tests/test_gpu_ec2_scripts.py`: **29 passed**.
- `.venv/bin/ruff check gateway/tests/test_gpu_ec2_scripts.py`: passed.
- `make gpu-compose-config`: passed.
- Full `.venv/bin/pytest -q`: **289 passed, 2 skipped**; one existing Starlette/httpx
  deprecation warning.
- `git diff --check`: passed.

Live host validation before the fix:

- NVIDIA L4 detected by the host and GPU-enabled containers.
- Synchronized PyTorch matrix multiplication completed on CUDA.
- Manual Qwen/vLLM health, direct completion, and streaming succeeded.
- Compose health check failed because the pinned container lacks `python`; gateway
  replicas did not start.
- CUDA benchmark correctness check failed; timings were not saved or used.

Infrastructure teardown:

- The saved destroy plan hash was
  `b398061505cdd127b8eb2d7fa6077f7055f838ed5609880e2e409be7e39f8372` and listed
  exactly 14 deletes, with zero creates or changes.
- The monitored Terraform destroy exited successfully and reported 14 destroyed.
- Terraform GPU-root state was empty; the scoped independent cleanup verifier found
  no remaining project GPU instance, volume, VPC, subnet, route, security group,
  internet gateway, network interface, address, snapshot, or temporary role/schedule.
- Shared encrypted remote state, the lock table, and the account-wide Budget were
  intentionally retained.

## Security and financial considerations

The host used Session Manager; inference and monitoring ports were loopback-bound or
inside the private Compose network. No model prompt, response content, identity token,
private key, account identifier, or private network endpoint is in this ticket.
Evidence archives and raw logs remain under the ignored local `.local/gpu-lab/`
directory; only sanitized summaries belong in the public repository.

The instance lifecycle was approximately 1.2494 hours. At the observed catalog rate of
$0.8048/hour, compute is approximately $1.01; estimated temporary public IPv4 and 100-GiB
gp3 charges add about $0.02 for the same time. This roughly $1.03 subtotal excludes
shared bootstrap resources, tax, billing adjustments, and other unmetered/rounded
items. It is a calculation, not a settled charge. Cost Explorer does not currently
attribute a project-specific amount, and the `$10` monthly Budget covers the whole
account and only sends alerts. The authorized cumulative project ceiling remains $25.

## Evidence collected

Sanitized command outputs and compressed execution logs are preserved privately under
`.local/gpu-lab/`; they are not committed. The public evidence manifest records which
results were local checks and which came from real AWS/L4 execution, including the
failed Compose attempt and the failed CUDA benchmark. The malformed combined evidence
archive is excluded. No real AWS console screenshot was captured; command evidence is
used instead.

## Outstanding work

- Open PR #137 with this ticket and updated goal/status/journal/evidence documentation.
- Pass current-head CI and review; resolve findings and merge using the PR workflow.
- Fix and unit-test CUDA floating-point correctness criteria, then rerun measurements.
- On the next bounded single-L4 batch, run Ansible twice and inspect changed-task
  counts, deploy Compose, confirm both gateway replicas and real tenant requests,
  quotas, streaming/cancellation, and overload behavior.
- Collect live GPU/inference metrics, evaluation and release evidence, incident drills,
  and a clean-room deployment, then export evidence and repeat independently verified
  teardown.

## Acceptance status

**In progress.** The Compose configuration defect is fixed locally and covered by
regression tests. Manual L4 inference and teardown are verified. The updated Compose
path, gateway behavior, GPU benchmark, observability, evaluation, incidents, and final
clean-room reproduction still require real execution.
