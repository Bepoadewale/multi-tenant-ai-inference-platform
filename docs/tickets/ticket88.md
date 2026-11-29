# Ticket 88 — Refresh Phase 2 cost and quota readiness

**Status:** Accepted — PR #88 merged as `87d5e04`; all six required checks passed and
the review bot reported no findings. No AWS mutation or GPU execution.

## Objective

Refresh current cost and quota inputs using read-only AWS CLI calls, reconcile the
latest GitHub merge state, and keep the persistent goal's financial and launch gates
accurate. The `$25` project ceiling remains fixed.

## Current state and research

- PR #86 merged as `c5e4259`; PR #87 merged as `e808c2d`; GitHub currently lists no
  open PRs.
- The applied On-Demand G/VT quota is 4.0 vCPUs. The instance offering query returned
  `g6.xlarge` in five `us-east-1` Availability Zones. Offerings are not a capacity
  reservation.
- AWS Price List API matched `$0.8048/hour` for shared Linux On-Demand `g6.xlarge`,
  `$0.005/hour` for an in-use public IPv4, `$0.08/GB-month` for gp3 storage, and
  `$0.023/GB-month` for first-tier S3 Standard storage. The SKUs and effective dates
  are in `docs/gpu-lab/COST_REPORT.md` and `VALIDATION.md`.
- DynamoDB and data-transfer filters returned no products. The existing conservative
  allowances remain, labeled provisional. No revised catalog rate is inferred.
- The unchanged bounded estimate is `$18.51932705` (about `$18.52`) with `$6.4807`
  of provisional headroom. It is not an exact plan or permission to spend.
- No project Budget, remote state, or verified private Budget alert recipient exists.

## Work completed in this package

- Updated the cost report, persistent goal, status, backlog, validation record,
  evidence manifest, and documentation index.
- Corrected stale PR #87 open-state text and repaired the evidence-manifest heading
  and introductory paragraph that had been joined to a table row.
- Recorded two failed CLI lookup attempts accurately: a repeated filter option and a
  subprocess missing the selected AWS profile. Corrected read-only calls succeeded.

## Security and financial limits

- No AWS credentials, account number, private contact address, or secrets are recorded.
- No AWS mutation, Terraform cloud plan/apply/destroy, model download, GPU hour, or
  project spend occurred.
- No apply authorization is requested or implied. Keep all changes within the
  existing $25 limit; exact-plan review and separate authorization remain required.

## Validation and evidence

- Run `make gpu-docs-validate` and `git diff --check` before publication.
- GitHub PR checks must pass at the final head before merge.
- `docs/gpu-lab/VALIDATION.md` and `EVIDENCE_MANIFEST.md` record what the read-only
  results demonstrate and their limits.

## Outstanding work

- A verified private recipient is required to configure the project's notification
  Budget. User input was requested through the private process; the address must not
  be placed in Git.
- Remote state and locking, a project Budget, fresh exact plan/cost review, live AZ
  capacity, independent expiry/teardown verification, and separate apply
  authorization remain open.
- Phases 3–12 still require real L4 execution and must not be marked complete based
  on static code or documentation.

## Acceptance

This ticket is accepted after documentation checks and PR review/CI pass, current
GitHub state is recorded, and no claim overstates the read-only evidence. It does not
authorize creating cloud resources.
