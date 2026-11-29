# Ticket 100 — Refresh internet-egress cost and GiB conversion

## Objective

Match the AWS Price List product for US East internet egress, record the tier rates, and
correct the cost of the estimate's 1-GiB transfer reserve. Keep the ten-times-rate
conservative factor and the $25 ceiling.

## Research and reproducible command

The AWS Price List API is a read-only catalog. Query the actual internet-egress service
and source/destination rather than EC2 compute products:

```bash
AWS_PROFILE=ai-platform-pilot-key aws pricing get-products \
  --region us-east-1 \
  --service-code AWSDataTransfer \
  --filters \
    Type=TERM_MATCH,Field=productFamily,Value='Data Transfer' \
    Type=TERM_MATCH,Field=fromRegionCode,Value=us-east-1 \
    Type=TERM_MATCH,Field=toLocation,Value=External \
    Type=TERM_MATCH,Field=transferType,Value='AWS Outbound' \
  --max-results 10 --output json
```

The query returned one product: SKU `HQEH3ZWJVT46JHRG`, catalog version
`20261119105841`, published 2026-11-19 10:58:41 UTC and effective 2026-11-01. It prices
the first 10 TB/month beyond the global free tier at `$0.09/GB`; subsequent ranges are
`$0.085`, `$0.07`, and `$0.05/GB`. The estimate does not rely on free-tier availability
because account-wide usage is unknown.

## Calculation correction

The existing estimate reserves 10 times the first-tier price, or `$0.90/GB`, for 1 GiB
of internet egress. AWS Price List units are decimal GB, so use `1 GiB = 1.073741824 GB`:

```text
Egress reserve = 1.073741824 GB × $0.90/GB = $0.9663676416
New pre-tax subtotal = $10.81546164 - $0.90 + $0.9663676416 = $10.8818292816
Tax placeholder = $10.8818292816 × 25% = $2.7204573204
Envelope = $10.8818292816 + $2.7204573204 + $5 = $18.6022866020
Headroom = $25 - $18.6022866020 = $6.3977133980
```

This raises the rounded planning envelope from `$18.52` to `$18.60`. It remains an
estimate, not an exact Terraform plan, settled bill, or spend authorization.

## Current project state

PR #99 merged as `5abaad1` at 2026-11-29 12:28:34 UTC after all six jobs passed in
run `46261891889`. The last read-only inventory at 12:03 UTC confirmed 4.0 On-Demand
G/VT vCPUs and no active exact-tag EC2 instance, named project state bucket, lock table,
or Budget. No AWS mutation, GPU use, or spend occurred.

The project Budget/recipient and remote Terraform state remain absent. Scheduler pricing,
account-level tax and free-transfer usage, live capacity, exact saved plan, independent
expiry/cleanup, and separate explicit apply authorization remain required. The `$25`
ceiling remains.

## Validation and acceptance

- [x] The exact AWSDataTransfer service product, SKU, catalog version, date, and rate are
      documented.
- [x] The 1-GiB decimal conversion and updated cost envelope are calculated.
- [x] No account free-transfer balance or settled spend is claimed.
- [x] No AWS mutation, Terraform action, or GPU operation occurred.
- [x] Decimal arithmetic passed; `make gpu-docs-validate` passed across 50 Markdown
      files and `git diff --check` passed.
- [ ] PR #100 checks pass and the PR merges.

## Merge outcome

PR #100 merged as `b55afad` at 2026-11-29 12:44:35 UTC. All six required checks passed in run `46263304085`; its source branch was deleted. PR #101 records this outcome and the Scheduler price-catalog discovery limit.
