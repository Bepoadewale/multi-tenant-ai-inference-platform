# Ticket 157 — Make the Triton L4 experiment reproducible

## Objective

Capture the successful real L4 Triton vector-add experiment, install its Python build
headers through the Ansible role, and make the benchmark report its verified GPU,
region, and source commit instead of `UNSET` metadata. Keep the experiment bounded and
explain that its derived byte rate is cache-sensitive rather than physical DRAM
bandwidth.

## Current state

- PR #157 merged as `1929e93bac41e338c489cecef99400cfafd4b84c`; all six merge-commit
  CI checks passed. The remote source branch was automatically removed.
- At 05:02 UTC, AWS identity matched the expected project account. One `g6.xlarge` L4
  was running in `us-east-1b`, SSM was Online, remote GPU state contained 14 managed
  resources (16 total entries including two data sources), and the one-time Scheduler
  termination remained enabled for `2026-12-01T12:50:00Z`. Applied G/VT quota was
  4.0 vCPUs. No Terraform process or GPU-state lock was active. Do not extend expiry.
- The host repository was clean at `c699042` before this continuation and is now
  checked out at the merged commit. The first SSM command failed at `set -o pipefail`
  because Run Command uses `/bin/sh`; it stopped before Git or Ansible ran. The
  corrected command succeeded.
- Two post-merge Ansible runs both reported `ok=34`, `changed=0`, `failed=0`,
  `unreachable=0`, and `skipped=7`. `python3.12-dev` was already installed manually
  after the original Triton compile failure. The role converged successfully twice,
  but its absent-to-installed transition was not observed.
- The merged `gpu-ec2-triton` wrapper ran a 60-second-bounded workload and passed exact
  comparison against PyTorch. The sanitized post-merge result is
  `docs/gpu-lab/evidence/benchmarks/2026-12-01-triton-vector-add-post-ansible.json`.
  It records NVIDIA L4, `g6.xlarge`, `us-east-1`, driver `580.196.11`, CUDA `13.0`,
  PyTorch `2.14.0+cu130`, Triton `3.8.0`, and the full merged source SHA. Ten-sample
  median was `0.066 ms`; effective rate was `177.5568 GiB/s`, which is cache-sensitive
  and not a DRAM measurement or inference result.
- The Python environment still warns that NumPy is absent; the kernel passed. No
  GPU-utilization sample was captured.
- At 05:14 UTC, cumulative tracked L4 runtime was about 9h16m, compute-only arithmetic
  about `$7.46`, and about 7h35m remained before the fixed expiry. Running to expiry
  would total about 16h52m, within the earlier `$23.7489` modeled scenario, but settled
  project billing is unavailable and the `$25` cap remains binding.
- Triton 3.8.0 initially failed to compile because
  `/usr/include/python3.12/Python.h` was missing. The host Ansible role installed
  `python3.12-venv` but not `python3.12-dev`.
- The manual Ubuntu package install was confirmed with `dpkg-query` as
  `python3.12-dev` version `3.12.3-1ubuntu0.17`.
- After a manual `python3.12-dev` install, Triton ran on the L4 and passed exact output
  comparison against PyTorch. The sanitized result is
  `docs/gpu-lab/evidence/benchmarks/2026-12-01-triton-vector-add.json`.
- The measurement used 1,048,576 FP32 values, block size 256, three warm-ups, ten
  synchronized CUDA-event samples, and a 60-second upper bound. Median kernel time was
  0.037376 ms. The derived effective byte rate was 313.5367 GiB/s; this does not mean
  the L4 exceeded its DRAM bandwidth because the arrays may be served from cache.
- The source report had `instance_type` and `git_sha` unset. These were populated in
  sanitized evidence using a read-only exact-name AWS query and `git rev-parse` on the
  host. Region was confirmed by the host guard with IMDSv2. No account or instance ID
  was copied into public evidence.
- At 04:08:54 UTC, tracked cumulative L4 time was about 8h10m45s and compute-only
  arithmetic was about $6.59. This excludes support resources, network, storage, tax,
  and other charges; settled project billing remains unavailable. The current
  conservative 20-hour total estimate is $26.82, above the $25 cap.
- On merged source `c699042`, an initial champion passed runtime, model-artifact, and
  gateway checks; a signed post-check inference returned HTTP 200. This does not prove
  a candidate release or rollback. The stricter stream-cancellation helper failed
  because its parser expected a different Prometheus label order than the live metric;
  gauges and Redis leases returned to zero, but no exact cancellation delta is claimed.

## Research and design

The Python C API headers provide `Python.h`, which Triton's NVIDIA backend needs while
building its small CUDA driver helper. A Python virtual environment supplies the
interpreter and Python packages, but it does not supply system development headers.
Therefore the Ubuntu `python3.12-dev` package belongs in the OS configuration role.

The GPU host guard already verifies the fixed project region, instance type, expected
AWS account and instance, and exactly one L4 before the benchmark wrapper starts the
kernel. After that guard passes, the wrapper can safely export the verified project
type and region plus the checked-out Git commit to the report process. Do not record
credentials, account IDs, instance IDs, model prompts, or completions.

## Implementation tasks

- Add `python3.12-dev` to the Ansible GPU-host package list and explain why Triton needs
  it.
- After the existing host guard succeeds, export `GPU_INSTANCE_TYPE`, `AWS_REGION`,
  and `GPU_LAB_GIT_SHA` for the Triton report.
- Remove the stale result limitation that claimed no genuine L4 run had occurred.
- Add regression tests for wrapper metadata ordering and truthful result limitations.
- Retain the actual sanitized Triton JSON, exact methodology, interpretation, and
  missing-header failure in the benchmark report, execution journal, runbook, goal,
  status record, and evidence manifest.
- Update this ticket with the PR, test results, Ansible first-run result, second-run
  idempotency result, and any new failure.

## Acceptance criteria

- Focused Triton tests, lint, shell syntax checks, docs-link checks, Ansible syntax
  validation, and required CI pass.
- Ansible installs `python3.12-dev` on the existing approved host without changing
  unrelated GPU, Docker, model, or service configuration.
- Triton runs after Ansible setup, writes a private aggregate with the verified host
  type, region, and current Git SHA, and passes the PyTorch correctness check.
- A second Ansible run reports no changes attributable to this package or role.
- Public evidence contains no AWS account or instance IDs, credentials, prompts, or
  completions. The benchmark explicitly labels the byte rate as cache-sensitive.
- The experiment stays within the existing expiry and cost ceiling; export evidence
  and tear down the authorized GPU root before expiry.

## Commands executed so far

On the workstation, from the repository root:

```bash
uvx --python 3.12 --with pytest pytest -q gateway/tests/test_gpu_triton_benchmark.py
uvx ruff check benchmarks/cuda_performance/triton_vector_add.py gateway/tests/test_gpu_triton_benchmark.py
make gpu-docs-validate
bash -n scripts/gpu-ec2-triton.sh
git diff --check
```

The focused pre-change run passed 14 tests. Ruff, docs links (150 files), shell
parsing, and whitespace checks passed. `make gpu-ansible-validate` could not run on
this Mac because Ansible is absent; the required GitHub Actions Ansible job must
validate the playbook. The real Ansible run will be executed on the EC2 host using the
repository's pinned Ansible environment after the PR merges.

On the AWS host through the already-open SSM session, after verifying AWS identity and
exactly one project L4:

```bash
sudo apt-get update
sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y python3.12-dev
cd /opt/multi-tenant-ai-inference-platform
GPU_EC2_TRITON_CONFIRM=run make gpu-ec2-triton
```

APT installed `python3.12-dev`, `libpython3.12-dev`, `libexpat1-dev`, and `zlib1g-dev`,
upgraded `libexpat1`, and used 32.5 MB additional disk. Triton passed and produced the
recorded real L4 result. PyTorch emitted a warning that NumPy is absent from the
standalone virtual environment; the kernel still compiled and passed. Do not silently
interpret the warning as a Triton failure or as a measured GPU performance issue.

## Issues and decisions

- First guarded attempt failed because the interactive SSM shell lacked the expected
  identity environment variables. The guard stopped it before GPU work. Identity was
  verified and variables were safely exported before retrying.
- First compiler attempt failed at `Python.h`. Manual installation fixed it, but
  manual repair alone is not reproducible; this PR adds the package to Ansible.
- The output's derived effective byte rate exceeds the L4's nominal physical-memory
  bandwidth. This is plausible for small arrays partly served from cache. It must not
  be presented as measured DRAM bandwidth.
- `ncu` (Nsight Compute) is not installed on the host. No Nsight Compute counters or
  profile are claimed. Nsight Systems profiling remains separate work.

## Security and cost

The command requires the existing explicit `GPU_EC2_TRITON_CONFIRM=run` flag, host
identity checks, one visible L4, and a maximum 120-second wrapper limit. This ticket
does not create AWS resources, extend the Scheduler expiry, or authorize spending over
the existing $25 ceiling. The manual package installation used the current authorized
host; automation validation and PR review are non-billable.

## Evidence collected

- Real sanitized aggregate:
  `docs/gpu-lab/evidence/benchmarks/2026-12-01-triton-vector-add.json`.
- Benchmark interpretation and exact sample methodology:
  `docs/gpu-lab/BENCHMARK_REPORT.md`.
- Failure, repair, and cost/runtime record:
  `docs/gpu-lab/EXECUTION_JOURNAL.md` and `docs/gpu-lab/COST_REPORT.md`.
- Related source: `benchmarks/cuda_performance/triton_vector_add.py`,
  `scripts/gpu-ec2-triton.sh`, and the Ansible `gpu_host` role.

## Outstanding work

- The Ansible runs did not install `python3.12-dev` because the earlier manual repair
  had already installed it. Keep this limitation; do not remove the package solely to
  manufacture an absent-state test.
- Continue remaining GPU release, tenant, incident, observability, benchmark,
  clean-room, teardown, and educational-documentation requirements within the fixed
  expiry and $25 cost boundary.

## Final acceptance status

In progress. The post-merge wrapper and Triton metadata are proven, and Ansible
converged twice. Ansible's package-install transition from an absent package remains
unobserved because the documented manual repair preceded the automation run. Broader
goal gates remain open.
