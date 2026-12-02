# Clean-room rerun of the guide — 2026-12-02

This record covers a second clean-room GPU reproduction, run after the first one (see
[CLEAN_ROOM_REPRODUCTION_2026-12-02.md](CLEAN_ROOM_REPRODUCTION_2026-12-02.md)). It followed
[the manual reproduction guide](MANUAL_REPRODUCTION_GUIDE.md) command block by command block,
including the manual driver, Docker, PyTorch, and vLLM steps that the first run skipped in favor
of automation. It is a reproduction with corrections, not a run of the unmodified guide. Every
correction it needed is listed below and is in the guide in this change.

## Scope

**Run:** guide sections 1 to 10 and section 12 (the reproduction path and teardown), including
the manual sections 4 to 8 and the guarded deploy, smoke, tenant-concurrency, noisy-tenant,
evidence, evaluation, champion initialization, and GPU visibility steps from section 9.

**Not run in this rerun:**

- The benchmark step (up to 60 minutes) and the incident drill (`redis-outage`). Benchmarks and
  drills were run earlier on the project's hosts and are documented there.
- Section 11, the controlled failure. Recorded earlier.
- Promotion and rollback. Demonstrated earlier; the 7B result is not yet human-reviewed (see
  **Human review still pending**).
- The two local demos (`demo-gateway-cancellation`, `demo-redis-outage`). They target the
  root CPU `docker-compose.yml`, not the GPU profile; they failed on the GPU host and are not
  part of the GPU reproduction.

## Run record

- Instance `i-01dbaf588e038cab9`, `g6.xlarge`, `us-east-1a`, AMI `ami-0b9493369813fed42`.
- Source `8d06091` (current `main` at the start of the run).
- Plan checksum `abfb2d54…`: 14 create, 0 update, 0 delete. Expiry `2026-12-02T21:36:04Z`
  (ten hours, the guide's formula).
- Launched 11:38:15 UTC. Teardown applied 12:09:56 to 12:16:41 UTC (destroy plan checksum
  `e76bc3a4…`, 14 resources). The independent absence check passed.
- Compute estimate for this instance: about 0.63 hours, roughly USD 0.51 at USD 0.8048/h.

## Results by guide section

| Section | Result |
| --- | --- |
| 1–2 Tools, identity, plan | Preflight passed; validate 12 of 12; plan creates-only; apply matched the reviewed checksum. |
| 3 Host and source | Ubuntu 24.04.5, one L4, expiry timer set. Source pinned to `8d06091`, worktree clean. |
| 4 NVIDIA driver (manual) | Pinned driver 580.196.11 and CUDA 13.0.3 installed with the checksum-checked keyring; reboot; `nvidia-smi` shows one L4; `nvcc` 13.0. |
| 5 Docker and NVIDIA toolkit | Docker 29.9.3, Compose 5.8.1, NVIDIA runtime configured with checksummed keys. |
| 6 Container GPU access | The digest-pinned CUDA base image sees one L4. |
| 7 PyTorch and profiling | Hash-locked PyTorch installed; dry run and matmul passed (256–1024). Triton vector-add passed after `python3.12-dev` was installed. Nsight Systems and Compute profiles completed; the vector-add check passed. |
| 8 Manual vLLM | Health 200 after 12 polls; `gpu-default` listed; chat completion finished `stop`; container stopped and removed; port 8000 free; GPU idle. |
| 9 Compose deploy | Compose config and identity generation done; vLLM started alone, then the digest `652f86cb…` set; deploy readiness 200 on both gateways and vLLM; tenant requests 200; denied model 403; authenticated smoke `passed: true` with pins set. |
| 9 Tenant tests | Concurrency: over-limit requests received 429 (`tenant queue wait exceeded`) and the rest 200. Noisy tenant: 429 for the over-limit tenant, 200 for the others. Request content not saved. |
| 9 Evaluation and champion | Evaluation MLflow run `c1aa2872…`: automatic gate pass, 6 of 7 passed, 0 failed; human review still required. Champion initialized. |
| 9 GPU visibility | `passed: true`; one L4 visible with GPU access; `inference_services_changed: false`. |
| 10 Ansible | Syntax and check mode pass with the expiry supplied. First configure run: changed 8, failed 0. Second run: changed 0, failed 0. |
| 12 Export and teardown | Observability export at `8d06091`: all scrape targets up, four successful requests, Tempo count capped at 200 and marked, Grafana 200, cost join on instance hours. Compose down exit 0. Teardown and absence check passed. |

Evidence: `docs/gpu-lab/evidence/clean-room/2026-12-02-rerun-*`.

## Gaps found in the rerun, and their corrections

1. **Pin package name.** The guide's `nvidia-driver-pinning-580=580.196.11-1ubuntu1` resolved to
   `nvidia-driver-pinning-580.196.11` on this image. The driver is pinned correctly. The guide now
   says to confirm with `dpkg -l | grep pinning`.
2. **Triton needs Python development headers.** The Triton action failed with
   `Python.h: No such file`. `python3.12-dev` is now in the section 4 package list.
3. **Nsight needs the vector-add binary built first, with CUDA on PATH.** The profiling step
   reads `/tmp/gpu-lab-vector-add`, which no step built; the build is `make gpu-cuda-vector-add`.
   The SSM shell omits `nvcc`, so the guide now puts `/usr/local/cuda/bin` on PATH for the build.
4. **Section 10 check and syntax commands omit the expiry.** The role requires
   `gpu_lab_expires_at`; without it the check failed at the expiry task. The guide now passes it.
5. **Local demos in section 9.** The two demo targets belong to the root CPU compose stack and fail on
   the GPU host. The guide now marks them as not part of the GPU profile.
6. **Tenant requests before the gateways listen.** The first request returned an empty reply. The
   guide now waits for each gateway's `/healthz` first.
7. **Foreground vLLM on SSM.** A foreground container ends with the SSM session. The guide now notes
   the detached (`-d`) run used for this rerun; the flags are unchanged.
8. **Stale cap wording.** Section 2 still said `$25` and `$40`. It now says `$50`, the approved cap.
9. **Harmless warnings.** The Compose step warns that the model-cache volume was not created by Compose
   (it was created by the guide's manual step, with the same name). PyTorch warns that NumPy is absent;
   the matmul and Triton checks do not need it. Neither changed a result.

Gaps 1 to 8 are corrections to the guide. Gap 9 needed no change.

## Human review still pending

The automatic gates pass for both the 1.5B champion and the 7B candidate. Each also records
`human_review_required: true` for the `short-summary` case. No reviewer assessment of that case has
been recorded. The 7B replay record from 2026-12-01 has `human_review.status: "pending"`, and its
completion text is deliberately not retained in the repository.

Owner approval to promote the 7B candidate was given in chat. That authorizes the release. It is not
a review of the summary text, and the record does not say it is. Until a reviewer records a decision on
the `short-summary` output for each model, the subjective quality of both models is unassessed.

## Limits

- This is a reproduction with corrections. Gaps 1 to 8 would have failed a strictly unmodified run.
- The rerun did not cover the benchmark, the incident drill, or section 11.
- Billing settlement is a dated follow-up (Cost Explorer lags one to two days; check on or after
  2026-12-04).
