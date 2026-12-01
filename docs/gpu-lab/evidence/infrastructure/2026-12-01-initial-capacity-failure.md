# Initial `g6.xlarge` capacity failure

## Capture record

- **Captured:** 2026-12-01 00:21–00:55 UTC
- **Phase:** 2, isolated EC2 GPU infrastructure
- **Terraform run:** `20261130T233040Z-gpu-apply-batch1`
- **Source commit:** `7d8c86d` (PR #154)
- **Environment:** AWS `us-east-1`, `g6.xlarge`, Ubuntu 24.04 AMI, target zone
  `us-east-1a`
- **Evidence type:** actual Terraform apply output and authenticated, read-only AWS
  CLI checks; sanitized for the public repository

## What happened

Terraform successfully created 11 project-scoped resources, then spent 49 minutes and
31 seconds retrying the EC2 launch. AWS returned `InsufficientInstanceCapacity` after
25 `RunInstances` attempts for `g6.xlarge` in `us-east-1a`. The response said capacity
was currently available by choosing `us-east-1b`, `1c`, `1d`, or `1f`, or by leaving
the zone unspecified. The project requires a reviewed, deterministic zone, so a fresh
plan will select one listed alternative.

This was a temporary host-capacity failure. It was not a vCPU-quota error: the 4-vCPU
On-Demand G/VT quota and account identity checks passed. A zone offering only confirms
that AWS supports the instance family there; it does not reserve a host.

The Terraform apply exited with code 2 at 2026-12-01 00:21:04 UTC. The remote state
contains these 11 managed resources:

- VPC, internet gateway, subnet, route table, and route-table association.
- Security group with no inbound rules.
- Instance role, expiry role, SSM policy attachment, and instance profile.
- EventBridge Scheduler group.

The EC2 instance, root EBS volume, instance-scoped expiry policy, and expiry schedule
were not created. A subsequent exact project-tag EC2 query returned no active instance.
The remote state is therefore **partial**, not empty. The successful GPU runtime
counter remains 6h 00m 38s; the failed request did not create an instance or add GPU
instance-hours.

## Recovery preparation

A read-only preflight confirmed the expected AWS account, the 4-vCPU quota, and G6
offerings in `1b`, `1c`, `1d`, and `1f`. A saved plan for `us-east-1b` was generated
but not applied. The first plan kept the old expiry and had five creates, zero updates,
and two deletes. Review found that waiting could make that expiry unusable. A second
real plan refreshed the expiry and had five creates, eight updates limited to expiry
tags, and two deletes. Its machine-readable resource actions are:

| Resource | Action |
| --- | --- |
| GPU instance and two instance-expiry controls | Create (3 resources) |
| Project subnet and route-table association | Delete and recreate (2 resources) |
| Eight tagged resources retained in place | Update only `expires_at` in `tags` and `tags_all` |
| Other retained project resources | No change (1 resource) |

The latest sanitized plan validator reports **5 creates, 8 updates, 2 deletes**. The
eight updates change only the retained resources' `expires_at` tags to the refreshed
deadline. The two deletes affect only the AZ-bound subnet and its association in the
isolated GPU root. If the old expiry is still valid, a new plan may show zero tag
updates instead.
The target instance remains one encrypted 100 GiB `gp3` `g6.xlarge`, requires IMDSv2,
has no public inbound rules, and retains the reviewed expiry. This saved plan is a local
artifact and must be regenerated after PR review; it is not authorization for reuse.

## Limits of this evidence

This evidence does not show that another zone has live capacity, that the GPU instance
was launched, or that any driver, CUDA, inference, benchmark, or incident work ran in
this lifecycle. Both alternate-zone plans are unapplied and must be regenerated after
PR review. This is not evidence of settled AWS billing. The exact resource IDs,
account number, request ID, raw Terraform state, binary plan, and unredacted apply log
are intentionally omitted.

