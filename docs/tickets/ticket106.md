# Ticket 106 — Refresh model and runtime metadata before GPU deployment

## Objective

Recheck the pinned Qwen model metadata and vLLM image/release from official command-
line interfaces, document what the checks do and do not prove, and remove only the
unused observability images downloaded during the previous local validation.

## Starting state

- Source: PR #105 merge `adbf7ed`.
- No open PR was present when this package began.
- The pinned runtime was `vllm/vllm-openai:v0.34.0`, and the model pin was
  `Qwen/Qwen2.5-1.5B-Instruct` at
  `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`.
- The last package-index review for NVIDIA, Docker, and PyTorch candidates was
  2026-11-28.

## Research performed

All checks used command-line metadata interfaces; no browser, model file, or image
layer was downloaded.

- `gh api repos/vllm-project/vllm/releases/latest` returned v0.34.0, published
  2026-11-16.
- `docker buildx imagetools inspect vllm/vllm-openai:v0.34.0` returned the same OCI
  index digest and Linux AMD64 child digest as the host-install manifest.
- Hugging Face's model revision API returned the pinned revision, Apache-2.0 license,
  and `Qwen2ForCausalLM` architecture. The model tree API returned BF16 parameter
  metadata and a 3,087,467,144-byte safetensors file with the same recorded LFS
  SHA-256.

These checks reconfirm metadata, not runtime compatibility, image signing, or the
integrity of bytes after a future model download. The Ubuntu/NVIDIA/Docker/PyTorch
package indexes remain dated 2026-11-28 and must be checked again immediately before
host setup; signed repository metadata must be verified on Ubuntu.

## Local image cleanup

After the observability validator passed, read-only `docker ps -a` showed no
containers. The four images that validator had downloaded—Prometheus, Alertmanager,
Tempo, and OpenTelemetry Collector—were removed by their exact image IDs. No other
images or containers were removed. `df -h` continued to report 2.3 GiB available, so
the removal did not visibly reduce host filesystem use.

## Validation and limits

- Research metadata matched existing pins; no version change was needed.
- The updated research notes, batch runbook, and install manifest describe the exact
  verification date and remaining pre-host checks.
- Documentation links and `git diff --check` are run before publication.
- No AWS resource, Terraform plan/apply, model weights, GPU hour, or project spend was
  involved.

## Outstanding work

- Recheck the complete vendor package indexes, signed repository metadata, current
  price, regional capacity, and model/image metadata immediately before any authorized
  GPU host session.
- Actual package installation, artifact verification after download, L4 inference,
  benchmarking, and recovery remain unverified and belong to the later GPU execution.

## Acceptance status

The metadata-only refresh and exact local image cleanup are complete. The project goal
and Phase 2 remain active; no GPU acceptance criterion is claimed complete.
