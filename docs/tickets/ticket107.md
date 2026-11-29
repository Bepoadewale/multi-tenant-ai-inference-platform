# Ticket 107 — Recheck pinned GPU host packages

## Objective

Refresh the Ubuntu/NVIDIA/Docker/PyTorch package-index evidence without downloading
packages or consuming cloud resources. Record the distinction between package-index
presence and installation/runtime proof.

## Starting state

- Source: PR #106 merge `748b4f6` (full commit `748b4f64b0cfd2d5ec896c8cc7e3b71c44f8afc2`).
- No PR was open at the start of this package.
- The host install manifest's package-index review date was 2026-11-28.

## Research performed

On 2026-11-29, Python's standard HTTPS client parsed the official NVIDIA CUDA
Ubuntu 24.04 AMD64, NVIDIA Container Toolkit AMD64, and Docker Ubuntu Noble AMD64
package indexes. The PyTorch CUDA 13.0 wheel index was inspected with `curl`.

Every configured exact pin remains listed: CUDA keyring 1.1-1, NVIDIA R580 driver
packages 580.196.11-1ubuntu1, CUDA Toolkit 13.0.3-1, all four NVIDIA Container
Toolkit packages 1.20.2-1, Docker Engine/CLI 29.9.3, containerd 2.4.2, Buildx
0.39.1, Compose 5.8.1, and PyTorch 2.14.0+cu130 for CPython 3.12 Linux x86_64.
The official index checksums match the values recorded in the research notes and
locks.

The selected R580 package pins remain present even though other R580 versions are
also listed. No candidate was changed: this check establishes availability, not
which candidate is newest or proven compatible. Package bytes were not downloaded;
APT signatures, package installation, kernel/driver compatibility, L4 access, and
inference remain unverified.

## Changes and validation

- Updated the host install manifest review date and research notes.
- Updated ticket #106's cross-reference to this refresh.
- Added this ticket, a journal entry, and a metadata-only evidence entry.
- Ran the repository GPU documentation-link check and `git diff --check`.
- No AWS command, Terraform plan/apply, Docker image pull, GPU execution, or spend.

## Outstanding work

Refresh vendor metadata and verify signatures and actual package downloads on the
Ubuntu host immediately before configuration. Continue to hold all AWS writes until
the missing project state, Budget-recipient verification, exact-plan review, expiry
verification, and separate apply authorization gates are satisfied.

## Acceptance status

The package-index availability refresh is complete as static research. Phase 2 remains
static-only, and no GPU acceptance criterion is complete.
