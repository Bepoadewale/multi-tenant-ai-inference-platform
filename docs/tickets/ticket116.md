# Ticket 116: Reconcile PR #115 and correct current gateway documentation

## Objective

Keep the persistent status records current after PR #115 and correct statements that
describe the original gateway audit findings as if they remain true today.

## Findings

The initial audit accurately recorded the state at revision `c8f02ed`, but the goal's
current baseline section still said the gateway estimated vLLM token use from words,
counted stream chunks as tokens, used a fixed time-to-first-token value, and lacked
failure outcomes. Later source changes address those points: vLLM tokenizer preflight
and context checks, backend usage reconciliation, stream timing/outcomes, and PR #114
finish-reason propagation. The non-vLLM CPU/mock word-count estimate remains a
deliberate fallback and is not tokenizer-accurate.

## Read-only AWS refresh

At 2026-11-29 16:57 UTC, the AWS CLI identity matched the expected project account
without printing its identifier. The On-Demand G/VT quota was 4.0 vCPUs, and AWS listed
`g6.xlarge` in five `us-east-1` availability zones. The exact-tag active project GPU
instance count was zero. Exact-name counts for the project state bucket, lock table, and
Budget were also zero, so the Budget recipient could not be checked. These scoped
queries do not reserve capacity or rule out untagged or differently named resources.

## Changes

- [x] Confirm source behavior in gateway, limiter, and backend modules.
- [x] Keep the original audit snapshot intact and label it historical.
- [x] Add a dated current gateway contract and link it to tickets #33, #35, and #114.
- [x] Reconcile PR #115 merge state and update the project goal/status/backlog records.
- [x] Validate documentation locally; publish this focused PR and merge after required checks.

## Validation and limits

`make gpu-docs-validate` passed for 67 Markdown files and `git diff --check` passed.
PR [#116](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/116) merged as `148bd7c` at 2026-11-29 17:07:43 UTC. All six required checks passed in run `46287234169`, including local end-to-end, and automated review found no issues. GitHub confirmed merge before the local and remote source branches were removed. Existing gateway evidence is local tests and CI only; no live vLLM or L4 behavior is claimed. AWS queries were read-only. No resource mutations, GPU usage, or spending occurred.

## Security and cost

This change contains no secret or private customer data and creates no cloud cost. The
$25 ceiling, missing Budget recipient, and separate apply authorization remain unchanged.

## Acceptance

Accepted: the status and current gateway explanation are linked from `docs/README.md`; the documentation validator, all six PR checks, and automated review passed; PR #116 merged. This does not clear AWS launch gates or prove GPU behavior.
