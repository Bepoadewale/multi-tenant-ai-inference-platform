# Ticket 104 — Pin GitHub Actions to Node.js 24 releases

## Objective

Remove Node.js 20 deprecation warnings from the repository workflows and pin the
replacement action sources to exact upstream commits.

## Finding and official-source check

PR #103 CI run `46266609652` passed all six jobs, but its annotations said
`actions/checkout@v4` and `actions/setup-python@v5` target Node.js 20 and are being
forced to Node.js 24 by GitHub-hosted runners.

GitHub's official release metadata and action manifests were checked on 2026-11-29.
The workflow now pins these actions to full commit SHAs and labels each release in YAML:

| Action | Release | Commit SHA | Declared runtime |
| --- | --- | --- | --- |
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` | Node.js 24 |
| `actions/setup-python` | v7.1.0 | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | Node.js 24 |
| `hashicorp/setup-terraform` | v4.0.1 | `dfe3c3f87815947d99a8997f908cb6525fc44e9e` | Node.js 24 |
| `azure/setup-helm` | v5.1.0 | `2f5e7bc67f1f9972ab16657bb795f36d8f04de0e` | Node.js 24 |
| `aws-actions/configure-aws-credentials` | v6.3.1 | `45666896f5d8e0f10ae255413f3a4cdd03bdc8f5` | Node.js 24 |
| `anchore/sbom-action` | v0 snapshot | `e22c389904149dbc22b58101806040fa8d37a610` | Node.js 24 |

Both `ci.yml` and the manually dispatched AWS pilot workflow are updated. The AWS OIDC
workflow is not run by these pull-request checks.

## Tasks

- [x] Check all workflow references to checkout and setup-python.
- [x] Verify upstream release metadata and `action.yml` runtime declarations.
- [x] Pin all workflow actions to full upstream commit SHAs.
- [x] Record PR #103 merge and warning evidence in current docs.
- [x] Run CI and confirm the deprecation warnings are gone.

## Validation and limits

The first updated CI run removed the checkout/Python warnings but exposed the same
Node.js 20 warning on the older Terraform and Helm setup actions. Those were upgraded,
and the AWS credentials and SBOM actions were also pinned to verified Node.js 24 commits.
The final run `46268454308` passed all six jobs and reported zero annotations, closing
the warning check. PR #104 merged as `21c8b2a` at 13:52:12 UTC.

Local Markdown-link validation and `git diff --check` are run before publication. GitHub
Actions is the authoritative runtime check. This change does not invoke the AWS OIDC
workflow, assume a cloud role, provision resources, or execute GPU workloads.
