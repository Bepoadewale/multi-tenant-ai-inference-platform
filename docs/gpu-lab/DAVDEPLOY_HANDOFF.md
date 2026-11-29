# DavDeploy GPU handoff checklist

**Status:** prepared for the owner's later deployment request. No DavDeploy operation,
AWS resource creation, or GPU execution has occurred. This checklist describes the
repository's requirements; it does not assume what DavDeploy provisions or supports.

## Purpose and boundary

The owner plans to use DavDeploy to deploy the product onto an NVIDIA L4 GPU after the
non-GPU repository work is ready. AWS infrastructure must still be created and
destroyed through this repository's Terraform, using encrypted and locked state,
reviewed plans, the project budget guard, and independent teardown verification.
DavDeploy's role is limited to deploying the application onto that Terraform-managed
host; it must not create, change, or destroy AWS resources outside that state. If its
workflow requires unmanaged AWS infrastructure, stop before any cloud operation and
find a Terraform-compatible deployment path.

The existing $25 ceiling covers the authorized AWS experiment. Identify any DavDeploy
fee or other non-AWS charge before deployment rather than assuming it is included.

## Repository files to hand off

- [Single-GPU Compose profile](../../deployments/single-gpu/README.md) and
  [`compose.yaml`](../../deployments/single-gpu/compose.yaml).
- [GPU host installation manifest](GPU_HOST_INSTALL_MANIFEST.md), which lists
  candidate Ubuntu, driver, CUDA, Docker, NVIDIA Container Toolkit, and PyTorch pins.
- [GPU batch runbook](GPU_BATCH_RUNBOOK.md) and
  [manual reproduction guide](MANUAL_REPRODUCTION_GUIDE.md).
- [AWS architecture and boundaries](ARCHITECTURE.md) and
  [cost report](COST_REPORT.md).
- [Implementation status](IMPLEMENTATION_STATUS.md),
  [evidence manifest](EVIDENCE_MANIFEST.md), and
  [risk register](RISK_REGISTER.md).

Use the current merged `main` commit at handoff time. Do not use an old PR branch or
copy credentials, `.env`, private keys, Terraform state, or saved plans into a public
repository or a general-purpose deployment log.

## Required compute and host contract

- Use exactly one NVIDIA L4 GPU at a time. The initial researched host is `g6.xlarge`
  with 4 vCPUs and 16 GiB of system memory; use a larger single-L4 host only if a
  measured requirement and the cost ceiling justify it.
- Use standard Ubuntu Server 24.04 amd64 so driver setup remains visible and
  reproducible. The current driver, CUDA, and container package versions are
  candidates; verify signed repository metadata and compatibility on the actual host.
- Use encrypted, disposable storage sized from the measured image and model cache.
  The initial infrastructure plan uses a 100-GiB gp3 root volume.
- Require a documented hard runtime limit, independent automatic termination, and a
  teardown procedure. A notification budget is not a hard spending control.
- If the DavDeploy host is not AWS EC2 or is not an NVIDIA L4, stop and ask the owner
  before changing the project's accelerator or cloud scope.

## Required runtime contract

- Deploy `deployments/single-gpu/compose.yaml` only after the host has passed the
  manual NVIDIA driver, CUDA-container, and PyTorch GPU checks in the runbook.
- Keep the existing CPU ONNX path and EKS contract unchanged.
- Keep vLLM pinned to its reviewed immutable AMD64 image digest and Qwen model pinned
  to the reviewed repository revision. Verify downloaded model bytes before serving.
- The Compose profile requests one GPU for vLLM and gives DCGM Exporter visibility to
  that same device for metrics. This is shared GPU access, not physical tenant
  isolation.
- Preserve the two gateway replicas, shared Redis admission state, and authenticated
  tenant policy. Their quotas are application controls; they do not partition GPU
  memory or provide host-level isolation.
- Preserve persistent named volumes for the model cache, Redis, MLflow evidence, and
  release-plan state during the run. Export only sanitized evidence; remove temporary
  volumes when the authorized host is terminated and their contents are no longer
  required.
- Keep internal service listeners private. The checked-in Compose profile binds
  operator-facing ports to host loopback and publishes no public listener. If users
  need remote access, use an owner-approved authenticated TLS edge with explicit
  routing; never expose Redis, vLLM, MLflow, Prometheus, Grafana, Tempo, or Alertmanager
  directly to the public internet.

## Secrets and access

- Do not put AWS credentials in containers. Use the approved cloud identity only for
  the infrastructure operations that need it.
- Replace the sample Grafana password with a fresh secret delivered through a
  DavDeploy-supported secret store or equivalent private channel. Never commit it.
- Mount only the tenant identity public key into the gateway. Keep signing private
  keys with the approved caller or secret store; do not copy development keys into a
  public artifact.
- The sample JWT issuer, audience, and tenant fixtures are laboratory settings. Use
  synthetic data and verify authorization failures before accepting traffic.
- Confirm that request logs, traces, benchmark output, and deployment logs exclude
  prompts, completions, authorization headers, private keys, and sensitive tenant data.

## Acceptance checks before accepting a deployment

1. Record the deployment target, account/region, instance type, AMI, expiry time, and
   total-cost estimate. Confirm the approved spending boundary and a cleanup owner.
2. Confirm `nvidia-smi` sees exactly one NVIDIA L4 and the host driver is healthy.
3. Run a GPU-enabled container and synchronized PyTorch matrix operation; retain
   sanitized command output showing the detected GPU and successful computation.
4. Verify Docker GPU access before starting the platform. Confirm the vLLM container
   reports its pinned image digest and sees the same L4.
5. Verify vLLM health, model identity, a normal completion, and a streamed completion.
   A healthy container alone is not proof of working inference.
6. Verify gateway health, one authorized synthetic tenant request, invalid identity
   rejection, model permission rejection, quota rejection, streaming, and shared
   accounting across both gateway replicas.
7. Verify Prometheus targets, live DCGM/vLLM/gateway metrics, a Grafana dashboard,
   and one controlled alert. Inspect a trace to confirm prompt/response data is absent.
8. Export evidence and a sanitized manifest before shutdown. Terminate the instance,
   then independently verify the instance and all temporary project resources are
   gone. Record estimated and settled costs separately.

## Questions to resolve when starting the handoff

Do not assume the answers from this checklist. Confirm with the owner and the actual
DavDeploy interface before launching:

- Can DavDeploy deploy the application onto an EC2 host that this repository's
  Terraform provisions, without creating, changing, or destroying AWS infrastructure?
- Can it run this Docker Compose profile with the NVIDIA Container Toolkit and exactly
  one passed-through L4 device?
- How are environment secrets, the caller's signing key, persistent volumes, and
  private operator access handled?
- What enforces the runtime limit and automatic termination if a session is
  interrupted? Which resources does DavDeploy create, tag, and remove?
- What are the AWS and platform charges, and do all applicable costs fit the approved
  experiment limit?
- How will authenticated external client access be routed without making internal
  services public?

Until these answers are verified, DavDeploy compatibility is a handoff question, not
an implemented or tested integration. The repository's current live preflight also
shows that its own Terraform path lacks its exact remote-state bucket, lock table,
Budget, and alert recipient; see [ticket 109](../tickets/ticket109.md).
