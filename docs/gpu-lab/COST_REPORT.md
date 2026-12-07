# GPU Lab Cost Report — Preliminary Estimate

**Latest runtime update (2026-12-01 21:37 UTC):** extrapolating the 20:50 checkpoint (24.87 cumulative hours) gives approximately 25.65/30 GPU hours, with 4.35 hours remaining. Compute-only arithmetic at `$0.8048/hour` is about `$20.65`; this is an estimate, not settled billing. The first bounded retry attempt lasted about 39 seconds and its independent recovery check about one second; no instance, expiry, or Terraform changes occurred. The `$40` cap, 30-hour ceiling, and 2026-12-02 01:58 UTC expiry remain binding.

**Latest runtime update (2026-12-01 20:50 UTC):** the 20:04 checkpoint of 24.10 GPU hours extrapolates to approximately 24.87 hours at 20:50, or 5.13 hours below the 30-hour ceiling. At $0.8048 per instance-hour, compute-only arithmetic is about $20.02; this is not settled billing. The 2026-12-02 01:58 UTC instance expiry, $40 spending cap, and 30-hour runtime ceiling remain binding. The bounded memory/cache drills did not change infrastructure or extend the instance lifetime.

**Historical runtime update (2026-12-01 20:27 UTC):** the same single `g6.xlarge` is
still running in `us-east-1b`; the expiry remains `2026-12-02T01:58:00Z`. The latest
tracked value was 24.10 cumulative L4 hours at 20:04 UTC. Extrapolating to 20:27 gives
approximately 24.48/30 hours and 5.52 hours remaining; the actual candidate startup
used about 12 seconds, plus bounded smoke and verification. Compute-only arithmetic
extrapolates to about `$19.71` at `$0.8048/hour`. These are estimates, not settled
billing or complete project cost. The `$40` cap and 30-hour runtime ceiling remain
binding; no infrastructure or expiry mutation occurred for this drill.

**Latest runtime snapshot (2026-12-01 20:04 UTC):** the same `g6.xlarge` remains in `us-east-1b`; the host completed a planned guest reboot and the EC2 expiry tag, enabled EventBridge Scheduler, and active guest `gpu-lab-expiry.timer` still agree at `2026-12-02T01:58:00Z`. From its 01:58:47 UTC launch plus prior tracked lifecycles, cumulative L4 use is approximately 24.10 hours, leaving 5.90 hours before the 30-hour limit. Compute-only arithmetic is about `$19.40` at `$0.8048/hour`; this is not settled billing. No resource replacement, Terraform change, or expiry extension occurred for the reboot.

**Latest runtime snapshot (2026-12-01 19:43 UTC):** the same `g6.xlarge` remains running in `us-east-1b`. EC2 describes it as requiring IMDSv2, with the `expires_at` tag at `2026-12-02T01:58:00Z`; the enabled EventBridge Scheduler uses that exact time and targets the same instance with no flexible window. Since launch at 01:58:47 UTC, this instance has run about 17h45m. Adding the earlier tracked L4 lifecycles gives approximately 23.76 cumulative GPU hours, leaving about 6.24 hours under the 30-hour ceiling. Compute-only arithmetic at `$0.8048/hour` is about `$19.12`; it is not settled billing. The `$40` cap and 30-hour ceiling remain binding, and automatic expiry remains enabled.

**Latest runtime snapshot (2026-12-01 17:56 UTC):** one `g6.xlarge` remained running in `us-east-1b`; read-only checks confirmed the EC2 expiry tag and enabled Scheduler deadline at 2026-12-02 01:58 UTC, with SSM Online and IMDSv2 required. From the launch at 01:58:47 UTC and earlier tracked lifecycles, cumulative L4 use was approximately 21.98 hours; compute-only arithmetic is about `$17.69` at `$0.8048/hour`. The 30-hour model remains `$37.09` under the `$40` ceiling; 40 hours is `$47.36` and exceeds it. This is not settled billing. No infrastructure resource or expiry changed during the gateway drill.

**Latest runtime and cost snapshot (2026-12-01 17:08 UTC):** one `g6.xlarge` remains running in `us-east-1b`; the expiry-only renewal is verified at 2026-12-02 01:58 UTC in the EC2 tag, Scheduler, and guest timer. Tracked cumulative runtime at 17:08:48 is 21.1775 hours and compute-only arithmetic is `$17.04`. Using `$0.8048/hour` EC2, `$0.005/hour` public IPv4, gp3 at `$0.08/GB-month`, existing fixed support-resource assumptions, 25% tax reserve, and `$5` general contingency, 30 hours estimates `$37.09`; 40 hours estimates `$47.36`, above the `$40` ceiling. The AWS Budget guard passed, but Budgets are alert-only. Cost Explorer has no settled December project-tag amount; this is not actual billed cost. Do not exceed 30 cumulative L4 hours or the `$40` ceiling. See ticket #176 and the sanitized renewal evidence.

**Prior runtime snapshot (2026-12-01 16:09 UTC; superseded by the 17:08 renewal above):** one `g6.xlarge` was running in `us-east-1b` with a 19:40 UTC expiry. Tracked cumulative L4 runtime was approximately 20.18 hours and compute-only arithmetic approximately `$16.24`. The project-tag Cost Explorer query returned no December row. This is a historical estimate, not settled billing.

**Historical owner direction and renewal (2026-12-01 10:18 UTC):** the earlier rough linear 40-hour projection of `$49.45` is superseded by the corrected fixed-versus-variable model of `$47.36`; both exceed the current `$40` ceiling. The dated expiry and runtime values in this paragraph describe the earlier state only. See the current 17:08 snapshot above.
**Runtime update (2026-12-01 11:19 UTC):** the single active L4 continues running in `us-east-1b`; the verified Scheduler and guest timer remain at 19:40 UTC. Tracked cumulative L4 runtime is approximately 15h21m and compute-only arithmetic approximately `$12.35` at `$0.8048/hour`. Continuous use through the current deadline still projects about 23h42m cumulative runtime. No Terraform or expiry mutation was made for the quota test. The owner-approved cap remains `$40` and the planning ceiling remains 30 cumulative hours; the 40-hour model of about `$49.45` is not authorized under that cap. Billing has not settled.

**Runtime update (2026-12-01 11:39 UTC):** read-only reconciliation still found one running `g6.xlarge` in `us-east-1b`, SSM Online, and the same 19:40 UTC expiry. From the recorded launch at 01:58:47 UTC plus prior tracked L4 lifecycles, cumulative runtime is approximately 15h41m43s; compute-only arithmetic is approximately `$12.63` at `$0.8048/hour`. These are estimates, not settled project billing. The `$40` total cap and 30-hour/$37.09 all-in planning limit remain in force; the 40-hour estimate of approximately `$49.45` is above that cap. No expiry or infrastructure change was made.
**Pricing research date:** EC2 on-demand rate rechecked 2026-12-01; public IPv4, gp3, S3, DynamoDB, internet egress, and Scheduler assumptions were last checked 2026-11-30. Refresh all other inputs before later paid batches.
**Current owner-approved total cap:** USD $40 (raised from $25 on 2026-12-01).
**Original ceiling:** USD $25; retained below as historical planning evidence.
**Current project-attributed spend:** unavailable from settled billing data. The latest tracked GPU compute-only estimate is about `$19.12`; it is only one part of project charges and is not a settled invoice. The latest available project-tag Cost Explorer result (`$0.942552`, estimated) predates this additional GPU runtime; the later query returned no December project-tag row. Neither result establishes total project spend. Do not treat the missing row as zero or complete attribution. Account-wide estimated service details remain private and include unrelated resources.

## Measured benchmark compute allocation

The sanitized direct-vLLM summary contains 33 included runs, 3,300 successful
requests, 5,318,100 prompt tokens, 345,600 generated tokens, and 3,157.599 seconds
of recorded run duration. At `$0.8048/hour`, the recorded benchmark windows use an
estimated `$0.7059` of instance compute:

```text
benchmark compute = (3,157.599 / 3,600 hours) × $0.8048/hour = $0.7059
input cost per 1M tokens = $0.7059 × 1,000,000 / 5,318,100 = $0.133
output cost per 1M tokens = $0.7059 × 1,000,000 / 345,600 = $2.043
all-token cost per 1M = $0.7059 × 1,000,000 / 5,663,700 = $0.125
cost per successful request = $0.7059 / 3,300 = $0.000214
```

This allocation covers recorded benchmark run time only. It excludes setup, idle
time, warm-ups outside the recorded durations, other inference/evaluation, public
IPv4, storage, shared Terraform state/locking/Budget, tax, adjustments, and failed or
rejected requests. It is not billed cost. A separate conservative view allocates the entire tracked project L4 compute estimate
of `$4.84` to the 345,600 generated tokens, or about `$14.00 per million output
tokens`; this intentionally charges unrelated CUDA work, setup, incidents, and other
experiments to this benchmark. The calculation is illustrative and not marginal
inference cost. See the
[benchmark report](BENCHMARK_REPORT.md) and retained
[`direct-vllm-summary.json`](benchmark-results/direct-vllm-summary.json).

## Historical AWS billing snapshots

The entries below are retained as an audit trail. Their point-in-time statements about
an empty GPU root, absent instance, or earlier runtime are not the current state. The
latest inventory and cost reconciliation is summarized above and in the persistent
[goal document](../goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md).

### Snapshot at 2026-11-30 22:04 UTC (historical)

### Read-only refresh at 2026-11-30 22:04 UTC

The authenticated AWS identity matched the configured project account; the 4-vCPU
On-Demand G/VT quota is applied and its request history is `CASE_CLOSED`. A direct EC2
query found no project-tagged instance in a billable or stopped state in `us-east-1`.
The remote GPU-root state object exists, but its parsed state contains zero managed
resource instances and no outputs. The GPU expiry schedule group is absent. The shared
state bucket, active lock table, and `$10` account-wide notification Budget are retained
for the repository's Terraform state and alerts; they are not hard spending controls.

The Tagging API returns five resources for the project tag in `us-east-1`: the Budget,
the state bucket, the lock table, and two EC2 instance ARNs. EC2 `DescribeInstances`
and `DescribeTags` return no record for those two instance ARNs. Because the APIs
disagree, this report does not count those tag-index entries as active infrastructure
or claim every cleanup check is reconciled. The GPU Terraform state itself is empty.

Cost Explorer's current November month-to-date result is marked `Estimated=true`. The
whole-account result is about `$25.02` and contains unrelated usage; the exact service
breakdown remains private. Filtering by the project tag returns `$0.9426`, also
estimated, and only appears on November 30 in the November 26–30 daily query. Its
service groups are EC2 compute (`$0.9137`), EC2-Other (`$0.0284`), DynamoDB (less than
`$0.0001`), and S3 (less than `$0.001`). This is inconsistent with the tracked `$4.84`
compute-only estimate, so the project-tag amount cannot establish cumulative project
spend or compliance with the then-current `$25` ceiling. Do not present account-wide spend as project
spend, and do not treat Cost Explorer's estimated values as a settled bill.

The `$10` account-wide notification Budget currently reports actual estimated spend of
about `$25.03` and a forecast near `$23.74`; its threshold alerts do not stop resources.
These account-level numbers include unrelated services and do not change the project's
separate ceiling. This November snapshot predates the owner's 2026-12-01 increase to
`$40` and the active GPU session; use the dated owner update at the top of this report
for current limits and status.

On 2026-11-30, AWS Cost Explorer returned a non-zero November month-to-date total for
the whole account and marked the period `Estimated=true`. Its service grouping includes
charges outside this project and cannot prove which repository or deployment caused
them. At the time of the first query, the `project` and `cost_scope` cost-allocation
tags were inactive; they were activated on 2026-11-30 through the AWS CLI. Cost Explorer
may need time to show those tags, so the earlier tag-filter query with no rows is not
evidence that project usage costs zero. The exact account total and service breakdown
are kept in a private local note and are not committed because this repository is
public. The project GPU instance inventory was empty at the same check. The seven
bootstrap resources were created that day, and their small usage may not yet be visible
in Cost Explorer.

A later November query on 2026-11-30 still returned no project-tagged rows, despite an
earlier attempt to activate the `project` and `cost_scope` cost-allocation tags. AWS's
tag inventory query also returned no tag values for this billing period. Cost Explorer
remains estimated. The latest account-wide total and service details are kept in an
ignored private local file; they are not project attribution and are not copied into
this public report. The account-wide `$10` notification Budget has crossed its actual
cost thresholds. At the time of that query, a second GPU environment had been created
in `us-east-1a` and was running under its expiry schedule; it was terminated at
16:19:44 UTC on 2026-11-30. The empty project-tag result cannot establish zero spend or
a settled project total.

An earlier project-tag Cost Explorer query on 2026-11-30 returned an estimated `$0`
total and no service groups for the project tag. This was a reporting result, not proof
that the GPU lab incurred no cost. A later authenticated query captured at 22:04 UTC
returned `$0.9426` estimated for the project tag. This remains below the tracked
`$4.84` compute-only arithmetic; same-day billing data may be delayed and the project
tag result is not complete attribution. See the [sanitized AWS state and cost
evidence](evidence/cost/2026-11-30-aws-state-and-cost-refresh.md).

The first GPU instance lifecycle ran for 1 hour, 14 minutes, 58 seconds (about 1.2494
hours). At `$0.8048/hour`, compute is about `$1.01`; in-use public IPv4 adds about
`$0.006`, and 100-GiB gp3 storage adds about `$0.014` for this duration. The resulting
runtime-based estimate is roughly `$1.03`, before shared bootstrap usage, tax, billing
adjustments, and rounding. This is an estimate, not a Cost Explorer project line item
or a settled invoice. The approved 10-hour plan envelope at that time was about `$16.55`; the older
12-hour estimate of `$18.60` is retained only in dated historical records. The current
20-hour estimate is shown below and is not actual spend. Do not claim cumulative project spend is below the current `$40` ceiling until billing
attribution or a defensible private reconciliation of project resources is available.

The configured `$10/month` Budget is an **account-wide notification**, not a project
cost filter or hard stop. AWS delivered notifications for its 50%, 80%, and 100% actual
cost thresholds because account month-to-date costs had already crossed them. This
confirms delivery to the configured email subscriber; it does not cap charges or tell
us the GPU project's actual spend. Keep project spend within the current `$40` ceiling using
the live instance type, runtime, storage, network, and service usage checks below.

A 23:02 UTC read-only Budget query confirmed no cost filters or billing view, three
actual-cost thresholds (50%, 80%, and 100%), and one owner-matching email subscriber
for each. All were in `ALARM` state. The email address is excluded from this public
report. This verifies configuration, not a hard spending limit.

## Read-only plan scope check

On 2026-11-26 at 23:41 UTC, AWS-backed preview plans were generated from local copies
with their S3 backend blocks removed. The bootstrap preview proposed **7 creates**:
the repository budget, DynamoDB lock table, S3 bucket, and S3 ownership, public-access,
encryption, and versioning controls. Its alert address was the non-routable
`example.invalid` placeholder, so it is not an apply-ready budget configuration.
The GPU preview proposed **14 creates** in `us-east-1c`, including exactly one
`g6.xlarge`, one 100 GiB encrypted gp3 root disk, VPC/subnet/routing/security, IAM, and
the two expiry controls. The resolved Canonical Ubuntu 24.04 image was
`ami-0a951420c495183dc`.

Together these older previews show 21 proposed resource creates, but they are not
remote-state plans and are not suitable for apply. On 2026-11-30, the separately
reviewed seven-resource bootstrap plan was applied, its encrypted/versioned S3 state
was migrated, and its lock table and notification Budget were independently verified;
see tickets #130–#134. A new GPU-root plan against that remote backend was generated on
2026-11-30 after current CI and read-only preflight passed. Its validator confirms 14
creates, zero updates, and zero deletes: one `g6.xlarge`, the isolated network, scoped
IAM, and two expiry controls. It is tied to the pinned Ubuntu AMI, `us-east-1c`, and
`2026-11-30T17:30:00Z`. The plan binary and logs remain ignored under `.local/`; the
digest is in `VALIDATION.md`. This plan is not yet applied and must not be used after
its expiry or if a fresh preflight changes any reviewed assumption.

## What this estimate covers

This estimate models one `g6.xlarge` in `us-east-1` for no more than 20 cumulative
hours, one temporary public IPv4 address, one encrypted 100 GiB `gp3` volume, one
project Terraform state bucket retained for the project, one pay-per-request lock
table, one expiry schedule invocation, and 1 GiB of
internet data transfer out. It does not include any EKS, database, cache, NAT
Gateway, load balancer, managed monitoring, or external deployment-service resources.

The GPU Compose profile keeps vLLM model cache, Redis data, MLflow's temporary
SQLite/artifact volume, and the shared gateway release-plan SQLite volume on the
instance's existing encrypted root disk. These named Docker volumes add no AWS
service or EBS volume, but their files consume part of the 100-GiB disk allowance;
monitor free space and export evidence before termination.

The VPC, subnet, route table, internet gateway, and security group have no hourly
charge by themselves. Systems Manager Session Manager has no additional connection
charge, but its interface endpoints do; the current design avoids both NAT and SSM
interface endpoints by using outbound internet connectivity from an instance with
no inbound service rules. One public IPv4 address is billed while allocated.

## Estimate table

| Resource / assumption | Formula | Planning amount |
| --- | --- | ---: |
| Linux shared `g6.xlarge`, 20 hours | 20 × $0.8048/hour (AWS Price List API lookup, 2026-11-30) | $16.0960 |
| In-use public IPv4, 20 hours | 20 × $0.005/hour (AWS Price List API lookup, 2026-11-30) | $0.1000 |
| 100 GiB `gp3`, 20 hours | $0.08/GB-month × 107.3742 GB × 20/(24×30), converting 100 GiB to decimal GB | $0.2386 |
| State bucket and versions, up to 1 GiB-month | $0.023/GB-month × 1.0737 GB for 1 GiB; first S3 Standard tier | $0.0247 |
| S3 state/lock requests | Up to 1,000 write/list requests at $0.005/1,000; GET allowance | $0.0100 |
| DynamoDB lock requests | Small allowance for GPU-root lock requests against the planned pay-per-request project table | $0.0100 |
| EventBridge Scheduler expiry | Reserve one invocation even if account free tier applies | $0.0100 |
| AWS Budgets notification | Alert-only monthly cost budget with no action | $0.0000 |
| Internet data transfer out | 1 GiB × 1.073741824 decimal GB/GiB × $0.90/GB (10× the $0.09/GB first-tier rate) | $0.9664 |
| **Estimated pre-tax subtotal** | Sum of listed items before display rounding | **$17.4557** |
| Tax contingency | 25% of full-precision subtotal; conservative placeholder, not a tax determination | $4.3639 |
| General contingency | Fixed reserve for price changes and small unmodeled usage | $5.0000 |
| **Planning envelope** | Full-precision subtotal + tax + general reserve | **$26.8196** |
| **Headroom under $25** | $25 − envelope | **−$1.8196 (over ceiling)** |

The table above remains the historical 20-hour model. On 2026-12-01 the owner raised
the cap to `$40` and directed longer runtime. Extending the same model linearly to 30
cumulative L4 hours gives an estimated `$37.0912` total and `$2.9088` remaining
headroom. The estimate assumes the same rate, 1 GiB transfer allowance, 25% tax
reserve, and `$5` general reserve; it is not an AWS quote or settled charge. The
30-hour ceiling is a planning maximum, not a reason to consume the full amount. Stop
earlier if cost attribution becomes uncertain, and refresh the plan and prices before
every Terraform expiry renewal.

The exact storage and transfer quantities used before rounding are 107.3741824 decimal
GB for 100 GiB and 1.073741824 decimal GB for 1 GiB. The transfer reserve applies
10 × `$0.09/GB` to that decimal quantity, or `$0.9663676416`. Applying those values
gives a pre-tax subtotal of `$17.4556729978`, a 25% tax reserve of `$4.3639182494`, a
total 20-hour envelope of `$26.8195912472` including the `$5` general reserve, and an
overage of `$1.8195912472` above the `$25` ceiling. For the superseded ten-hour-batch
case, the same formulas give an estimated `$22.7218` total and `$2.2782` headroom. The
table rounds individual values to four decimal places; totals use full precision.

### Revised remaining-work planning case

The prior runbook assigned ten more instance-hours after the three additional GPU
incident scenarios were added. The revised planning table reserves one extra hour for
those three drills, for eleven more instance-hours. Using the same inputs as the table
above and the tracked 6h 00m 38s already used:

```text
cumulative_runtime = 6 + 38/3600 + 11 = 17.0105556 hours
variable hourly cost = $0.8048 EC2 + $0.005 public IPv4
                      + ($0.08 × 107.3741824 / (24 × 30)) gp3
pre_tax = cumulative_runtime × variable hourly cost
          + $0.0247 S3 + $0.01 S3 requests + $0.01 DynamoDB
          + $0.01 Scheduler + $0.9663676416 transfer reserve
estimated_total = (pre_tax × 1.25) + $5 general reserve
                = $23.7489
modeled_headroom = $25 − $23.7489 = $1.2511
```

This is a cost scenario, not proof that the work fits in eleven hours or a Terraform
plan estimate. The one-hour allowance for the three new drills has not been validated
on a GPU. The exact resource plan, current price inputs, possible taxes, billing
visibility, and work duration must all be reviewed before apply. Stop if the cost
envelope or runtime plan changes; do not use the modeled headroom as a reason to
continue when observed spending is uncertain.

## Pricing sources and limitations

The 2026-11-30 refresh matched the instance, public IPv4, gp3, S3 storage and request,
DynamoDB read/write, and US East internet-egress catalog rows below. AWS Price List
service discovery still did not return a distinct Scheduler service definition; a
command-line retrieval of AWS’s official EventBridge pricing page again confirmed the
Scheduler rate and Free Tier below. The account-wide Scheduler and data-transfer Free
Tier usage are unknown. These remain planning assumptions, not a settled bill; refresh
all prices and review usage against the exact plan before a billable apply.

- On 2026-11-30, read-only AWS Price List API queries for `us-east-1` returned
  `$0.8048/Hrs` for the `g6.xlarge` `BoxUsage` On-Demand term (Linux, no preinstalled
  software, shared tenancy, US East (N. Virginia)); the term's effective date is
  `2026-11-01T00:00:00Z` (SKU `TPKUC6XYSUQ3VFK2`). The same query returned separate unused-capacity-reservation
  terms, which are not the instance run-rate used here. The API reports one GPU and
  24 GB GPU memory. This catalog record is not a capacity guarantee or settled bill.
  Refresh it with the same filters before every billable plan; the
  [EC2 On-Demand pricing page](https://aws.amazon.com/ec2/pricing/on-demand/)
  explains the pricing model but does not promise this instance rate.
- The AWS Price List API returned service `AWSDataTransfer`, SKU
  `HQEH3ZWJVT46JHRG`, published 2026-11-19 10:58:41 UTC and effective 2026-11-01, for
  US East (N. Virginia) outbound internet transfer. The first 10 TB/month beyond the
  global free tier costs `$0.09/GB`; the next 40 TB costs `$0.085/GB`, the next 100 TB
  `$0.07/GB`, and usage above 150 TB `$0.05/GB`. The plan uses only one instance and
  reserves one GiB at 10 times the first-tier rate, then converts GiB to decimal GB for
  billing arithmetic. The account's remaining shared free-transfer allowance is
  unknown, so the estimate does not depend on it. The AWS [EC2 On-Demand pricing
  page](https://aws.amazon.com/ec2/pricing/on-demand/) describes the shared free-tier
  context; recheck the Price List and account usage before the final plan.
- The AWS Price List API returned `USE1-PublicIPv4:InUseAddress` at `$0.005/Hrs` on
  2026-11-30 (SKU `4GQUNXTFWVSGPUZK`, effective 2026-11-17). AWS's [VPC pricing page](https://aws.amazon.com/vpc/pricing/) says
  in-use public IPv4 is billed in seconds with a 60-second minimum.
- The AWS Price List API returned `EBS:VolumeUsage.gp3` with the `GB-Mo` unit at
  `$0.08/GB-Mo` on 2026-11-30 (SKU `JG3KUJMBRGHV3N8G`, effective 2026-11-01). AWS's [EBS pricing page](https://aws.amazon.com/ebs/pricing/)
  describes provisioned volume storage billing by time. The estimate converts the
  Terraform size of 100 GiB to 107.3742 decimal GB before applying the catalog unit;
  confirm the billing quantity and actual retained duration against the final plan.
- On 2026-11-30, the AWS Price List API returned S3 Standard storage at `$0.023/GB-Mo`
  for the first 50 TB in `us-east-1` (SKU `WP9ANXZGBYYSGJEA`, effective 2026-11-01).
  One GiB is 1.0737 decimal GB, so the report reserves `$0.0247` for 1 GiB-month.
  Targeted S3 API-request products were published 2026-11-27 22:33:27 UTC
  (`20261127223327`), effective 2026-11-01: Tier 1 `PUT/COPY/POST/LIST` is `$0.005`
  per 1,000 request units (SKU `E9YHNFENF4XQBZR6`); Tier 2 `GET` and other requests
  are `$0.004` per 10,000 units (SKU `ZWQ6Q48CRJXX4FXE`). For 1,000 requests of each
  type, the estimate is `$0.005 + $0.0004 = $0.0054`; the report retains `$0.01` for
  the allowance. This fixes the earlier use of the storage SKU for request prices and
  the broad-filter no-match statement. Versioned buckets retain old state versions
  until explicitly cleaned up; keep the bucket short-lived and count them.
- A targeted 2026-11-30 AWS Price List API lookup matched the DynamoDB On-Demand
  `ReadRequestUnits` and `WriteRequestUnits` in `us-east-1`. The catalog published
  2026-11-25 (`20261125150209`); both terms are effective 2026-11-01. The read rate is
  `$0.125` per million request units (SKU `4W4ZMC46EHE8XTTZ`); the write rate is
  `$0.625` per million request units (SKU `FGXVD96DKJMUASY3`). The earlier broad query
  did not match because it lacked the exact usage-type filter; it was not evidence that
  no catalog product existed. For a small lock-table workload of 1,000 read and 1,000
  write units, the formula is:

  ```text
  read  = 1,000 × $0.125 / 1,000,000 = $0.000125
  write = 1,000 × $0.625 / 1,000,000 = $0.000625
  total = $0.000125 + $0.000625 = $0.00075
  ```

  The report keeps its `$0.01` allowance (more than 13 times
  this example) for item-size and request-count variation. This is a price estimate, not
  measured usage or a settled bill; inspect the actual requests and latest terms before
  the final plan.
- AWS says notification-only budgets are free ([AWS Budgets pricing](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/)). The bootstrap plan creates a `$10` monthly account-alert budget as an early warning; that figure is not the project's `$25` ceiling and does not stop an instance. Confirm this account's currently active budget count before apply.
- AWS’s official [EventBridge pricing page](https://aws.amazon.com/eventbridge/pricing/)
  was retrieved with `curl` on 2026-11-30 after the Price List API did not return a
  Scheduler product. It lists a 14-million monthly invocation Free Tier and `$1` per
  million scheduled invocations beyond that allowance. AWS describes Free Tier usage as
  aggregated monthly across Regions other than GovCloud. The account’s remaining shared
  allowance is unknown. The existing `$0.01` reserve covers 10,000 invocations at the
  published rate if the free allowance is exhausted; it is retained as a conservative
  estimate rather than treating unknown account usage as free. Recheck usage and the
  official price before the final plan.
- AWS's [global infrastructure FAQ](https://aws.amazon.com/about-aws/global-infrastructure/global-network/faqs/)
  describes a shared 100 GB/month internet data-transfer-out allowance across
  eligible services and regions. This estimate does not assume that allowance is
  unused: it reserves one GB at a planning rate. Recheck the live us-east-1 rate and
  account-level usage. Model, Docker-image, and package downloads are inbound to AWS;
  keep benchmark output and evidence upload small.
- AWS [Session Manager security guidance](https://docs.aws.amazon.com/prescriptive-guidance/latest/aws-startup-security-baseline/wkld-06.html)
  says Session Manager has no additional EC2 connection fee. Interface endpoints
  have hourly and data-processing charges, which are excluded because none are
  planned.

AWS pricing pages generally exclude taxes and duties. The 25% line is a planning
allowance only. The account billing profile and applicable tax must be reviewed before
the exact run is accepted. If tax or account-level data transfer makes the full plan
reach the current $40 cap, the plan is not eligible to run.

The existing repository's budget pattern requires a notification recipient. AWS
requires a new direct email recipient to be verified before it receives alerts; do
not put the address in Git or claim the alert is active until AWS shows it as verified.
Use the supplied private input only at the later authorized apply. AWS Budgets can
notify after charges have already accrued, so this alert is an additional signal, not
a stop mechanism ([recipient verification](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-email-recipients.html),
[budget delay and limits](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)).

## Controls that make the estimate reviewable

1. Allow exactly one full L4 type (`g6.xlarge`) and one instance at once. Keep
   `g6.2xlarge` out of the first plan unless measured CPU or host-memory needs justify
   it and a new estimate remains within the ceiling.
2. Limit the EC2 root/data storage to one encrypted 100 GiB gp3 volume. Do not create
   snapshots, extra volumes, Elastic IPs, endpoints, or log archives by default.
3. Use a short-lived versioned S3 state bucket with server-side encryption, S3-native
  lock files and the repository's existing dedicated pay-per-request DynamoDB table.
  Give this root a unique `gpu-ec2/` key in that bucket. HashiCorp deprecates
  DynamoDB-based locking, so test the selected Terraform release's dual-lock behavior;
  do not create a second table or remove the repository table. State contents are
  sensitive; never commit state or saved plans. Destroy only the GPU workload root;
  do not destroy the shared repository state bucket, lock table, or budget as part of
  routine GPU teardown.
4. Set an exact UTC expiry in an EventBridge Scheduler one-time call that can
   terminate only this instance. Add a guest-side shutdown timer and set guest
   shutdown to terminate the EC2 instance. Both controls must be independently
   demonstrated before the paid run.
5. Restrict normal operation to the prepared execution batch. Do not leave the
   instance running during research, docs, CI, review, or overnight gaps. Record
   start/stop timestamps and cumulative runtime.
6. Omit CloudWatch ingestion by default. Keep local Prometheus/Grafana/Tempo data on
   the temporary encrypted volume, export only sanitized selected evidence, then
   terminate the host and delete the volume.
7. Independently verify the instance, volume, public IP, ENI, and project network
   resources after each batch. A budget alarm is only a notification; it is not a
   spending cap.

These controls reduce the likelihood and duration of cost overruns but cannot make an
AWS invoice mathematically hard-capped. In particular, AWS budgets do not stop an EC2
instance. If either independent expiry mechanism is not implemented or testable, do
not run the lab.

## Before any GPU apply

- Recheck the expected account, `us-east-1`, exact On-Demand G/VT quota, Canonical
  Ubuntu AMI, G6 Availability Zone offering, and active project GPU instance inventory.
  The quota was observed at 4.0 vCPUs, enough on paper for one `g6.xlarge`, but it is
  not reserved capacity.
- Refresh all applicable compute, public IPv4, EBS, S3, DynamoDB, Scheduler, and data
  transfer prices. Recheck the exact GPU plan's resource count, account, region,
  instance type, storage, network rules, IAM scope, tags, expiry, and teardown.
- Bootstrap state is migrated and verified in the encrypted/versioned S3 bucket with
  S3-native and DynamoDB locking. Reverify the remote backend before initializing the
  GPU root. Keep raw state and saved plans outside Git.
- Verify the two independent expiry controls and a total project estimate below the
  current `$40` ceiling
  before the GPU apply. If the exact plan exceeds the remaining project allowance or a
  cleanup guard is unavailable, do not create the GPU host.

The user authorized project AWS resource creation, including GPU work, within the
updated `$40` ceiling and the stated safety conditions. The owner does not need to
repeat that approval for every guarded step. The applied quota still does not reserve
instance capacity.

## Historical bootstrap and teardown outcome

The bootstrap plan ran on 2026-11-30 and created exactly seven AWS resources: the
account-scoped state bucket and four security/configuration controls, the pay-per-request
lock table, and the `$10/month` account-wide Budget. Its seven-resource Terraform state
was migrated to S3 at `bootstrap/us-east-1/terraform.tfstate` with both S3-native and
DynamoDB locks. Independent state checks still list seven managed resources plus the
expected `data.aws_caller_identity` entry.
AWS CLI checks confirmed AES256 encryption, bucket-owner-enforced ownership, all four
public-access blocks, enabled versioning, and an ACTIVE lock table. Three Budget actual
cost notifications at 50%, 80%, and 100% each have one email subscriber, and AWS
delivered all three alerts. The Budget is an account-wide alarm, not a cap or a
project-only cost view.

Cost Explorer's November month-to-date query is non-zero and `Estimated=true` for the
whole account. The first project-tag filter returned no rows while tags were inactive;
the `project` and `cost_scope` tags are now active, but billing data may lag. Exact
account cost details remain in a private local evidence file, not this public
repository. The GPU root had 14 resources before teardown. The reviewed saved plan
destroyed all 14, the scoped cleanup verifier found the queried GPU-root resources
absent, and remote `terraform state list` returned no managed addresses. The separately
managed state bucket, lock table, and account-wide notification Budget remain. The
`$18.6023` envelope is a planning estimate; project-attributed settled billing remains
unavailable. The destroy-plan digest and run evidence are in the execution journal;
do not infer a settled invoice from instance-hour arithmetic. This describes the earlier
completed teardown before the 2026-12-01 capacity-retry apply.

## Current apply state

At 2026-12-01 01:58 UTC, Terraform run `20261201T0155Z-gpu-capacity-retry` was
running. It applies the private plan with SHA-256
`3f811aa76f2e619dbd6dae7833529a5c0c3f8b3b54bbec32a4d7f9fef13c72da`, which replaces
only the former AZ-bound subnet and association, renews expiry tags on eight retained
resources, and creates the missing single-L4 instance plus its scoped expiry controls.
The deadline is `2026-12-01T12:50:00Z`. The 11-hour additional-work estimate is the
maximum planning allowance for this batch; actual instance time and cost must be
tracked from confirmed launch and termination timestamps. If the estimated project
total approaches `$25` or becomes uncertain, stop GPU work and reconcile before
continuing. AWS Budget alerts do not stop an instance. The 2026-12-01 owner update
raised the total cap to `$40`; this older apply snapshot records only historical state.

## 2026-12-01 21:59 UTC checkpoint

Tracked runtime extrapolation is approximately 26.02 of the 30-hour ceiling, leaving about 3.98 hours if the instance remains continuously active. Compute-only arithmetic is about USD 20.94 at USD 0.8048/hour. These figures are estimates, not settled billing or complete project cost. The USD 40 spending cap, 30-hour ceiling, and existing expiry remain binding. Reconcile actual billing after teardown; do not extend the runtime based on this estimate.

## Cost Explorer refresh — 2026-12-01 22:14 UTC

A read-only daily `UnblendedCost` query filtered by `project=multi-tenant-ai-inference-platform` returned estimated December 1 service groups totaling **$4.9448898736**: EC2 compute `$4.8288`, EC2-Other `$0.1158186861`, S3 `$0.000254`, and DynamoDB `$0.0000171875`. The response marked the period estimated and did not include a grouped top-level total; the listed service amounts were summed. This is one tagged day, not cumulative project spend or a settled invoice. It does not reconcile the tracked 26.02-hour compute-only arithmetic of `$20.940896`; tag coverage and billing data can lag or omit resources. See [sanitized query evidence](evidence/cost/2026-12-01-cost-explorer-project-tag.json) and the [checkpoint and billing report](PROJECT_CHECKPOINT_AND_BILLING_REPORT.md).

## Teardown and compute estimate — 2026-12-02 06:21 UTC

The GPU stack was destroyed at about 06:21 UTC after the release lifecycle. The rebuilt
instance ran from about 04:25 UTC, so about 1.9 hours of rebuilt-host time is added to the
earlier runtime. At the USD 0.8048 per instance-hour rate used throughout this report, the
rebuilt host contributed about USD 1.5 of compute. The original host's runtime is taken from
the earlier checkpoint. These are **estimates**, not settled billing: Cost Explorer lags 1–2
days, and EBS, Scheduler, and data-transfer charges are not yet reconciled. The project
Budget guardrail (USD 50) was not reached on any reading available. Settlement is a dated
follow-up; do not treat this estimate as the final cost.

## Clean-room and final teardown estimate — 2026-12-02 08:01 UTC

Compute-only estimates at the USD 0.8048 per instance-hour rate. Each figure is an estimate, not
settled billing; Cost Explorer lags one to two days.

- Earlier host: about 30 hours per the earlier checkpoint, roughly USD 24.1.
- Rebuilt host (release lifecycle): about 1.9 hours, roughly USD 1.5.
- Clean-room host: launched 07:13 UTC and destroyed 08:01 UTC, about 0.8 hours, roughly USD 0.65.
- Total compute-only estimate: roughly USD 26 against the USD 50 cap.

Not yet reconciled: EBS, Scheduler, data transfer, and tax. The USD 50 Budget guardrail was not
reached on any available reading. Settlement is a dated follow-up on or after 2026-12-04.

## Verbatim rerun — 2026-12-02 12:16 UTC

The rerun instance ran from 11:38 to 12:16 UTC, about 0.63 hours, roughly USD 0.51 at USD 0.8048/h. The earlier compute-only total of roughly USD 26 plus this run is roughly **USD 27** against the USD 50 cap. These are estimates; EBS, Scheduler, transfer, and tax are unreconciled, and settlement is a dated follow-up on or after 2026-12-04.

## Cost Explorer actuals — retrieved 2026-12-07

Window: 25 November to 7 December 2026, read from Cost Explorer by usage type. The project tag is not activated for cost reporting, so the tag filter returns zero; these figures are by usage type.

| Item | USD |
|---|---|
| GPU instance, g6.xlarge (usage type BoxUsage:g6.xlarge) | 26.86 |
| EBS volumes (gp3) | 0.40 |
| EventBridge Scheduler | 0.00 |
| Data transfer, regional | 0.33 |
| **Project total, excluding tax** | **27.59** |
| Tax, account-wide (not attributed to the project) | 2.50 |

- The earlier compute-only estimate was about USD 27 (USD 26 plus USD 0.51 for the rerun). The GPU instance actual of USD 26.86 matches it.
- The account-wide bill for the same window also includes non-project usage (for example database and model-API charges from other work), so it is not the project's cost.
- The billing month is not closed, and Cost Explorer can lag by one to two days. These are actuals to date, not a reconciled final invoice.
- Against the USD 40 total ceiling, actual project usage to 7 December is USD 27.59 excluding tax.

