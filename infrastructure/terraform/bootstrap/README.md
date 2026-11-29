# Flagship Terraform State Bootstrap

This root defines the **first future AWS apply only**: an encrypted/versioned S3
state bucket, DynamoDB state-lock table, required resource tags, and an actual-cost
budget alert for `multi-tenant-ai-inference-platform`. It is intentionally separate
from every other portfolio repository.

It has been statically validated only. Do not run `apply` without a separately
authorized cloud-pilot budget and account owner.

## Safe static validation

```console
terraform init -backend=false
terraform fmt -check
terraform validate
```

## Future, owner-authorized bootstrap flow

Use Terraform 1.10 or newer. The state migration enables the S3 backend's native
lockfile together with the existing DynamoDB lock table.

The scripts below prepare a private saved plan, require its SHA-256 digest for apply,
and keep Terraform logs and the first local state under `.local/` (ignored by Git).
Because this first plan creates the S3 backend itself, the private working copy uses a
local backend for plan and apply. It keeps a private copy of the intended S3 backend
configuration and restores it only for the explicit state-migration command.
They do not request an AWS change until the explicit apply command is run. The first
apply creates only these seven shared project resources: the state bucket, its
ownership/public-access/encryption/versioning controls, the lock table, and the
monthly cost alert. Do not use the example tfvars file for a real plan.

From the repository root, authenticate and set the reviewed account and a private
alert address. The `read -s` command hides the address while typing; it is kept only
in this shell environment and is not written to source files:

```bash
export AWS_PROFILE=ai-platform-pilot-key
export AWS_REGION=us-east-1
export EXPECTED_AWS_ACCOUNT_ID=<reviewed-12-digit-account>
read -r -s -p 'Private Budget alert email: ' GPU_EC2_BOOTSTRAP_BUDGET_EMAIL
printf '\n'
export GPU_EC2_BOOTSTRAP_BUDGET_EMAIL
```

Create and review the exact saved plan:

```bash
make gpu-ec2-bootstrap-plan
```

The script verifies the AWS account and that the exact bucket, lock table, and
Budget do not already exist. It creates a private local workspace, plans without
applying, validates that the plan contains exactly the seven reviewed resources,
and prints a SHA-256 digest. Review the printed summary and private plan/log files
locally; never commit them. If the recipient is wrong, stop and prepare a new plan.
AWS may require confirmation of Budget email delivery.

Only after the owner has reviewed the exact plan, confirmed the recipient, and
authorized this bootstrap apply, provide the run ID and digest printed by the plan:

```bash
export GPU_EC2_BOOTSTRAP_RUN_ID=<printed-run-id>
export GPU_EC2_BOOTSTRAP_PLAN_SHA256=<reviewed-64-character-digest>
export GPU_EC2_BOOTSTRAP_CONFIRM=apply
make gpu-ec2-bootstrap-apply
```

The wrapper rechecks identity, resource absence, local state absence, plan digest,
and allowed resource actions before applying that saved plan against local state. If apply fails or its
outcome is uncertain, do not rerun it blindly: inspect the private log and reconcile
AWS resources and Terraform state first.

After success, the migration wrapper restores the saved S3 backend configuration and
migrates the exact seven-resource local state to the encrypted, versioned S3 backend
with DynamoDB locking and S3 lockfiles:

```bash
export GPU_EC2_BOOTSTRAP_CONFIRM=migrate
make gpu-ec2-bootstrap-migrate
```

The first local state copy remains in the private `.local/` workspace as a recovery
copy. Protect it and do not commit or remove it until the remote state and retention
requirements have been verified. The migration wrapper verifies bucket encryption,
versioning, lock-table status, account identity, and the exact local resource set
before moving state.

## Owner-authorized final teardown

The backend is itself project infrastructure and must be removed after the GPU root
has been destroyed and independently verified clean. The S3 bucket is versioned, so
deleting only its current state objects is not enough: prior object versions and
delete markers also keep the bucket non-empty. AWS documents that versioned objects
must be deleted by key and version ID. The pinned AWS provider warns that
`force_destroy` empties everything in the bucket, including locked objects. This
project keeps `force_destroy = false` and uses guarded cleanup for exact state keys.

This is a destructive final step. Run it only after the owner has approved removing
the project state history, lock table, and Budget. Keep a private state backup for
recovery. The wrappers stop if the GPU root still tracks resources, its independent
AWS inventory is not clean, the lock table contains an active/unknown lock rather
than a known state checksum, a live S3 lock file exists, the bucket has an unexpected
key or more than 1,000 versions, the plan contains any non-delete action, or the plan
digest differs.

From the repository root, use the same run ID as the private bootstrap workspace:

```bash
export EXPECTED_AWS_ACCOUNT_ID='<reviewed-12-digit-account>'
export AWS_PROFILE=ai-platform-pilot-key
export AWS_REGION=us-east-1
export GPU_EC2_BOOTSTRAP_RUN_ID='<UTC-run-id-from-bootstrap>'
GPU_EC2_BOOTSTRAP_CONFIRM=migrate-local make gpu-ec2-bootstrap-migrate-local
make gpu-ec2-bootstrap-destroy-plan
```

The first command backs up the seven-resource Terraform state to a private,
permission-restricted local file, migrates
the bootstrap working copy from S3 to local state, and confirms that the GPU state is
empty and the GPU resource verifier passes. A GPU state object may remain after
Terraform destroy; the wrapper reads its current version and requires its resource
list to be empty. Prior state versions are retained until the separately authorized
cleanup. Inspect the destroy summary and exact saved plan. The versioned bucket
inventory may contain only the bootstrap and GPU state keys and their `.tflock` keys.
Historical lock-file versions are permitted only when a delete marker is current, so
no lock is active. Unknown keys are refused.

Only after that exact plan and permanent removal of the state versions are separately
approved, supply the digest printed by the plan command:

```bash
export GPU_EC2_BOOTSTRAP_DESTROY_PLAN_SHA256='<reviewed-64-character-digest>'
GPU_EC2_BOOTSTRAP_CONFIRM=destroy make gpu-ec2-bootstrap-destroy-apply
```

The apply wrapper permanently deletes versions and delete markers for only the two
approved state keys and their two exact `.tflock` keys, verifies that no versions
remain, then applies the exact local
Terraform plan to remove the S3 bucket, lock table, and Budget. It checks that the
local state is empty and the three AWS resources are absent. The private pre-migration
state backup remains available for owner-managed retention; the script does not
delete it. This workflow has static and mocked validation only until run in an
approved teardown, and it is not authorization to perform that teardown.

The lock table can retain a `-md5` checksum item for each state key after a normal
Terraform run. The guard accepts only those two checksum records with valid digests;
active or unknown lock records stop the operation.

The destroy planner supplies a placeholder email only to satisfy Terraform input
validation. Its plan must delete the Budget and every other resource; the plan
validator rejects creates or replacements, and the create-plan validator rejects
`.invalid` recipients.

The AWS Budget is an alert, not a hard spending stop. A $25 alert configuration
does not guarantee total project spend stays below $25. Keep GPU runtime and resource
lifetimes bounded, review the exact GPU plan and cost separately, and follow the
project's authorized destroy and cleanup verification process.
