# Ticket 99 — Correct S3 request pricing evidence

## Objective

Use exact AWS Price List API filters to distinguish S3 Standard storage prices from
S3 API request prices. Correct the cost report's stale no-match statement and incorrect
SKU attribution without changing the overall conservative request allowance.

## Research and commands

The AWS Price List API is a public catalog. These commands are read-only and do not
create or change AWS resources:

```bash
AWS_PROFILE=ai-platform-pilot-key aws pricing get-products \
  --region us-east-1 \
  --service-code AmazonS3 \
  --filters \
    Type=TERM_MATCH,Field=productFamily,Value='API Request' \
    Type=TERM_MATCH,Field=location,Value='US East (N. Virginia)' \
    Type=TERM_MATCH,Field=usagetype,Value=Requests-Tier1 \
  --max-results 10 --output json

AWS_PROFILE=ai-platform-pilot-key aws pricing get-products \
  --region us-east-1 \
  --service-code AmazonS3 \
  --filters \
    Type=TERM_MATCH,Field=productFamily,Value='API Request' \
    Type=TERM_MATCH,Field=location,Value='US East (N. Virginia)' \
    Type=TERM_MATCH,Field=usagetype,Value=Requests-Tier2 \
  --max-results 10 --output json
```

The catalog version was `20261127223327`, published 2026-11-27 22:33:27 UTC; both
terms are effective 2026-11-01. Tier 1 `PUT/COPY/POST/LIST` request units cost `$0.005`
per 1,000 (SKU `E9YHNFENF4XQBZR6`). Tier 2 `GET` and other request units cost `$0.004`
per 10,000 (SKU `ZWQ6Q48CRJXX4FXE`). One thousand of each costs `$0.0054`:

```text
1,000 / 1,000 × $0.005 + 1,000 / 10,000 × $0.004 = $0.0054
```

The cost report keeps its `$0.01` request allowance. This is a pricing example, not
measured request volume or a settled AWS bill. Versioned S3 state may retain prior
objects, so the final plan and teardown must account for actual versions and requests.

## Current project state

PR #98 merged as `9fb9f4f` at 2026-11-29 12:15:44 UTC after all six jobs passed in
run `46260773682`. The most recent read-only AWS resource inventory at 12:03 UTC found
no active EC2 instance with the exact project tag, named state-bucket prefix, lock
table, or project Budget; it confirmed 4.0 On-Demand G/VT vCPUs. No AWS mutation, GPU
use, or project spend occurred.

Data-transfer rate/aggregation and current Scheduler cost remain unresolved. The live
project Budget and remote Terraform state remain absent; the private alert recipient,
exact cost-reviewed plan, independently verified expiry/cleanup, and separate apply
authorization are still required before paid work. The $25 ceiling is unchanged.

## Validation and acceptance

- [x] S3 Standard request products, catalog version, effective date, rates, and SKUs
      were returned by exact read-only Price List API queries.
- [x] The cost report separates storage and request SKUs and recalculates the allowance.
- [x] The `$0.01` allowance is retained and actual/settled cost is not claimed.
- [x] No AWS resource mutation, Terraform action, or GPU operation occurred.
- [x] `make gpu-docs-validate` passed across 49 Markdown files; `git diff --check` passed.
- [x] PR #99 passed all six checks in run `46261891889` and merged as `5abaad1` at
      2026-11-29 12:28:34 UTC.
