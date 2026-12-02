# Clean-room GPU reproduction — 2026-12-02

This record covers the final clean-room reproduction of the single-L4 platform from an
absent state, followed by observability exports and scoped teardown. It is evidence of
what was reproduced and what was corrected along the way. It is not a verbatim rerun of
the corrected guide; see **Limits**.

## Starting state

- `origin/main` at `72594e1` for the first deploy; `307c90f` for the final exports (PRs
  #196 and #197 merged in between; see below).
- No project GPU resources were live. The shared Terraform state bucket, lock table, and
  account Budget were retained and were not touched.
- Account `654654474502`, region `us-east-1`, instance type `g6.xlarge`, one NVIDIA L4.
- Expiry set to `2026-12-02T13:10:22Z` (six hours after planning), enforced by the guest
  timer and an EventBridge one-time schedule.

## Sequence and results

| UTC time | Step | Result |
| --- | --- | --- |
| 07:11 | `make gpu-ec2-preflight` (read-only), `make gpu-ec2-validate`, `make gpu-ec2-plan` | Preflight passed. Plan: 14 create, 0 update, 0 delete. Reviewed plan checksum recorded. |
| 07:12 | `GPU_EC2_CONFIRM=apply make gpu-ec2-apply` with the reviewed checksum | 14 resources created. Instance `i-09b80e5a5c843073f` in `us-east-1a`, `ami-0b9493369813fed42`. |
| 07:13 | SSM online; read-only host baseline | Ubuntu 24.04.5, kernel 7.0, one `AD104GL [L4]` on PCI, expiry timer set. |
| 07:14–07:16 | Clone and pin reviewed commit; hash-locked container tools | Head pinned, worktree clean. Venv creation needed a correction (see gap 1). |
| 07:16–07:23 | `gpu-ec2-host-action.sh configure` (Ansible, first run) | `ok=37 changed=18 failed=0`. Playbook requested a reboot after driver install. |
| 07:23 | Reboot through SSM; reconnect | GPU visible on driver 580.196.11; expiry timer survived the reboot. |
| 07:24 | Configure, second run | `ok=39 changed=0 failed=0`. Idempotent. |
| 07:25–07:32 | Identity generation; `.env` from example; vLLM alone to fetch the pinned 1.5B snapshot; digest | Identity files created with modes 600/644/600. vLLM healthy after 12 polls. Digest `652f86cb…` matches the recorded 1.5B artifact. |
| 07:32–07:35 | `gpu-ec2-host-action.sh deploy` | Compose built and started; gateway and vLLM readiness returned 200. |
| 07:35 | `make gpu-ec2-smoke` with account and instance pinned | Passed: spoofed header 200, invalid identity 401, unauthorized model 403, four tenant inference requests and one stream all 200. |
| 07:35–07:36 | `gpu-ec2-host-action.sh evaluate`; champion manifest; initialize | Evaluation MLflow run `50ec5da9…`: gate pass, 6 of 7 passed, 0 failed, human review still required. Champion initialized; runtime, artifact, and gateway checks passed. |
| 07:45 | Observability export, first run | Revealed two exporter defects (gap 6). Fixed in PR #197. |
| 07:52 | Observability export, corrected exporter at `307c90f` | Record written (mode 600, outside the repository). |
| 07:53 | Container GPU visibility check; host evidence snapshot | One L4 visible with GPU access; no devices without it (nonzero exit 6); inference services unchanged. |
| 07:54–08:01 | Reviewed destroy plan (14 GPU-stack resources), guarded apply, `make gpu-ec2-verify-clean` | 14 destroyed. Independent verifier reports project instances, volumes, networking, snapshots, roles, and schedules absent. |

## Observability export (aggregate values at capture)

Source: `docs/gpu-lab/evidence/clean-room/2026-12-02-observability-export.json`.

- Scrape targets: `dcgm`, `node`, `redis`, `vllm`, and both `inference-gateways` replicas, all `up`.
- Gateway requests by outcome: `success` 4 (the smoke test's four inference requests).
- Tokens: prompt 132, completion 8.
- Request latency p95 about 0.45 s and TTFT p95 about 0.074 s, both histogram estimates
  over counters since the gateways started.
- GPU utilization average 0 at capture (idle). Framebuffer used maximum 19,367,264,256 bytes.
- Tempo: 200 traces with root service `inference-gateway`. **The count is capped at the
  search limit of 200**, and the record now says so.
- Grafana health: HTTP 200.
- Telemetry-to-cost join: local fixture token-cost estimate `$0.000033`; instance hours
  input `0.6614` at capture; compute estimate `$0.5323` at `$0.8048/h`. These are estimates,
  not cloud billing.

The export is aggregate only. It contains no request bodies, tokens, prompts, logs, or
Grafana credentials. The record was scanned for account IDs, key material, and tokens
before it entered the repository.

## Gaps found and how each was handled

1. **Venv module missing on a minimal Ubuntu 24.04 image.** `python3.12 -m venv` failed
   (`ensurepip` unavailable), and the package index was stale, so `python3.12-venv` had no
   candidate. *Handled:* the guide now runs `apt-get update` and installs the package first.
2. **Pinned AMI superseded.** The AMI used on earlier hosts is no longer the current
   Canonical image. *Handled:* the guide resolves the current image from Canonical's
   published SSM parameter and records it at apply (`ami-0b9493369813fed42` on this run).
3. **Local identity not in the run path.** The guarded deploy does not create the test
   identity, and the deploy preflight does not check for it. The earlier smoke failure came
   from this. *Handled in the guide:* generate it from the repository root before any gateway
   starts. *Follow-up, not done:* make the preflight fail with a clear message when the
   identity is missing.
4. **Digest before model download.** The guide computed the model digest before the
   snapshot existed; the preflight refuses to deploy without a real digest. *Handled:* start
   vLLM alone, wait for health, then compute the digest.
5. **Smoke target needs account and instance pins.** `make gpu-ec2-smoke` does not supply
   them, and omitting them produces `GPU inference smoke failed: ValueError`. *Handled:* the
   guide sets them. *Follow-up, not done:* have the target pass the pins or fail with a clear
   message.
6. **Exporter defects (PR #196 and fixed in PR #197).** The cost join multiplied kernel uptime
   since the last boot by the instance rate; the reboot made it understate runtime. The Tempo
   search limit silently capped the count. *Handled:* the cost join now takes instance hours
   from the apply record, and the record states the search limit and marks counts that reach
   it.
7. **Stale cap text.** The guide still said USD $40. *Handled:* updated to USD $50, which the
   owner approved on 2026-12-02.

Each correction is in the guide or in merged code. No gap was worked around by hand without
being recorded here.

## Not repeated in this clean room

The following were exercised earlier on the project's hosts and were **not** repeated on the
clean host: benchmarks, the incident drills (Redis outage, gateway failover, retry
amplification, noisy tenant, cancellation), and the release promotion and rollback. This
reproduction covers the core path: infrastructure, host configuration, deployment,
authenticated inference, one evaluation with champion initialization, observability export,
container GPU access, and teardown.

## Limits

- The guide was corrected during the run. A verbatim rerun of the corrected guide from
  absence has not been performed. That would be one more GPU lifecycle, roughly an hour at
  about $0.80/h plus teardown; it is available on request.
- The observability record reflects the exporter at `307c90f`. The gateway images were built
  from `72594e1`, which is the commit pinned in the deployment's `.env`. The exporter does not
  change any running service, but the two commits differ by the exporter and its tests.
- The evaluation is an automatic gate with human review still required. Approval is a
  separate decision and was not recorded here.
- Billing settlement from Cost Explorer is pending (it lags one to two days).

## Teardown

Destroy plan checksum `c7e3e9d0…` listed 14 GPU-stack resources. The guarded apply destroyed
all 14 at 07:54–08:01 UTC. The independent verifier then reported the project GPU environment
absent. Shared state, the lock table, and the Budget were outside this run and were not
modified.
