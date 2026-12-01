# Standalone single-L4 EC2 environment

This Terraform root manages a separate Ubuntu EC2 environment with one NVIDIA L4. It
does not deploy EKS, Kubernetes, databases, or managed monitoring. It was applied for
two bounded L4 lifecycles and the GPU root was destroyed on 2026-11-30. The independent
cleanup verifier found all queried GPU-environment resources absent and remote state
contains no managed addresses. Shared state, locking, and the Budget are outside this
root and were retained. See the [implementation status](../../../../docs/gpu-lab/IMPLEMENTATION_STATUS.md)
and [execution journal](../../../../docs/gpu-lab/EXECUTION_JOURNAL.md) for evidence.

## What the root plans

- One VPC, one public subnet in a selected `us-east-1` availability zone, one
  internet gateway, one route table, and one security group.
- No inbound security-group rules. The instance has outbound TCP 443 for Systems
  Manager, images, and model downloads, plus TCP 80 because Ubuntu package mirrors
  may use HTTP. Prefer HTTPS package sources where available. There is no NAT
  Gateway and no interface endpoint. The public address increases exposure if a
  future rule is added; inspect the exact plan and security group before applying.
- One initial instance, restricted to `g6.xlarge`, with IMDSv2 required and
  an encrypted 100 GiB `gp3` root disk deleted on termination.
- A narrow instance role for Systems Manager. The role used by EventBridge Scheduler
  can terminate only this instance ARN.
- Every resource type that the pinned AWS provider exposes as taggable carries explicit
  project, environment, owner, cost-scope, data-class, expiry, and Name tags. Terraform
  tests assert these values directly; they do not rely only on provider `default_tags`.
- Two independent expiry controls: a persistent Ubuntu `systemd` timer installed by
  cloud-init and a one-time EventBridge Scheduler call. Both use the same exact UTC
  expiry. EC2 terminates the instance after the guest shuts down.

The Terraform source contains exactly one `aws_instance` resource and no `count` or
`for_each` for GPU machines. A read-only preflight also rejects an existing,
non-terminated GPU instance with the project's tags. This does not provide physical
GPU isolation between application tenants.
The later `g6.2xlarge` option is intentionally not enabled in this first package; it
requires measured CPU or host-memory evidence and a fresh cost review.

The root takes an exact `ubuntu_ami_id`; it does not ask Terraform for `most_recent`.
The example pins Canonical Ubuntu Server 24.04 amd64 AMI
`ami-0a951420c495183dc`, named
`ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-20261120`. A read-only
`DescribeImages` check on 2026-11-27 returned Canonical owner ID `099720109477`,
`x86_64`, and `available`. The guarded preflight checks these properties before plan
and apply and passes the same ID to Terraform. Review a new Canonical AMI and update
the recorded ID deliberately; the saved plan then contains that exact image ID. If
the image is later deregistered, the destroy plan uses the AMI ID from the project
configuration and does not need to query Canonical's catalog.

The image is expected to include the Systems Manager Agent. Cloud-init enables either
its Snap or Debian systemd service and fails visibly if neither service exists. AWS
documents this as common for Ubuntu Server AMIs; verify the instance is online before
relying on Session Manager.

The backend uses the repository's private, versioned state bucket and DynamoDB lock
table managed by `infrastructure/terraform/bootstrap/`, with a separate key such as
`gpu-ec2/us-east-1/terraform.tfstate`. Those shared resources were provisioned and
verified separately; the bootstrap Terraform state remains at
`bootstrap/us-east-1/terraform.tfstate`. The GPU state was used for two L4 lifecycles,
then its 14 managed resources were destroyed and `terraform state list` returned no
addresses. The shared bucket and lock table were intentionally retained. The S3
backend is configured to use both its native lock file and the repository's DynamoDB
locking contract. Never put state or saved plans in Git.

The Scheduler one-time schedule remains in the Terraform state after firing with the
repository's currently pinned AWS provider. The normal Terraform destroy removes it;
it has no repeat rule. If a Codex or operator session ends early, its target still
terminates the instance at the exact deadline.
The pinned AWS provider does not expose tags on an individual Scheduler schedule, so
the schedule itself is not tagged. Its schedule group is project-tagged, and the
schedule uses the exact project name and remains managed through this dedicated root.

For an initial apply or deliberate instance replacement, the expiry timestamp is
part of cloud-init user data and sets the guest `systemd` timer. An active-host renewal
uses `GPU_EC2_PLAN_MODE=expiry-renewal`: keep
`GPU_EC2_GUEST_EXPIRY_AT` at the original cloud-init value on every renewal. On the
first renewal it matches the current AWS expiry; on later renewals it remains the
initial value while the current AWS expiry advances. The saved-plan validator confirms
Terraform does not change the instance's user data. Let Terraform update only project
expiry tags and the Scheduler deadline, then run the pinned Ansible
`gpu_expiry` role with the new deadline to update the live guest timer. The strict
renewal validator rejects instance replacement, user-data changes, unrelated tag
changes, disabled schedules, and all other resource mutations. Review the full saved
plan and digest before apply. Each Terraform expiry update remains bounded to 12 hours.

To renew, first reconcile the current project instance ID, AZ, AMI, tag expiry, remote
state, and Scheduler deadline. Choose a new exact deadline within 12 hours; never use
the account ID or instance ID from an old plan without rechecking them. From the
repository root on the operator workstation, set the values from that live inventory
and the private deployment record, then run:

```bash
export GPU_EC2_PLAN_MODE=expiry-renewal
export GPU_EC2_CURRENT_EXPIRY_AT='<current expiry from Terraform and AWS>'
export GPU_EC2_GUEST_EXPIRY_AT='<original cloud-init expiry from the first instance creation; keep this unchanged for every renewal>'
export GPU_EC2_RENEWAL_INSTANCE_ID='<current project instance ID>'
export GPU_EC2_EXPIRES_AT='<new exact UTC expiry, no more than 12 hours away>'
make gpu-ec2-plan
```

Review the complete saved plan. The validator must report zero creates and deletes,
expiry-only tag updates, one enabled Scheduler deadline update, and no instance
replacement. Then pass the exact printed digest as `GPU_EC2_PLAN_SHA256` to
`GPU_EC2_CONFIRM=apply make gpu-ec2-apply`. The wrapper records its PID, plan digest,
root, and private log in `.local/terraform-runs/`. After apply succeeds, use SSM on the
same instance to run `GPU_EC2_RENEW_EXPIRY_CONFIRM=renew make gpu-ec2-renew-expiry`
with the same `GPU_EC2_EXPIRES_AT`; confirm Ansible's verified next timer time and
independently re-read the AWS Scheduler expression and instance tags. If Terraform
fails, the old Scheduler deadline remains the fallback; inspect state before retrying.

After an expiry has passed, the destroy-plan helper supplies a temporary future
timestamp to satisfy the root's input validation. It always calls `terraform plan
-destroy`; review that the plan contains only destroys before approving its checksum.
The temporary timestamp is not used to extend a running host.

The bootstrap root owns the repository budget alert. An alert is only a notification;
it does not stop spending. Its recipient must be verified in AWS before treating the
alert as active. The owner raised the total project AWS cap from `$25` to `$40` on
2026-12-01. The 30-hour runtime projection is about `$37.09`; it remains an estimate,
not a budget enforcement mechanism. The approved scope, reviewed plans, limited expiry
windows, cost reconciliation, and teardown are the controls used to stay under the cap.

## Static validation

From the repository root:

```bash
terraform -chdir=infrastructure/terraform/environments/gpu-ec2 init -backend=false
terraform -chdir=infrastructure/terraform/environments/gpu-ec2 fmt -check -recursive
terraform -chdir=infrastructure/terraform/environments/gpu-ec2 validate
make gpu-ec2-validate
```

`-backend=false` validates configuration without connecting to the remote state
bucket. It does not prove an AWS account has quota, capacity, permissions, or working
SSM/GPU access. `make gpu-ec2-validate` also runs the mocked-provider Terraform tests
in `tests/expiry.tftest.hcl`; these assert configuration relationships without AWS
API calls. They do not prove Scheduler delivery or the guest timer on a real host.
Do not use a normal apply during static validation.

## Eventual operator sequence

The detailed goal and runbook are in `docs/goals/SINGLE_L4_GPU_INFRASTRUCTURE_GOAL.md`
and `docs/gpu-lab/`. Before a paid operation, the owner must complete the repository's
cloud-pilot authorization sequence, refresh the estimate, verify the account and
quota, select an offered AZ, record a future expiry, review the exact saved plan, and
confirm teardown. A read-only check on 2026-11-28 returned an applied G/VT quota of
4 vCPUs, enough on paper for one `g6.xlarge`; the owner reports approval, while the
quota-request history still reads `CASE_OPENED`. Five us-east-1 AZ offerings appeared
in the CLI query, but an offering is not a capacity reservation. No GPU resource or
Terraform apply exists.
The exact remote-state plan, verified budget-alert recipient, full cost, expiry, and
apply-authorization gates still prevent launch.

After an authorized apply, use Session Manager to verify the instance and timer,
configure the GPU manually, export sanitized evidence, then review a Terraform
destroy plan for this root only. The Scheduler and guest expiry are safeguards, not a
substitute for planned teardown.
