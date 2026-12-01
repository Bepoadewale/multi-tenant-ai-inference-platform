# Documentation

Start with the [main README](../README.md). It explains what the platform does, the
real L4 work completed so far, and which project gates remain.

| If you want to know… | Read… |
| --- | --- |
| how the services fit together and which APIs exist | [Architecture](architecture/) |
| how to run, observe, or troubleshoot the local platform | [Operations](operations/) |
| how model releases and a future cloud pilot work | [Delivery](delivery/) |
| how identity, tenant limits, agent access, and privacy are protected | [Security](security/) |
| exactly what was tested and what remains only planned | [Governance](governance/) |
| how to discuss the project in an interview | [Portfolio](portfolio/) |
| how to prepare for AI infrastructure interviews using this project | [GPU lab interview preparation](gpu-lab/INTERVIEW_PREPARATION.md) · [ticket 61](tickets/ticket61.md) |
| resume the paused 2026-12-01 single-L4 goal from its exact stop state | [phase handoff](gpu-lab/SESSION_HANDOFF_2026-12-01.md) · [retry incident](gpu-lab/incidents/INCIDENT-GPU-RETRY-DRILL-ATTEMPT-001.md) · [ticket 189](tickets/ticket189.md) · [checkpoint and billing](gpu-lab/PROJECT_CHECKPOINT_AND_BILLING_REPORT.md) |
| how to diagnose GPU-lab failures and report benchmark results | [incident response handbook](gpu-lab/INCIDENT_RESPONSE_HANDBOOK.md), including container GPU visibility, bounded cache pressure, and retry amplification drills · [benchmark report framework](gpu-lab/BENCHMARK_REPORT.md) · [ticket 62](tickets/ticket62.md) |
| track the CUDA matmul correctness failure and scale-aware numerical gate | [draft PR #138](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/138) · [ticket 138](tickets/ticket138.md) · [CUDA performance lab](../benchmarks/cuda_performance/README.md) · [benchmark report](gpu-lab/BENCHMARK_REPORT.md) |
| how the complete project report is structured and what evidence remains | [draft final project report](gpu-lab/FINAL_PROJECT_REPORT.md) · [ticket 63](tickets/ticket63.md) |
| how to run bounded GPU host operations with explicit guards | [ticket 64](tickets/ticket64.md) · [host operation scripts](../scripts/gpu-ec2-host-action.sh) |
| how to prepare a bounded Triton kernel and GPU profiler lab | [CUDA performance lab](../benchmarks/cuda_performance/README.md) · [ticket 65](tickets/ticket65.md) |
| how quota, release, CI, and evidence status were reconciled | [ticket 66](tickets/ticket66.md) |
| how the current pull-request queue and backlog were reconciled | [ticket 67](tickets/ticket67.md) |
| how GPU host automation and CI readiness are tracked | [ticket 68](tickets/ticket68.md) |
| how current AWS price inputs and the GPU cost envelope are recorded | [ticket 69](tickets/ticket69.md) |
| how the single-L4 architecture and runtime choices are tracked | [architecture](gpu-lab/ARCHITECTURE.md) · [ticket 70](tickets/ticket70.md) |
| how model release preparation and remaining validation gates are tracked | [ticket 71](tickets/ticket71.md) |
| how the GPU report teaches project concepts without claiming execution | [draft report](gpu-lab/FINAL_PROJECT_REPORT.md) · [ticket 72](tickets/ticket72.md) |
| latest AWS quota, capacity, and project-resource reconciliation | [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [cost report](gpu-lab/COST_REPORT.md) · [ticket 73](tickets/ticket73.md) |
| guardrails for creating the project's remote Terraform state | [bootstrap guide](../infrastructure/terraform/bootstrap/README.md) · [ticket 74](tickets/ticket74.md) |
| the AI and GPU concepts used throughout this project | [AI infrastructure handbook](gpu-lab/AI_INFRASTRUCTURE_HANDBOOK.md) · [ticket 75](tickets/ticket75.md) |
| validate relative links in the project goal, GPU guide, and lab documents | [`make gpu-docs-validate`](../Makefile) · [ticket 76](tickets/ticket76.md) |
| test the single-L4 expiry controls without AWS access | [`terraform test`](../Makefile) · [ticket 77](tickets/ticket77.md) |
| test single-L4 network and SSH exposure guardrails without AWS access | [`terraform test`](../Makefile) · [ticket 78](tickets/ticket78.md) |
| test project-owned resource tags without AWS access | [`terraform test`](../Makefile) · [ticket 79](tickets/ticket79.md) |
| test single-L4 Terraform input boundaries without AWS access | [`terraform test`](../Makefile) · [ticket 80](tickets/ticket80.md) |
| validate approved saved Terraform GPU plans | [saved-plan validator](../scripts/gpu_ec2_plan_summary.py) · [ticket 81](tickets/ticket81.md) |
| validate the automatic GPU expiry schedule target | [ticket 82](tickets/ticket82.md) |
| bind GPU expiry plans to their instance and IAM role | [ticket 83](tickets/ticket83.md) |
| bind saved GPU plans to one VPC, subnet, route, and security group | [ticket 84](tickets/ticket84.md) |
| safely migrate and retire the project's remote Terraform bootstrap state | [ticket 86](tickets/ticket86.md) · [bootstrap teardown guide](../infrastructure/terraform/bootstrap/README.md) |
| reconcile the latest merge, review, CI, and launch-gate status | [ticket 87](tickets/ticket87.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| resume the 2026-12-01 phase-by-phase L4 project checkpoint | [session handoff](gpu-lab/SESSION_HANDOFF_2026-12-01.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) · [retry incident](gpu-lab/incidents/INCIDENT-GPU-RETRY-DRILL-ATTEMPT-001.md) · [ticket 187](tickets/ticket187.md) |
| track the 2026-11-29 price/quota refresh and provisional $25 cost envelope | [PR 88](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/88) · [ticket 88](tickets/ticket88.md) · [cost report](gpu-lab/COST_REPORT.md) |
| reconcile PR #88's CI, merge, and current launch gates | [PR 89](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/89) · [ticket 89](tickets/ticket89.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| record PR #89's verified merge and outstanding AWS launch gates | [PR 90](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/90) · [ticket 90](tickets/ticket90.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| reconcile current quota, PR, and Phase 2 state after PR #90 | [ticket 91](tickets/ticket91.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| record PR #91's merge and full Terraform static-validation results | [PR 92](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/92) · [ticket 92](tickets/ticket92.md) · [validation record](gpu-lab/VALIDATION.md) |
| reconcile stale goal/status snapshots and current launch gates | [ticket 91](tickets/ticket91.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| reconcile PR #92's verified merge and current Phase 2 launch gates | [ticket 93](tickets/ticket93.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| test exact bootstrap plan safeguards before any AWS apply | [validator tests](../gateway/tests/test_gpu_ec2_bootstrap_scripts.py) · [ticket 94](tickets/ticket94.md) |
| verify the live project Budget and alert subscribers before EC2 planning | [Budget guard](../scripts/gpu_ec2_budget_guard.py) · [ticket 95](tickets/ticket95.md) |
| record the verified PR #95 merge and current Phase 2 launch gates | [ticket 96](tickets/ticket96.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| reconcile current AWS inventory, quota, and remaining Phase 2 gates | [ticket 97](tickets/ticket97.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| correct the latest targeted DynamoDB cost lookup in the GPU estimate | [ticket 98](tickets/ticket98.md) · [cost report](gpu-lab/COST_REPORT.md) |
| correct the S3 request pricing source and allowance | [ticket 99](tickets/ticket99.md) · [cost report](gpu-lab/COST_REPORT.md) |
| refresh internet-egress pricing and the GiB-to-GB cost calculation | [ticket 100](tickets/ticket100.md) · [cost report](gpu-lab/COST_REPORT.md) |
| reconcile PR #100 merge and Scheduler pricing lookup limits | [ticket 101](tickets/ticket101.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| confirm Scheduler pricing and record PR #101 merge | [ticket 102](tickets/ticket102.md) · [cost report](gpu-lab/COST_REPORT.md) · [validation record](gpu-lab/VALIDATION.md) |
| review current AWS launch blockers and the non-GPU-to-GPU handoff boundary | [ticket 103](tickets/ticket103.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| update deprecated GitHub Actions JavaScript runtimes | [ticket 104](tickets/ticket104.md) · [CI workflow](../.github/workflows/ci.yml) |
| reconcile PR #104 and verify current non-GPU readiness | [ticket 105](tickets/ticket105.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| refresh GPU model/runtime metadata and record local image cleanup | [ticket 106](tickets/ticket106.md) · [research notes](gpu-lab/RESEARCH_NOTES.md) · [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) |
| recheck pinned Ubuntu, NVIDIA, Docker, and PyTorch package metadata | [ticket 107](tickets/ticket107.md) · [research notes](gpu-lab/RESEARCH_NOTES.md) · [host install manifest](gpu-lab/GPU_HOST_INSTALL_MANIFEST.md) |
| reconcile PR #107 merge and current non-GPU handoff gates | [ticket 108](tickets/ticket108.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| refresh authenticated AWS launch preflight and exact-name inventory | [ticket 109](tickets/ticket109.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| deploy the single-L4 profile through repository-managed Terraform, Ansible, Session Manager, and Compose | [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) · [single-GPU Compose profile](../deployments/single-gpu/README.md) · [Ansible host configuration](../infrastructure/ansible/README.md) |
| remove DavDeploy from the active deployment path and continue with repository-managed GPU deployment | [ticket 119](tickets/ticket119.md) · [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| record PR #119 merge, CI, review, and branch cleanup | [ticket 120](tickets/ticket120.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #120 merge and current launch gates | [ticket 121](tickets/ticket121.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| record PR #121 merge and current launch readiness | [ticket 122](tickets/ticket122.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #122 merge state | [ticket 123](tickets/ticket123.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| record PR #123 merge and current AWS setup gates | [ticket 124](tickets/ticket124.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #124 merge and record the required private launch input | [ticket 125](tickets/ticket125.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| reconcile PR #125 merge and current launch blockers | [ticket 126](tickets/ticket126.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #126 merge and current project readiness | [ticket 127](tickets/ticket127.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #127 merge and AWS launch gates | [ticket 128](tickets/ticket128.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| record PR #128 merge and persistent AWS gate status | [ticket 129](tickets/ticket129.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| configure the private Budget-recipient input locally and refresh the remaining non-GPU work | [ticket 130](tickets/ticket130.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| reconcile PR #130 merge and current non-GPU/AWS authorization gate | [ticket 131](tickets/ticket131.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #131 merge and the exact bootstrap apply gate | [ticket 132](tickets/ticket132.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| apply and verify the authorized AWS bootstrap, record billing scope, and fix its state verifier | [ticket 133](tickets/ticket133.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [cost report](gpu-lab/COST_REPORT.md) |
| migrate and independently verify encrypted remote Terraform state | [ticket 134](tickets/ticket134.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| refresh launch pricing, AWS cost visibility, and the current GPU launch gates | [ticket 135](tickets/ticket135.md) · [cost report](gpu-lab/COST_REPORT.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| record the first real L4 batch, manual Qwen/vLLM results, Compose health-check fix, benchmark failure, and verified teardown | [PR #137](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/137) · [ticket 137](tickets/ticket137.md) · [GPU validation](gpu-lab/VALIDATION.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| record the L4 benchmark/evaluation, Redis alert and recovery, 14-resource teardown, and final documentation status | [draft PR #141](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/141) · [ticket 141](tickets/ticket141.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [cost report](gpu-lab/COST_REPORT.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| reconcile PR #126 merge and current project readiness | [ticket 127](tickets/ticket127.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| record repository-side non-GPU handoff readiness and remaining AWS/GPU gates | [ticket 110](tickets/ticket110.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| reconcile PR #110 merge state and record missing exact launch inputs | [ticket 111](tickets/ticket111.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| refresh exact AWS quota, capacity offerings, and project resource gates | [ticket 112](tickets/ticket112.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| recover safely from an initial G6 launch failure caused by temporary AZ capacity | [ticket 155](tickets/ticket155.md) · [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) · [sanitized capacity-failure evidence](gpu-lab/evidence/infrastructure/2026-12-01-initial-capacity-failure.md) |
| record PR #112 merge and its verified documentation/CI results | [ticket 113](tickets/ticket113.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [execution journal](gpu-lab/EXECUTION_JOURNAL.md) |
| prepare a bounded container-only NVIDIA GPU visibility failure and recovery drill | [ticket 168](tickets/ticket168.md) · [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) |
| preserve backend completion reasons in gateway and OpenAI-compatible stream responses | [PR 114](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/114) · [ticket 114](tickets/ticket114.md) · [gateway tests](../gateway/tests/test_vllm_streaming.py) |
| reconcile PR #114 merge and current non-GPU/AWS handoff state | [ticket 115](tickets/ticket115.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| correct current gateway baseline claims and reconcile PR #115 | [ticket 116](tickets/ticket116.md) · [repository audit](gpu-lab/REPOSITORY_AUDIT.md) · [persistent goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) |
| record PR #116 merge and current AWS launch gates | [ticket 117](tickets/ticket117.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| refresh the guarded single-L4 AWS preflight without applying resources | [ticket 118](tickets/ticket118.md) · [implementation status](gpu-lab/IMPLEMENTATION_STATUS.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) |
| how the authenticated GPU gateway benchmark is prepared | [gateway benchmark ticket](tickets/ticket60.md) |
| why a major technical choice was made | [ADRs](adr/) |
| fundamental AI, GPU, inference, performance, and reliability concepts | [AI infrastructure handbook](gpu-lab/AI_INFRASTRUCTURE_HANDBOOK.md) |
| the single-L4 GPU project, progress, risks, and evidence | [GPU lab goal](goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md) · [implementation backlog](gpu-lab/IMPLEMENTATION_BACKLOG.md) · [architecture](gpu-lab/ARCHITECTURE.md) · [repository audit](gpu-lab/REPOSITORY_AUDIT.md) · [cost report](gpu-lab/COST_REPORT.md) · [evidence manifest](gpu-lab/EVIDENCE_MANIFEST.md) · [GPU lab status](gpu-lab/IMPLEMENTATION_STATUS.md) · [local environment readiness](gpu-lab/LOCAL_ENVIRONMENT_READINESS.md) · [quota appeal record](gpu-lab/QUOTA_APPEAL_DRAFT.md) · [manual reproduction guide](gpu-lab/MANUAL_REPRODUCTION_GUIDE.md) · [GPU batch runbook](gpu-lab/GPU_BATCH_RUNBOOK.md) · [deprecated DavDeploy handoff history](gpu-lab/DAVDEPLOY_HANDOFF.md) · [GPU host install manifest](gpu-lab/GPU_HOST_INSTALL_MANIFEST.md) · [Ansible host configuration](../infrastructure/ansible/README.md) · [non-GPU validation ticket](tickets/ticket105.md) · [sequential LLM release design](gpu-lab/SEQUENTIAL_LLM_RELEASE_DESIGN.md) · [single-GPU Compose profile](../deployments/single-gpu/README.md) · [CUDA performance preparation](../benchmarks/cuda_performance/README.md) · [CUDA preparation ticket](tickets/ticket49.md) · [GPU benchmark preparation ticket](tickets/ticket47.md) · [LLM evaluation preparation](../evaluations/gpu_llm/README.md) · [LLM evaluation ticket](tickets/ticket48.md) · [LLM release design ticket](tickets/ticket51.md) · [private MLflow evaluation integration](tickets/ticket52.md) · [container dependency lock ticket](tickets/ticket53.md) · [sequential LLM release record ticket](tickets/ticket54.md) · [authenticated LLM release API](tickets/ticket55.md) · [host-side sequential release controller](tickets/ticket56.md) · [Ansible host configuration ticket](tickets/ticket57.md) · [manual guide ticket](tickets/ticket58.md) · [AI infrastructure handbook ticket](tickets/ticket59.md) · [AMI pinning ticket](tickets/ticket40.md) · [quota CLI follow-up](tickets/ticket41.md) · [Terraform preview ticket](tickets/ticket42.md) · [state-lock tests and appeal update](tickets/ticket43.md) · [GPU batch preparation ticket](tickets/ticket44.md) · [single-L4 Compose profile ticket](tickets/ticket45.md) · [GPU observability preparation ticket](tickets/ticket46.md) · [validation](gpu-lab/VALIDATION.md) · [research notes](gpu-lab/RESEARCH_NOTES.md) |

The local Docker and CPU ONNX demonstration is executed evidence. Cloud/GPU documents
describe either a read-only plan review or future work unless they explicitly say an
AWS runtime action was executed.

| final 2026-12-01 GPU project checkpoint and billing snapshot | [checkpoint and billing report](gpu-lab/PROJECT_CHECKPOINT_AND_BILLING_REPORT.md) · [Cost Explorer evidence](gpu-lab/evidence/cost/2026-12-01-cost-explorer-project-tag.json) · [phase handoff](gpu-lab/SESSION_HANDOFF_2026-12-01.md) |
