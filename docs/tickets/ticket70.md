# Ticket 70: align the architecture with pinned GPU software candidates

## Objective

Make the architecture describe the current non-GPU preparation accurately. The host,
container, PyTorch, vLLM, and model inputs now have pinned, dated candidates. The
document must not describe them as unpinned, and must not suggest that a pin proves
the stack works on an NVIDIA L4.

## Current state

PR #69 head `654963b` passed all six required jobs in run `46208438814`, had no
unresolved review threads, and merged as `375766f` at 2026-11-29 00:58 UTC. PR #70 was
auto-closed when the parent branch was deleted. The exact old base ref `f5915e8` was
temporarily restored so the PR could be reopened and retargeted to `main`; the
temporary ref was then removed. PR #70's five PR-specific commits are now restacked
on `main`; its new head is not yet published or CI-validated. Applied G/VT quota is
approved at 4.0 vCPUs, but launch gates remain open and no project AWS resource exists.

## Research and architecture

The dated candidate versions and artifact digests are recorded in
`docs/gpu-lab/RESEARCH_NOTES.md`, Ansible defaults, the standalone Compose profile,
and the GPU batch runbook. The architecture now summarizes Ubuntu 24.04, NVIDIA
driver 580.196.11, CUDA Toolkit 13.0.3, NVIDIA Container Toolkit 1.20.2, Docker
29.9.3/Compose 5.8.0, standalone PyTorch 2.14.0+cu130, the vLLM v0.34.0 AMD64
image digest, and the pinned Qwen 1.5B model revision. Each is explicitly called a
candidate pending a fresh review and real host validation.

## Acceptance criteria

- [x] Architecture no longer says the researched versions are unpinned.
- [x] The architecture distinguishes source pins and metadata research from real
  driver installation, CUDA computation, container access, and inference evidence.
- [x] The L4 remains labeled as the required validation boundary.
- [x] Local documentation links and whitespace validation pass.
- [x] The prior PR #70 head passed its required workflow.
- [x] Rebase PR #70's five PR-specific commits onto current `main` after PR #69 merged.
- [ ] Publish the rebased PR #70 and pass current required CI.

## Commands and validation

`git diff --check` passed after restack. A current relative-link scan and current PR
checks remain to be run. Prior PR #70 head `e5af488` passed six required jobs in run
`46116077981`, including local E2E; that result does not validate the current rebased
head. No separate clean-room rerun was performed; this documentation change does not
modify implementation, and the PR workflow owns its single local CI cycle.

## Issues, alternatives, and limitations

The previous architecture paragraph was stale: it said exact versions were unpinned
even though the later host manifest and research notes pinned candidate versions.
The correction adds a compact source-of-truth summary and states the remaining
uncertainty. It does not claim that NVIDIA/CUDA, Docker GPU access, PyTorch, vLLM, or
model inference work on an L4.

The versions must be checked again immediately before any authorized GPU session.
Quota approval alone is not spending authorization. The shared Terraform backend,
budget recipient, exact saved plan, aggregate estimate within $25, runtime expiry,
and teardown checks remain launch gates.

## Security and cost

Documentation-only change. No credentials, state, plans, or private information were
added. No AWS calls, downloads, infrastructure changes, GPU runtime, or cost.

## Evidence and outstanding work

Prior evidence includes successful PR #70 run `46116077981` and local diff/link checks. Those establish documentation consistency only, not runtime compatibility. The new rebased head needs CI and review. The designated clean-room record at source `49076a5`, run `46114955314`, validates local CPU only.
