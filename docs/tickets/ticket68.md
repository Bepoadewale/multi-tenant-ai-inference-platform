# Ticket 68 — record GPU automation and CI readiness

## Objective

Audit the existing command and workflow surface for deployment readiness. Mark the
automation source complete only where commands and safeguards exist, and keep real
AWS/host execution clearly separate.

## Current state

- Makefile targets exist for GPU preflight, Terraform validation/plan/apply, Ansible
  validation/configuration, Compose configuration/deployment, smoke, benchmark,
  evaluation, incident drills, evidence export, destroy, and cleanup verification.
- The normal CI workflow runs local Python, Terraform, Ansible, Compose, GPU config,
  supply-chain, and local E2E checks. It does not configure AWS credentials or perform
  paid AWS actions.
- The separate AWS workflow uses `workflow_dispatch` with explicit operation and
  confirmation inputs. It is not invoked by ordinary pull-request CI.
- The guarded host wrappers and fake-based tests are in PR #64; refreshed head
  `2e2e4dd` passed all six required jobs in run `46163910205`. No AWS host or GPU
  operation has been performed.
- PR #65 current head `37b3b30` passed all six jobs in run `46164362977`. Its earlier
  head `49076a5` contains the designated local CPU clean-room run documented in
  `docs/governance/VALIDATION.md`; this is not GPU/cloud reproduction evidence.
- PR #66 merged as `79d0750`; PR #67 head `691fb7f` passed six jobs in run
  `46206754173`, had no unresolved review threads, and merged as `b80e480`.
- PR #68's four PR-specific commits have been replayed onto current `origin/main`
  (`b80e480`). Its new head has not yet been published or CI-validated.
- The remote plan is blocked by absent shared state/locking and Budget controls, not
  quota. The $25 ceiling and separate apply authorization remain.

## Research and design

- Treat command presence, static checks, local test execution, and real EC2 execution
  as separate evidence levels.
- Do not mark Phase 11 fully executed just because the automation source exists.
- Keep normal PR CI free of AWS credentials and paid cloud steps. Reserve cloud work
  for an explicitly dispatched, guarded operation.

## Implementation tasks

- [x] Audit the Makefile command surface for the full planned lifecycle.
- [x] Audit normal CI and confirm it has no AWS credentials or paid operations.
- [x] Audit the separate AWS workflow and confirm it is manual-dispatch only with
  explicit destructive-operation confirmations.
- [x] Update the backlog and implementation status to mark automation source ready,
  with host/AWS execution still outstanding.
- [x] Add this ticket to the documentation index, goal, journal, and evidence manifest.
- [x] Rebase PR #68's four PR-specific commits onto current `main` after PR #67 merged.
- [ ] Publish rebased PR #68 and pass current required CI.
- [ ] Review the current PR diff and merge state; merge after required checks pass and no unresolved review feedback remains.

## Validation

Static source inspection checked Makefile targets, `.github/workflows/ci.yml`, and
`.github/workflows/aws-pilot-oidc.yml`. PR #64's recorded required CI and local fake
tests provide implementation evidence; this ticket does not rerun them. The current PR workflow must validate the rebased head; prior parent checks do not cover this change. The one designated integrated local CPU clean-room run is recorded in `docs/governance/VALIDATION.md`; no second manual clean-room run is planned.

## Security and financial considerations

No AWS call, credential use, resource mutation, model download, GPU execution, or spend
was required. Cloud execution remains separately guarded. The $25 ceiling is a hard
limit, not authority to bypass quota, bootstrap, plan review, or apply confirmation.

## Evidence and outstanding work

The source audit and CI workflow demonstrate automation readiness only. The selected local CPU clean-room record is `docs/governance/VALIDATION.md` (source `49076a5`, run `46114955314`). Terraform
apply, Ansible on Ubuntu, Docker GPU access, real inference, teardown, and independent
cleanup verification remain unexecuted. The quota is approved, but bootstrap and other
launch authorization gates remain open.
