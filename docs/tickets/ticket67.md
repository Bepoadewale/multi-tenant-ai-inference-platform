# Ticket 67 — reconcile live PR and backlog status

## Objective

Make the durable implementation backlog distinguish current GitHub state from older
per-package notes. Record PR #66's latest status and keep the goal clear: finish
feasible non-GPU work and launch safeguards before the authorized L4 batch.

## Current state

- PR #66 current head `2b7d9eb` passed six jobs in run `46191880349` after the first
  attempt's local end-to-end job failed with a non-diagnostic exit. The single failed
  job was retried; the retry passed. PR #66 merged as `79d0750` at 2026-11-29 00:06
  UTC.
- One read-only CLI snapshot on 2026-11-28 found 37 open PRs, #30–#66. Every PR was
  non-draft and all displayed check runs were completed successfully. The snapshot
  does not show review approval, merge permission, or merged code.
- The guarded GPU plan wrapper runs strict preflight before Terraform initializes the
  remote backend. The latest quota is approved at 4.0 On-Demand G/VT vCPUs. The exact
  project state bucket and lock table are absent, so the remote-state plan is not
  ready; Budget controls and exact cost review are also open. Keep every guard intact.
- The exact-name AWS inventory recorded on 2026-11-28 found the planned shared S3
  state bucket, DynamoDB lock table, and Budget absent. The bootstrap preview has
  seven creates and an invalid placeholder email. It requires separately authorized
  bootstrap resources and a verified Budget recipient. Do not treat quota approval as
  authorization to create them.
- A separate workflow run `46093697237` appeared on the branch push for the
  manually-dispatched AWS OIDC workflow. GitHub reported zero jobs and no logs. The
  workflow file requires a manual dispatch and explicit inputs; no AWS step ran. The
  reason for the empty push event is unknown and does not affect the required PR CI.
- The untracked root `uv.lock` belongs to the user and remains untouched.
- The live open queue after PR #66 merged contains 18 PRs, #67–#84. PR #67 targets
  `main`; PRs #68–#84 remain stacked behind it. Earlier counts below are dated
  snapshots, not live status.
- PR #67's six PR-specific commits have been replayed onto current `origin/main`
  (`79d0750`). The rebase retained current-main goal and evidence entries and preserved
  the PR's ticket, index entry, and historical status evidence. Its new head has not
  yet been published or CI-validated.

## Research and design

- Use the PR list snapshot only as an observation at its capture time. Human review
  and merge authority remain separate facts.
- Keep detailed package notes for historical context, but direct readers to live GitHub
  for current PR heads, checks, reviews, and merge state.
- Keep Terraform preflight guards intact. Quota approval can enable a reviewed plan;
  it does not authorize an apply or GPU spend.
- The shared state/budget bootstrap remains an AWS mutation with its own review and
  authorization gate. Keep this distinct from the quota gate.
- Treat the zero-job workflow run as an unexplained failed run, not as a cloud failure
  or successful OIDC validation.

## Implementation tasks

- [x] Capture one CLI snapshot of all open PRs and their check states.
- [x] Record the final PR #66 check result and current PR count in the goal and status.
- [x] Label older package status notes as historical snapshots.
- [x] Remove stale “current head” claims from the goal's older PR references.
- [x] Record that approved quota does not bypass missing remote-state and Budget gates;
  the manually-dispatched AWS workflow did not run any job.
- [x] Record the absent shared-state/budget prerequisites and separate bootstrap
  authorization gate.
- [x] Preserve the historical pre-restack CI evidence and label it as such.
- [x] Add the ticket to the documentation index, evidence manifest, and journal.
- [x] Rebase PR #67's six specific commits onto current `main` after PR #66 merged.
- [ ] Publish the rebased PR #67 and pass its current required CI.
- [ ] Review the current PR diff and merge state; merge after required checks pass and no unresolved review feedback remains.

## Validation

Read-only command:

```bash
gh pr list --state open --limit 100 \
  --json number,isDraft,statusCheckRollup
```

The historical queries found 37 and 41 open PRs on 2026-11-28; they are snapshots.
The latest inventory after PR #66 merged found 18 open PRs, #67–#84. Query GitHub
again before acting. PR #66's final head passed all six jobs in run `46191880349`;
its local E2E retry passed after an initial non-diagnostic failure. PR #67's new head
requires fresh CI. No separate manual clean-room run was started.

## Security and financial considerations

No AWS command, credential, resource mutation, GPU operation, model download, or spend
was used for this ticket. The plan guard was reviewed but not bypassed. The bootstrap
preview is not apply-ready and no placeholder budget alert will be used. The $25 cap,
quota gate, exact-plan review, expiry safeguards, and explicit apply authorization
remain in force.

## Evidence and outstanding work

See the execution journal and evidence manifest for the GitHub snapshot, PR #66 merge,
and failed-then-passing CI retry. AWS quota is approved at 4.0 vCPUs and request
history is `CASE_CLOSED`; no L4 acceptance criterion has been met.
