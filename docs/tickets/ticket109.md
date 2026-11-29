# Ticket 109 — Refresh GPU readiness and prepare DavDeploy handoff

## Objective

Reconcile the current AWS launch gates with read-only CLI evidence after PR #108 and
prepare an accurate handoff checklist for the owner's later DavDeploy deployment.
Do not create infrastructure or start GPU work.

## Starting state

- Current base: PR #108 merge `a2bf3113adf5919561756c6dad24c02eaf214014`.
- GitHub showed no open PRs.
- The last documented readiness check was older than the current repository status.

## Commands and results

Ran `scripts/gpu-ec2-preflight.sh` with the configured key-based AWS profile, expected
account, `us-east-1`, the reviewed Canonical Ubuntu 24.04 AMI, `g6.xlarge`, offered
zone `us-east-1c`, and a short future expiry. The script passed the account identity,
AMI owner/name/architecture/state, 4-vCPU quota, zone offering, and no-active-project-
instance checks. It stopped at `HeadBucket` with AWS `404 Not Found` for the exact
project Terraform state bucket.

Then independent read-only exact-name inventory calls found:

- State bucket: absent.
- DynamoDB lock table: absent.
- Project monthly cost Budget: absent.
- Budget subscribers: zero; no email values were printed.

These are exact-name checks; they do not claim that unrelated, untagged, or differently
named resources are absent. The failed preflight is the intended fail-closed result.

## Cost, security, and authorization

- No Terraform plan or mutation ran. No AWS resource, GPU instance, model artifact,
  container image, GPU hour, or spend was created.
- The $25 ceiling is not apply authorization.
- The owner has not supplied a private Budget recipient in this session. Keep any
  recipient outside Git and logs.
- Repository-managed Terraform remains gated on remote state/locking, a verified
  Budget recipient and Budget, current exact plan/cost review, expiry verification,
  and separate apply authorization.
- The owner directed the later product-to-GPU deployment to use DavDeploy. Do not
  start it until the owner-facing non-GPU handoff is complete.

## Validation and next step

This package is read-only evidence. PR #108 had all six required CI jobs pass; the
current repository worktree was clean at the merge. `make gpu-compose-config` passed;
`make gpu-docs-validate` passed for 60 Markdown files; and `git diff --check` passed.
`docs/gpu-lab/DAVDEPLOY_HANDOFF.md` records the Compose contract, host requirements,
security boundary, acceptance checks, and questions to verify with DavDeploy. It does
not claim a tested DavDeploy integration. Record this result in the goal, status,
backlog, journal, and evidence index. Identify which AWS gates apply to the chosen
deployment path. Do not bypass a gate or exceed the $25 ceiling.

## Acceptance status

The live CLI preflight and exact-name inventory were refreshed. Project AWS state and
Budget prerequisites remain absent. Phase 2 is incomplete; no GPU criterion is met.
