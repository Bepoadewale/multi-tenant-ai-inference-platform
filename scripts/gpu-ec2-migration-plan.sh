#!/usr/bin/env bash
set -euo pipefail
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gpu-ec2-migration-common.sh"
gpu_migration_init

terraform -chdir="$GPU_TERRAFORM_ROOT" plan -input=false \
  -var="expected_account_id=$EXPECTED_AWS_ACCOUNT_ID" \
  -var="availability_zone=$GPU_EC2_AZ" \
  -var="instance_type=g6.xlarge" \
  -var="ubuntu_ami_id=$GPU_EC2_UBUNTU_AMI_ID" \
  -var="expires_at=$GPU_EC2_EXPIRES_AT" \
  -var="guest_expiry_at=$GPU_EC2_EXPIRES_AT" \
  -out="$GPU_MIGRATION_PLAN" >"$GPU_MIGRATION_RUN_DIR/plan.log" 2>&1 || {
    echo "refusing: Terraform plan failed; inspect the private run log before any retry" >&2
    exit 1
  }
GPU_MIGRATION_PLAN_SHA256="$(python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$GPU_MIGRATION_PLAN")"
gpu_migration_validate_saved_plan
cat >"$GPU_MIGRATION_RUN_DIR/run.json" <<EOF
{"run_id":"$GPU_MIGRATION_RUN_ID","root":"$GPU_TERRAFORM_ROOT","plan":"$GPU_MIGRATION_PLAN","plan_sha256":"$GPU_MIGRATION_PLAN_SHA256","source_instance_id":"$GPU_MIGRATION_INSTANCE_ID","source_az":"$GPU_EC2_SOURCE_AZ","target_az":"$GPU_EC2_AZ","expiry":"$GPU_EC2_EXPIRES_AT","pid":null,"log":"$GPU_MIGRATION_LOG"}
EOF
echo "Run ID: $GPU_MIGRATION_RUN_ID"
echo "Saved plan: $GPU_MIGRATION_PLAN"
echo "Plan SHA-256: $GPU_MIGRATION_PLAN_SHA256"
echo "Private run record: $GPU_MIGRATION_RUN_DIR/run.json"
echo "No mutation occurred. Review the exact saved plan and digest before setting GPU_EC2_MIGRATION_CONFIRM=migrate."
