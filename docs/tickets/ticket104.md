# Ticket 104 — Pin GitHub Actions to Node.js 24 releases

## Objective

Remove Node.js 20 deprecation warnings from the repository workflows and pin the
replacement action sources to exact upstream commits.

## Finding and official-source check

PR #103 CI run `46266609652` passed all six jobs, but its annotations said
`actions/checkout@v4` and `actions/setup-python@v5` target Node.js 20 and are being
forced to Node.js 24 by GitHub-hosted runners.

GitHub's official release metadata and action manifests were checked on 2026-11-29:

- `actions/checkout` v7.0.1, commit `3d3c42e5aac5ba805825da76410c181273ba90b1`, declares `node24`.
- `actions/setup-python` v7.1.0, commit `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0`, declares `node24`.

The workflows pin the full commits and include the corresponding version labels in YAML
comments. Both `ci.yml` and the manually dispatched AWS pilot workflow are updated.

## Tasks

- [x] Check all workflow references to checkout and setup-python.
- [x] Verify upstream release metadata and `action.yml` runtime declarations.
- [x] Pin both actions to full upstream commit SHAs.
- [x] Record PR #103 merge and warning evidence in current docs.
- [ ] Run CI and confirm the deprecation warnings are gone.

## Validation and limits

Local Markdown-link validation and `git diff --check` are run before publication. GitHub
Actions is the authoritative runtime check. This change does not invoke the AWS OIDC
workflow, assume a cloud role, provision resources, or execute GPU workloads.
