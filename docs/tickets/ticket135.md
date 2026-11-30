# Ticket 135 — Refresh current GPU launch cost and readiness

## Objective

Reconcile the current state after PR #134 merged, refresh AWS prices and capacity
indicators, capture current billing visibility privately, and correct the launch runbook
before generating a fresh GPU plan.

## Starting state

- PR #134 merged as `7dc5562` at 2026-11-30 06:30 UTC. All six required checks passed
  in run `46365998829`; automated review found no findings. GitHub confirmed the merge,
  and local and remote source branches were removed.
- The encrypted/versioned project S3 backend and pay-per-request DynamoDB lock table
  are active. Bootstrap state has seven managed resources, no unexpected state keys,
  and no active locks. The independent GPU resource inventory is empty.
- The user authorized all project AWS resource creation, including GPU work, subject to
  the $25 total project ceiling, one L4, exact plan review, expiry controls, and teardown.

## AWS and pricing checks

Read-only AWS CLI checks on 2026-11-30 confirmed:

- The applied On-Demand G/VT quota is 4.0 vCPUs. This is sufficient by quota for one
  `g6.xlarge` but is not an AZ capacity guarantee.
- AWS lists `g6.xlarge` in five `us-east-1` Availability Zones. Listings do not reserve
  capacity.
- The exact project-tagged active GPU instance query returned no instances.
- The S3 state bucket exists and the DynamoDB locking table is ACTIVE/PAY_PER_REQUEST.
- Cost Explorer reports nonzero, estimated account-wide November charges. A second
  query with the activated project allocation tag returned zero and no service rows.
  This does not establish zero project cost because tag and billing data can lag. Exact
  account totals and service detail are stored in a mode-600 ignored file at
  `.local/cost-evidence/aws-cost-explorer-20261130T063435Z.txt` and are not committed.
- The account-wide `$10` actual-cost Budget's 50%, 80%, and 100% notifications were
  delivered; it is alert-only and does not cap project spend.
- Current AWS Price List results matched the documented rates: Linux shared
  `g6.xlarge` `$0.8048/hour`, in-use public IPv4 `$0.005/hour`, and gp3
  `$0.08/GB-month`. S3 Standard first-tier storage, S3 request tiers, DynamoDB read/write
  units, and US East internet egress also matched the existing report. AWS's official
  EventBridge pricing page again lists 14 million Scheduler calls free per month and
  `$1` per million above that. The initial S3 filter command failed because the location
  value contained shell spaces; quoting the complete filter argument fixed the read-only
  query. No pricing result changed the provisional `$18.6023` 12-hour envelope.

These are catalog prices and account-wide estimates, not project settled billing.

## Documentation changes

- Updated the persistent goal, cost report, implementation status and backlog with the
  PR #134 merge, current billing caveat, current price checks and remaining launch gates.
- Corrected the GPU batch runbook: the quota is approved; bootstrap state and locking
  exist; the owner has already authorized bounded GPU resource creation; and no repeated
  per-run approval is needed within the authorized scope.
- Preserved the account-wide cost values and service breakdown only in a private ignored
  evidence file. The public report contains no account total, account ID, email, raw
  Terraform state, plan, or credential-bearing logs.

## Official software and model compatibility refresh

Command-line checks of official package indexes found all exact candidate pins still
available: four NVIDIA CUDA host packages, four NVIDIA Container Toolkit packages,
five Docker packages, and the hash-locked PyTorch CUDA 13.0 wheel. Their package hashes
match the existing research record. The APT packages have not been installed; signature
validation and installation must happen on the Ubuntu host.

The official vLLM `v0.34.0` release describes its default OpenAI image as CUDA 13.0
with PyTorch 2.14.0. A Docker registry manifest check returned the pinned multi-arch
index and AMD64 digest without downloading image layers. The versioned GPU wheel guide
showed a CUDA 12.9 wheel path, which is a different install method; the project uses the
digest-pinned release image. A direct request for the versioned Docker guide returned
HTTP 403, so release metadata and the registry were used for these image facts.
NVIDIA CUDA 13.0 release notes set driver 580.65.06 as the minor-compatibility floor;
the selected R580.196.11 driver is above that floor.

The immutable Qwen revision was rechecked through Hugging Face's Hub API: Apache-2.0,
`Qwen2ForCausalLM`, 3,087,467,144-byte weights, and the recorded SHA-256. License,
configuration, tokenizer, and generation files are present. vLLM `v0.34.0` lists
`Qwen2ForCausalLM` as supported. The pinned Ubuntu AMI remains available. This is
documented compatibility evidence, not proof that packages, kernels, Docker GPU access,
inference or model artifact integrity work on the L4.

## Current limits and next work

- The exact GPU-root saved plan and its resource count/digest have not yet been created.
- The current software/model compatibility matrix is rechecked from official metadata;
  installation signatures and real L4 compatibility remain unverified until host launch.
- The `$18.6023` envelope is still provisional. Review the exact GPU plan, current tax
  assumptions, 10-hour planned batch, one-instance expiry, and overrun reserve against
  the `$25` project ceiling. The account-wide Budget is not the project limit.
- No GPU instance, model download, GPU hour, or inference has occurred.

## Validation

- `make gpu-docs-validate` — passed; 130 Markdown files validated after the research
  additions.
- `git diff --check` — passed after the documentation changes.
- Public-diff scan — passed for the AWS account number, Budget email and exact billing
  values; the ticket contains only the private evidence path, not the evidence values.
- AWS operations in this ticket were read-only Cost Explorer, Price List, quota,
  offering, S3 metadata, DynamoDB metadata, and scoped EC2 inventory calls. No AWS
  resource was created or modified.
