# Single-L4 project checkpoint and billing report

**Snapshot date:** 2026-12-01 UTC  
**Repository commit:** `1bb82737232663cafcbf6005524cf153633a9641` (PR #187)  
**Status:** The project is at a documented checkpoint. The full project goal is **not complete**.

## Executive summary

This repository now contains a real single-NVIDIA-L4 inference lab with executed evidence for Ubuntu/NVIDIA/CUDA setup, GPU containers, PyTorch computation, vLLM model serving, authenticated multi-tenant inference, monitoring, benchmark runs, model evaluation, and controlled incident recovery. Several project phases have passed meaningful acceptance checks.

The required end-to-end project lifecycle is still missing important acceptance evidence. In particular, the final model release lifecycle, the retry-amplification drill, some observability exports, a final clean-room GPU reproduction, final resource teardown and independent cleanup verification, settled billing, and the full educational deliverables remain incomplete. This checkpoint must not be represented as completion of the original goal.

PR #187 merged as `1bb8273` after all six required GitHub checks passed. It preserves retry failure context and adds the session handoff and incident record. A third bounded retry attempt was later run after host source refresh; it failed at the expected-502 assertion and recovered vLLM in 32.469 seconds. The actual HTTP status was not retained; see the incident follow-up.

## Phase status

| Phase | Status at checkpoint | Remaining acceptance work |
| --- | --- | --- |
| 1. Audit, research, architecture | Complete | Keep final documentation consistent with the built system. |
| 2. AWS single-L4 infrastructure | Deployed with Terraform and operated under expiry | Complete final evidence export, exact scoped teardown, independent absence checks, and billing reconciliation. |
| 3. Linux/NVIDIA/CUDA/Ansible | Manual GPU setup, CUDA/PyTorch/container validation, and two idempotent Ansible convergences passed | Installation from a truly absent package state was not observed; document this limitation. |
| 4. CUDA performance lab | CUDA/Triton measurements and Nsight Systems capture completed | Nsight Compute unavailable; retain the limitation and real measurements. |
| 5. Model serving | Pinned Qwen/vLLM completion, streaming, and recovery passed on L4 | Preserve model artifact and memory limits in final docs. |
| 6. Multi-tenant gateway | Signed tenant requests, authorization, quotas, streaming/cancellation, fail-closed and noisy-tenant checks passed on one host | Does not establish physical GPU isolation or multi-host high availability. |
| 7. Observability | Live metrics and Redis/DCGM alert/recovery checks passed | Dashboard and trace exports/correlation, external alert delivery, and telemetry-to-cost join remain. |
| 8. Benchmarks and FinOps | Real vLLM and gateway benchmark results recorded | Finish the telemetry/cost join and final billing reconciliation. |
| 9. Evaluation and releases | Deterministic evaluation and failing candidate rejection passed; champion restored | Human review, independent approval, sequential promotion, and verified rollback remain. |
| 10. Incident response | Many real bounded incidents and recoveries documented | Retry drill remains failed/inconclusive. Do not claim a successful two-attempt drill. |
| 11. Automation and CI | Terraform, Ansible, Compose, guarded cloud commands, and CI have been used | The final clean-room cycle and its evidence remain. |
| 12. Clean-room and teardown | Not complete | Reproduce the approved environment, export evidence, destroy only scoped disposable resources, and verify absence independently. |

The detailed resume instructions and acceptance gates are in [the session handoff](SESSION_HANDOFF_2026-12-01.md), [implementation status](IMPLEMENTATION_STATUS.md), and [execution journal](EXECUTION_JOURNAL.md).

## Current financial record

### Runtime arithmetic

The last tracked snapshot, at 2026-12-01 21:59 UTC, extrapolated cumulative GPU runtime to **26.02 hours out of the 30-hour planning ceiling**. At the recorded EC2 rate of **$0.8048 per hour**, compute-only arithmetic is:

`26.02 hours × $0.8048/hour = $20.940896` (about **$20.94**).

This calculation is an estimate based on tracked runtime, not an invoice. It excludes or may differ from public IPv4, EBS, network transfer, storage, taxes, other AWS services, credits, and billing adjustments. The estimate was about 3.98 GPU hours below the 30-hour planning ceiling at that timestamp. The current approved project cap remains **$40**; the 30-hour ceiling and the existing instance expiry remain binding. The documented 30-hour all-in planning envelope is **$37.0912**, using the assumptions in [the cost report](COST_REPORT.md). These figures are not spending authorization to consume the remaining budget.

### Cost Explorer observation

A read-only AWS Cost Explorer query on 2026-12-01 returned project-tagged, daily `UnblendedCost` groups for December 1. AWS marked the result **estimated**. The service groups were:

| Service group | Estimated USD |
| --- | ---: |
| EC2 compute | $4.8288000000 |
| EC2-Other | $0.1158186861 |
| Amazon S3 | $0.0002540000 |
| DynamoDB | $0.0000171875 |
| **Sum of returned groups** | **$4.9448898736** |

The sum is calculated from the returned service groups because the grouped response had no top-level total. It is a **one-day, project-tag-filtered estimate**, not the lifetime project bill. Tag activation/reporting delay, untagged resources, and billing aggregation make it unsuitable as a reconciliation of the $20.94 runtime arithmetic. It also is not a settled invoice. The sanitized response metadata is retained in [the Cost Explorer evidence JSON](evidence/cost/2026-12-01-cost-explorer-project-tag.json). No credentials, account number, or whole-account spending details are included.

### Billing conclusion

At this checkpoint, actual settled cumulative project cost is **unknown**. The package records two separate observed measures without pretending they reconcile:

1. Tracked L4 runtime multiplied by the documented hourly rate: about $20.94 compute-only as of 21:59 UTC.
2. Cost Explorer project-tag estimate for December 1 only: about $4.9449, marked estimated.

Final billing requires a post-teardown Cost Explorer/available invoice review after usage settles, plus an inventory of any retained shared resources. The project’s $10 account-wide Budget is an alert, not a spending stop; it includes unrelated usage and does not set the project’s $40 authorization cap.

## Safe closeout status

- Retry-amplification: **not passed**. Three attempts failed/inconclusively. The second reported a vLLM recovery readiness timeout. The third reported a response other than expected HTTP 502 and recovered in 32.469 seconds; independent checks after it found all 13 services ready, clean admission state, and backend-error metric count zero. The actual third response status was not retained. Source inspection shows the router can return HTTP 503 before backend dispatch when no target is healthy; this is a likely mismatch. PR #187 fixes failure-stage preservation, but route-rejection telemetry and drill semantics remain to be corrected. See [incident record](incidents/INCIDENT-GPU-RETRY-DRILL-ATTEMPT-001.md).
- Infrastructure: the project GPU environment was still described as active under its expiry in the latest verified state. This checkpoint does not claim destruction or resource absence.
- Evidence: public evidence is sanitized; private raw logs and state were not copied into the repository.
- Historical untracked `uv.lock`: not staged, modified, or deleted by PR #187.
- Next work order: reconcile PR #187 (done), complete any feasible model release and observability evidence, then clean-room/evidence/teardown/billing in dependency order, and finish the remaining educational deliverables. If time or spend limits prevent a gate, leave it explicitly incomplete.

## Final completion decision

At the owner's 2026-12-01 stop request, the project is **checkpointed and paused, ready to resume**. It cannot truthfully be marked **fully done** under the original definition of done until the missing gates above are executed and independently evidenced. This report is a final package for this session, not a substitute for the requested full final project report, manual reproduction guide, handbook, benchmark/incident/interview deliverables, and downloadable PDF/Word outputs.
