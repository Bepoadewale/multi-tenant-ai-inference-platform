# Single-L4 language-model evaluation preparation

This folder contains a small, versioned evaluation suite and a Python runner for an
OpenAI-compatible chat endpoint. Suite `single-l4-qwen-smoke-v3` asks vLLM for JSON
object output on its structured-output case, then still checks that the parsed object
exactly matches the expected fields and values. Constrained JSON generation improves
syntax reliability; it does not establish factual quality or bypass the exact-content
check. The v1 suite ran against pinned 1.5B and 7B models on a real L4; both candidates
were rejected after deterministic failures. Suite v2 enabled constrained JSON and
passed that task, but the 1.5B model failed a terminology check. Suite v3 made the
required words explicit; the 1.5B model passed all deterministic checks, while one
subjective summary still needs owner review before release. Dry-run commands contact
no model.

## Why this suite exists

Latency and token throughput do not tell us whether a model followed an instruction
or returned valid structured data. This suite checks six generated responses with
simple, repeatable rules and sends one malformed JSON request to confirm that the API
rejects invalid input. The summary case is marked for human review because there is no
single objectively correct summary.

The checks are intentionally modest. Passing them does not prove general model
quality, factual reliability, safety, or readiness for production. The suite is a
smoke gate used alongside representative human review, gateway policy tests, runtime
health checks, and measured performance.

## Local dry-run

From the repository root, run:

```bash
make gpu-evaluation-plan
```

It parses the checked-in task file and prints the suite ID, case count, model alias,
and `network_requests: 0`. It does not start a service or contact AWS. The automated
tests exercise the deterministic scoring helpers without a model.

## Authorized runtime invocation

Run these only after the exact GPU deployment plan, cost, quota, expiry, and teardown
gates are approved. The vLLM API is private to the Compose network; port 8000 is not
published on the EC2 host. The benchmark image has a read-only copy of this evaluator
so it can call vLLM by its private Compose service name. From the repository root on
the EC2 host, set the verified model revision and a host directory outside the repo:
replace the angle-bracket placeholder with the verified 40-character model commit
before running the command.

```bash
export GPU_MODEL_REVISION=<verified-40-character-model-commit>
export GPU_EVAL_OUTPUT_DIR=/var/tmp/gpu-lab/evaluation
mkdir -p "$GPU_EVAL_OUTPUT_DIR"
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml run --rm --no-deps \
  --entrypoint python \
  --volume "$GPU_EVAL_OUTPUT_DIR:/results:rw" \
  benchmark /opt/gpu-evaluation/run_evaluation.py \
  --base-url http://vllm:8000/v1 \
  --model gpu-default \
  --model-revision "$GPU_MODEL_REVISION" \
  --output /results/vllm-results.json
```

This runs the evaluator inside the benchmark container, where Compose DNS resolves
`vllm`; it does not publish the inference API to the network. The report is written
to the host directory `/var/tmp/gpu-lab/evaluation`.

For an end-to-end check through tenant authentication and gateway routing, run the
evaluator on the EC2 host against the gateway's loopback-only port. The gateway's
client-facing model name is `chat-default` (the backend-only vLLM alias is
`gpu-default`). Obtain a signed tenant token through the tenant identity workflow and
keep it in the host environment; do not put it in shell history or a file committed
to Git. Replace the model-revision placeholder with the verified 40-character
commit before running the command; `read -s` accepts the token without echoing it or
putting its value in shell history:

```bash
export GPU_EVAL_BASE_URL=http://127.0.0.1:8081/v1
export GPU_EVAL_MODEL=chat-default
export GPU_EVAL_MODEL_REVISION=<verified-40-character-model-commit>
read -rsp 'Tenant token: ' GPU_EVAL_BEARER_TOKEN; printf '\n'; export GPU_EVAL_BEARER_TOKEN
python3 evaluations/gpu_llm/run_evaluation.py \
  --output /var/tmp/gpu-lab/evaluation/gateway-results.json
```

The token is read from the environment and is not printed or stored in the report.
The runner records case IDs, pass/fail, elapsed time, token counts when returned, the
suite digest, and a digest of each generated answer. It never saves prompts or
generated text. The report file is restricted to the current user on Unix-like
systems.


The Compose profile also includes an optional one-shot evaluation service that waits
for healthy vLLM and MLflow services, then publishes the sanitized report and
aggregate metadata to the local MLflow server:

```bash
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml \
  --profile gpu-evaluation run --build --rm evaluator
```

The command prints the MLflow run ID. Review the run in the UI only through an
approved Systems Manager port-forward to `127.0.0.1:15011`; the host port is not
exposed publicly. Export the report and needed artifacts before authorized teardown.

For a separate trusted host that already has direct network access to an inference
endpoint, the standalone runner can also write a report outside the repository:

```bash
export GPU_EVAL_BASE_URL=http://127.0.0.1:8000/v1
export GPU_EVAL_MODEL=gpu-default
export GPU_EVAL_MODEL_REVISION=989aa7980e4cf806f80c7fef2b1adb7bc71aa306
python3.12 evaluations/gpu_llm/run_evaluation.py \
  --output /var/tmp/gpu-lab/evaluation/qwen-1.5b-results.json
```

To publish from that standalone invocation, set `MLFLOW_TRACKING_URI` to an
authorized MLflow server. The run fails if publication is configured but unavailable;
it does not silently discard the evidence.

The bearer token is optional for the direct local lab endpoint. The runner refuses
HTTP redirects instead of following them because a redirected request can forward its
`Authorization` header to another host. Configure the final trusted API URL directly.
If the protected gateway is used, provide its signed tenant bearer token through
`GPU_EVAL_BEARER_TOKEN`; the program does not print or store that value. The runner
records case IDs, pass/fail, elapsed time, token
counts when the server returns them, the suite digest, and a digest of each generated
answer. It never saves prompts or generated text. The report file is restricted to
the current user on Unix-like systems.


By default, subjective response text is not printed or saved. For a controlled
interactive review, add `--show-subjective-response` and inspect it directly in the
terminal; do not redirect or retain that terminal output. The runner returns exit code
2 when automatic checks pass but human review is still outstanding, so an automated
release step cannot mistake this result for a fully approved candidate.

The automatic gate includes deterministic factual, JSON, instruction, reasoning,
technical-term, and malformed-request checks. A summary is marked as requiring human
review and is not scored by the automatic gate. An API or schema error is a failed
case. No retries are performed, so failures remain visible and request counts are
predictable.

## Known runtime checks

- Confirm that the chosen server returns the documented OpenAI chat completion
  schema and usage counts.
- Confirm the malformed-JSON status code is 400 or 422 for the pinned runtime.
- Check that model/template formatting does not break the deterministic assertions.
- Compare the report's model revision with the artifact digest verification record.
- Keep the separate gateway/authentication and tenant-quota tests; this direct suite
  does not establish multi-tenant isolation or authorization.
- Do not run until the paid execution batch is authorized. The default report path is
  outside Git, and raw reports must be reviewed before sharing.

## Release record preparation

`release_control.py` provides local, unit-tested helpers for binding a passing
evaluation report to the full model revision, model artifact digest, vLLM image
digest, serving configuration, and source commit. It also creates an immutable plan
digest and a SQLite approval record that requires an actor different from the plan
requester. A failed candidate, unpinned image, multi-GPU configuration, changed plan,
or stale champion/candidate manifest is rejected.

The gateway's authenticated planning API is documented in the [single-GPU profile
guide](../../deployments/single-gpu/README.md). It derives the requester and approver
from the existing `platform.admin` and `release.approve` signed roles, retrieves the
finished sanitized MLflow report, and checks model ID and revision, runtime, source,
artifact digest, and report metadata against the requested candidate. This code has
local API tests with a fake MLflow client; a real MLflow run
and signed-token request have not been exercised on the GPU host.

The API does not independently recompute model-file digests or identify the live
champion. It records the submitted champion manifest and candidate provenance, but it
does not restart vLLM. A separate host-side deployment controller must verify current
state and model files before applying a plan. These limits are recorded in the
[sequential release design](../../docs/gpu-lab/SEQUENTIAL_LLM_RELEASE_DESIGN.md).

## Replaying the v1 failing candidate

The original v1 suite is retained at [`archive/tasks-v1.json`](archive/tasks-v1.json).
Its SHA-256 is `76b86baa2d3e9322bd06372045d230419a4d50a8e56d69ab8aa0a40208354f8e`.
Keeping this exact version makes the earlier Qwen 7B AWQ structured-output failure
reproducible after the default suite advances. A live release-rejection drill uses the
runbook's sequential model swap, captures the sanitized report under `/var/tmp`,
restores the champion, then calls `make gpu-ec2-release-rejection`. The helper checks
the failed MLflow metrics and distinct model artifact before sending one signed
request to the live API. It expects HTTP 422 with the deterministic-quality rejection
and verifies that no release plan was returned. It never prints the admin token or
evaluation content. Until matching live evidence is added to the evidence manifest,
this describes the prepared procedure rather than a completed API drill.
