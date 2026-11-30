# AWS state and cost refresh

**Captured:** 2026-11-30 22:04 UTC  
**Phase:** 2, 8, and 12  
**Type:** authenticated, read-only AWS CLI queries  
**Classification:** real AWS account metadata; sanitized summary

## What was checked

The configured AWS identity was compared with the expected project account without
recording the account identifier. The inventory used the project tag and exact
repository-owned names. No resource was created, changed, or deleted.

| Check | Observed result |
| --- | --- |
| On-Demand G/VT quota in `us-east-1` | 4.0 vCPUs applied; the prior 4-vCPU request is `CASE_CLOSED` |
| Project-tagged EC2 instances in active or stopped states in `us-east-1` | None returned by `DescribeInstances` |
| GPU Terraform state | The remote state object exists; parsing it in a pipe found zero managed resource instances and no outputs. Raw state was not saved or printed. |
| GPU expiry schedule group | No matching schedule group returned |
| Shared lock table | Present and `ACTIVE` |
| Shared S3 state bucket | Present |
| Account notification Budget | The project `$10` monthly notification Budget is present; it is account-wide and does not stop spending. |
| Project-tag inventory | Five records: one Budget, one DynamoDB table, one S3 bucket, and two EC2 instance ARNs |
| EC2 tag-index discrepancy | The two instance ARNs have project tags in Resource Groups Tagging API but are not returned by EC2 `DescribeInstances` or `DescribeTags`. Treat these as unresolved stale or inconsistent index records; do not count them as live hosts or claim all inventory checks agree. |

At 22:26 UTC, a follow-up queried `DescribeInstances` separately for each of the two
indexed instance ARNs, in the region encoded by the ARN. Both calls completed without
an AWS error and returned an empty instance list. The tag index still returned two
records. This confirms the mismatch was still present at the follow-up time; it does
not explain why the index retains those records, and no resource mutation was attempted.

## Cost Explorer result

The November month-to-date Cost Explorer result is marked `Estimated=true`.

At 23:02 UTC, a read-only repeat query for the same November date range and project tag
again reported `Estimated=true`, a total of `$0.942552`, and four service groups.
This confirms the value had not changed in that query, but it does not mean billing has
settled or that the tag captures all project costs.

At the same preflight, the account identity was matched internally against the expected
project account without printing the identifier. The project-named Budget is a `$10`
USD cost Budget with no cost filters, filter expression, or billing view. It has actual
cost notifications at 50%, 80%, and 100%; each has one email subscriber, and each
subscriber matched the owner-provided address without printing it. All three
notifications were in `ALARM` state. This confirms the configured recipients and
thresholds, but does not make the Budget a spending stop or prove delivery from this
particular read-only query. The address remains private.

- Whole-account estimate: about `$25.02`, including usage unrelated to this project.
- Project-tag filter: `$0.9426` estimated. The November 26–30 daily query showed this
  amount only on November 30 and zero for November 26–29.
- Project-tagged service groups on November 30: about `$0.9137` EC2 compute,
  `$0.0284` EC2-Other, less than `$0.0001` DynamoDB, and less than `$0.001` S3.
- The current project-tag result does not reconcile with the tracked `$4.84` L4
  compute-only runtime estimate. Cost Explorer is not settled billing, and the
  project-tag result must not be used as a complete project total.
- The `$10` account Budget reports about `$25.03` actual estimated spend and `$23.74`
  forecast. The account-wide amount includes unrelated services and does not change
  the project's separate `$25` spending ceiling.

Exact account service details and account identifiers are omitted from this public
evidence file. No invoice has settled for this usage period.

## Reproduction commands

Run from a trusted workstation with the existing AWS CLI profile. These commands only
read AWS state. Do not paste credential values into the shell or repository.

```bash
export AWS_PROFILE="ai-platform-pilot-key"
export AWS_SDK_LOAD_CONFIG=true
EXPECTED_AWS_ACCOUNT_ID="<your-expected-account-id>"
actual_account="$(aws sts get-caller-identity --query Account --output text)"
if [ "$actual_account" != "$EXPECTED_AWS_ACCOUNT_ID" ]; then
  echo "Unexpected AWS account; stop here."
  exit 1
fi
echo "Expected AWS account confirmed."
unset actual_account EXPECTED_AWS_ACCOUNT_ID
aws service-quotas get-service-quota \
  --service-code ec2 --quota-code L-DB2E81BA --region us-east-1
aws ec2 describe-instances --region us-east-1 \
  --filters Name=tag:project,Values=multi-tenant-ai-inference-platform \
    Name=instance-state-name,Values=pending,running,stopping,stopped
aws resourcegroupstaggingapi get-resources \
  --region us-east-1 --tag-filters \
  Key=project,Values=multi-tenant-ai-inference-platform
aws ce get-cost-and-usage \
  --time-period Start=2026-11-01,End=2026-12-01 \
  --granularity MONTHLY --metrics UnblendedCost
```

The reproduction uses the named local AWS profile; it does not contain credentials.
The identity comparison prints only a match message. These commands do not print a
session token, private endpoint, Terraform state, or saved plan. Cost Explorer returns
estimated data and should be checked again after billing settles.
