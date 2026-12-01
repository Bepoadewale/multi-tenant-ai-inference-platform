#!/usr/bin/env bash
set -euo pipefail

: "${EXPECTED_AWS_ACCOUNT_ID:?set EXPECTED_AWS_ACCOUNT_ID}"
: "${GPU_EC2_AZ:?set GPU_EC2_AZ to an offered us-east-1 zone}"
: "${GPU_EC2_UBUNTU_AMI_ID:?set the reviewed Canonical Ubuntu AMI ID}"
: "${GPU_EC2_EXPIRES_AT:?set the exact approved UTC expiry, no more than 12 hours away}"
if [[ "${GPU_EC2_PLAN_MODE:-initial}" == "expiry-renewal" ]]; then
  : "${GPU_EC2_CURRENT_EXPIRY_AT:?set the exact existing UTC expiry}"
  : "${GPU_EC2_RENEWAL_INSTANCE_ID:?set the exact running project GPU instance ID}"
  python3 - "$GPU_EC2_GUEST_EXPIRY_AT" "$GPU_EC2_CURRENT_EXPIRY_AT" <<'PY'
from datetime import datetime
import re
import sys

guest, current = sys.argv[1:]
pattern = r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
if not re.fullmatch(pattern, guest) or not re.fullmatch(pattern, current):
    raise SystemExit("refusing expiry renewal: both original and current expiry must be exact UTC timestamps")
parse = lambda value: datetime.fromisoformat(value.replace("Z", "+00:00"))
if parse(guest) > parse(current):
    raise SystemExit("refusing expiry renewal: original cloud-init expiry cannot be later than the current AWS expiry")
PY
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export AWS_PROFILE="${AWS_PROFILE:-ai-platform-pilot-key}"
export AWS_REGION="${AWS_REGION:-us-east-1}"
export GPU_EC2_INSTANCE_TYPE="g6.xlarge"
"$root/scripts/gpu-ec2-preflight.sh"

state_bucket="multi-tenant-ai-inference-platform-tfstate-${EXPECTED_AWS_ACCOUNT_ID}"
lock_table="multi-tenant-ai-inference-platform-pilot-terraform-locks"
state_key="gpu-ec2/us-east-1/terraform.tfstate"
terraform_root="$root/infrastructure/terraform/environments/gpu-ec2"
plan_file="${GPU_EC2_PLAN_FILE:-$root/.local/gpu-ec2.tfplan}"
plan_file="$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve())' "$plan_file")"
mkdir -p "$(dirname "$plan_file")"

terraform -chdir="$terraform_root" init -reconfigure -input=false \
  -backend-config="bucket=${state_bucket}" \
  -backend-config="key=${state_key}" \
  -backend-config="region=${AWS_REGION}" \
  -backend-config="dynamodb_table=${lock_table}" \
  -backend-config="encrypt=true" \
  -backend-config="use_lockfile=true"

terraform -chdir="$terraform_root" plan -input=false \
  -var="expected_account_id=${EXPECTED_AWS_ACCOUNT_ID}" \
  -var="availability_zone=${GPU_EC2_AZ}" \
  -var="instance_type=g6.xlarge" \
  -var="ubuntu_ami_id=${GPU_EC2_UBUNTU_AMI_ID}" \
  -var="expires_at=${GPU_EC2_EXPIRES_AT}" \
  -var="guest_expiry_at=${GPU_EC2_GUEST_EXPIRY_AT:-$GPU_EC2_EXPIRES_AT}" \
  -out="$plan_file"

terraform -chdir="$terraform_root" show -json "$plan_file" |
  GPU_EC2_UBUNTU_AMI_ID="$GPU_EC2_UBUNTU_AMI_ID" \
    GPU_EC2_AZ="$GPU_EC2_AZ" \
    GPU_EC2_EXPIRES_AT="$GPU_EC2_EXPIRES_AT" \
  GPU_EC2_CURRENT_EXPIRY_AT="${GPU_EC2_CURRENT_EXPIRY_AT:-}" \
    python3 "$root/scripts/gpu_ec2_plan_summary.py" --mode "${GPU_EC2_PLAN_MODE:-initial}"

python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$plan_file"
echo "Review this exact plan and its cost/resource scope before any apply. The saved plan is local and must not be committed."
