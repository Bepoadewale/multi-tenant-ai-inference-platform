# Ticket 98 — Correct the DynamoDB cost lookup evidence

## Objective

Correct the cost report's statement that the latest AWS Price List query found no
DynamoDB products. Use exact usage-type filters to verify the On-Demand read and write
rates, explain the estimate, and retain the conservative request allowance.

## Research and commands

The authenticated AWS CLI was used only for read-only catalog and inventory requests.
The price query can be reproduced with:

```bash
AWS_PROFILE=ai-platform-pilot-key aws pricing get-products \
  --region us-east-1 \
  --service-code AmazonDynamoDB \
  --filters \
    Type=TERM_MATCH,Field=regionCode,Value=us-east-1 \
    Type=TERM_MATCH,Field=operation,Value=PayPerRequestThroughput \
    Type=TERM_MATCH,Field=usagetype,Value=ReadRequestUnits \
  --max-results 10 --output json

AWS_PROFILE=ai-platform-pilot-key aws pricing get-products \
  --region us-east-1 \
  --service-code AmazonDynamoDB \
  --filters \
    Type=TERM_MATCH,Field=regionCode,Value=us-east-1 \
    Type=TERM_MATCH,Field=operation,Value=PayPerRequestThroughput \
    Type=TERM_MATCH,Field=usagetype,Value=WriteRequestUnits \
  --max-results 10 --output json
```

At 2026-11-29 12:04 UTC, each query returned one On-Demand product from catalog
version `20261125150209`, published 2026-11-25. The terms are effective 2026-11-01:
`ReadRequestUnits` is `$0.125` per million units (SKU `4W4ZMC46EHE8XTTZ`), and
`WriteRequestUnits` is `$0.625` per million units (SKU `FGXVD96DKJMUASY3`).

For a simple upper-bound example of 1,000 read and 1,000 write units:

```text
1,000 × $0.125 / 1,000,000 + 1,000 × $0.625 / 1,000,000 = $0.00075
```

The existing `$0.01` allowance remains to cover uncertainty in item size and operation
count. The price lookup does not measure actual usage or produce settled billing.

## Current state and limits

PR #97 merged as `fbc0b34`; its six jobs passed in run `46259586889`. At 12:03 UTC,
read-only inventory confirmed the expected account identity without printing its number,
4.0 G/VT vCPUs, no active EC2 instance with the exact project tag, and absence of the
named state bucket, lock table, and Budget. Scoped exact-name/tag checks do not rule out
unrelated or differently named resources. No AWS mutation, Terraform operation, GPU
use, or project spend occurred.

The $25 ceiling remains. Before provisioning, refresh all catalog prices and regional
capacity, prepare and review an exact remote-state-backed plan, verify independent
expiry/cleanup controls, and obtain separate explicit apply authorization. The private
Budget recipient and live project Budget remain unverified.

## Validation and acceptance

- [x] Exact read and write products and rates are recorded with catalog version, date,
      effective date, unit, and SKU.
- [x] The prior no-match statement is corrected and the $0.01 reserve is explained.
- [x] Price evidence is labeled estimated, not measured usage or settled billing.
- [x] No resource mutation or GPU work was performed.
- [x] `make gpu-docs-validate` passed across 48 Markdown files; `git diff --check` passed.
- [x] A Decimal calculation verified read `$0.000125`, write `$0.000625`, total `$0.00075`.
- [x] PR #98 checks passed on its final head in run `46260773682`; it merged as
      `9fb9f4f` at 2026-11-29 12:15:44 UTC.
