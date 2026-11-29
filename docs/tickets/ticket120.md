# Ticket 120 — Reconcile the native deployment PR

## Objective

Record the verified merge and validation state for PR #119, which removes DavDeploy
from the current project plan and directs deployment through repository-managed tools.

## Verified result

GitHub confirms PR #119 merged at 2026-11-29 22:08 UTC as `4d718b7`. All six required
checks passed in workflow run `46315448007`, including the local end-to-end job. The
automated review found no issues. GitHub removed the remote source branch. The local
branch was deleted after the worktree moved to detached `origin/main`; merge state was
verified from GitHub because squash merge does not preserve source-commit ancestry.

## Current state and limitations

The active deployment path is the repository's guarded Terraform, Ansible, Session
Manager, and Docker Compose workflow. The code and documentation have not been executed
against an EC2 L4. The latest AWS inventory remains from ticket #118: project remote
state, lock table, and Budget are absent; no project infrastructure or GPU spend exists.
The private Budget recipient, approved run window, exact current plan/cost review,
expiry and cleanup verification, and separate apply authorization remain outstanding.
The $25 total ceiling remains in force.

## Evidence

- GitHub PR #119 state: merged as `4d718b7`.
- Workflow run `46315448007`: six required CI jobs passed.
- Automated Codex PR review: completed with no findings.
- Remote source branch: absent after merge; local branch deleted after merge verification.
- No AWS call or mutation was performed for merge reconciliation.

See the [execution journal](../gpu-lab/EXECUTION_JOURNAL.md), [implementation status](../gpu-lab/IMPLEMENTATION_STATUS.md), and [evidence manifest](../gpu-lab/EVIDENCE_MANIFEST.md).

## Next task

Continue launch-readiness work that does not require GPU. Do not create billable
resources until the missing Budget and state controls are resolved, exact cost and
expiry are reviewed, and the owner separately authorizes the exact saved plan.
