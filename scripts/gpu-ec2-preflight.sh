#!/usr/bin/env bash
set -euo pipefail

: "${EXPECTED_AWS_ACCOUNT_ID:?set EXPECTED_AWS_ACCOUNT_ID to the approved 12-digit AWS account}"
: "${GPU_EC2_AZ:?set GPU_EC2_AZ to an offered us-east-1 availability zone}"
: "${GPU_EC2_UBUNTU_AMI_ID:?set the reviewed Canonical Ubuntu AMI ID}"
: "${GPU_EC2_EXPIRES_AT:?set GPU_EC2_EXPIRES_AT to the exact approved UTC expiry}"

export AWS_PROFILE="${AWS_PROFILE:-ai-platform-pilot-key}"
export AWS_REGION="${AWS_REGION:-us-east-1}"
project="multi-tenant-ai-inference-platform"
instance_type="${GPU_EC2_INSTANCE_TYPE:-g6.xlarge}"

[[ "$AWS_REGION" == "us-east-1" ]] || { echo "refusing: initial region must be us-east-1" >&2; exit 1; }
[[ "$GPU_EC2_AZ" =~ ^us-east-1[a-z]$ ]] || { echo "refusing: GPU_EC2_AZ must be an us-east-1 zone name" >&2; exit 1; }
[[ "$EXPECTED_AWS_ACCOUNT_ID" =~ ^[0-9]{12}$ ]] || { echo "refusing: expected account ID must be 12 digits" >&2; exit 1; }
[[ "$GPU_EC2_UBUNTU_AMI_ID" =~ ^ami-[0-9a-f]{8,17}$ ]] || { echo "refusing: GPU_EC2_UBUNTU_AMI_ID must be a valid AMI ID" >&2; exit 1; }
[[ "$GPU_EC2_EXPIRES_AT" =~ ^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]] || {
  echo "refusing: expiry must be an exact UTC timestamp ending in Z" >&2
  exit 1
}
python3 - "$GPU_EC2_EXPIRES_AT" <<'PY'
from datetime import datetime, timezone
import sys

expiry = datetime.fromisoformat(sys.argv[1].replace("Z", "+00:00"))
remaining = (expiry - datetime.now(timezone.utc)).total_seconds()
if not 0 < remaining <= 12 * 60 * 60:
    raise SystemExit("refusing: exact expiry must be in the future and no more than 12 hours away")
PY
case "$instance_type" in
  g6.xlarge) required_vcpus=4 ;;
  *) echo "refusing: this first infrastructure package permits only one g6.xlarge" >&2; exit 1 ;;
esac

account_id="$(aws sts get-caller-identity --query Account --output text)"
[[ "$account_id" == "$EXPECTED_AWS_ACCOUNT_ID" ]] || {
  echo "refusing: authenticated account does not match EXPECTED_AWS_ACCOUNT_ID" >&2
  exit 1
}

read -r image_owner image_name image_arch image_state < <(aws ec2 describe-images \
  --image-ids "$GPU_EC2_UBUNTU_AMI_ID" \
  --query 'Images[0].[OwnerId,Name,Architecture,State]' --output text)
[[ "$image_owner" == "099720109477" &&
   "$image_name" == ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-* &&
   "$image_arch" == "x86_64" &&
   "$image_state" == "available" ]] || {
  echo "refusing: AMI must be an available Canonical Ubuntu 24.04 amd64 server image" >&2
  exit 1
}

quota="$(aws service-quotas get-service-quota \
  --service-code ec2 --quota-code L-DB2E81BA \
  --query 'Quota.Value' --output text)"
awk -v have="$quota" -v need="$required_vcpus" 'BEGIN { if (have + 0 < need + 0) exit 1 }' || {
  echo "refusing: On-Demand G/VT quota is ${quota} vCPUs; ${required_vcpus} are required" >&2
  exit 1
}

offering="$(aws ec2 describe-instance-type-offerings \
  --location-type availability-zone \
  --filters "Name=instance-type,Values=${instance_type}" "Name=location,Values=${GPU_EC2_AZ}" \
  --query 'InstanceTypeOfferings[0].InstanceType' --output text)"
[[ "$offering" == "$instance_type" ]] || {
  echo "refusing: ${instance_type} is not listed in ${GPU_EC2_AZ}" >&2
  exit 1
}

existing="$(aws ec2 describe-instances \
  --filters "Name=tag:project,Values=${project}" "Name=tag:environment,Values=gpu-ec2" \
  --query 'Reservations[].Instances[?State.Name != `terminated`].InstanceId[]' --output text)"
if [[ -n "${GPU_EC2_MIGRATION_INSTANCE_ID:-}" ]]; then
  [[ "$GPU_EC2_MIGRATION_INSTANCE_ID" =~ ^i-[0-9a-f]{8,17}$ ]] || {
    echo "refusing: migration instance ID is invalid" >&2
    exit 1
  }
  [[ "$existing" == "$GPU_EC2_MIGRATION_INSTANCE_ID" ]] || {
    echo "refusing: migration requires exactly the one reviewed project GPU instance" >&2
    exit 1
  }
  [[ "${GPU_EC2_SOURCE_AZ:-}" =~ ^us-east-1[a-z]$ && "$GPU_EC2_SOURCE_AZ" != "$GPU_EC2_AZ" ]] || {
    echo "refusing: migration source and target AZs must be valid and different" >&2
    exit 1
  }
  live_instance="$(aws ec2 describe-instances --instance-ids "$GPU_EC2_MIGRATION_INSTANCE_ID" \
    --query 'Reservations[].Instances[].[State.Name,InstanceType,Placement.AvailabilityZone,Tags[?Key==`project`].Value|[0],Tags[?Key==`environment`].Value|[0]]' \
    --output text)"
  [[ "$live_instance" == $'stopped\tg6.xlarge\t'"$GPU_EC2_SOURCE_AZ"$'\t'"$project"$'\tgpu-ec2' ]] || {
    echo "refusing: the reviewed project instance must be stopped, single-L4, and in the recorded source AZ" >&2
    exit 1
  }
elif [[ -n "${GPU_EC2_RENEWAL_INSTANCE_ID:-}" ]]; then
  : "${GPU_EC2_CURRENT_EXPIRY_AT:?set the exact expiry currently on the instance}"
  [[ "$GPU_EC2_RENEWAL_INSTANCE_ID" =~ ^i-[0-9a-f]{8,17}$ ]] || {
    echo "refusing: renewal instance ID is invalid" >&2
    exit 1
  }
  [[ "$existing" == "$GPU_EC2_RENEWAL_INSTANCE_ID" ]] || {
    echo "refusing: expiry renewal requires exactly the one reviewed project GPU instance" >&2
    exit 1
  }
  live_instance="$(aws ec2 describe-instances --instance-ids "$GPU_EC2_RENEWAL_INSTANCE_ID" \
    --query 'Reservations[].Instances[].[State.Name,InstanceType,Placement.AvailabilityZone,Tags[?Key==`project`].Value|[0],Tags[?Key==`environment`].Value|[0],Tags[?Key==`expires_at`].Value|[0]]' \
    --output text)"
  [[ "$live_instance" == $'running\tg6.xlarge\t'"$GPU_EC2_AZ"$'\t'"$project"$'\tgpu-ec2\t'"$GPU_EC2_CURRENT_EXPIRY_AT" ]] || {
    echo "refusing: expiry renewal requires the reviewed running single-L4 instance in the planned zone" >&2
    exit 1
  }
else
  [[ -z "$existing" || "$existing" == "None" ]] || {
    echo "refusing: a non-terminated project GPU instance already exists; inspect it before any operation" >&2
    exit 1
  }
fi

bucket="${project}-tfstate-${EXPECTED_AWS_ACCOUNT_ID}"
table="${project}-pilot-terraform-locks"
aws s3api head-bucket --bucket "$bucket" >/dev/null
aws dynamodb describe-table --table-name "$table" --query 'Table.TableStatus' --output text >/dev/null
budget="${project}-pilot-monthly-cost"
python3 "$(dirname "${BASH_SOURCE[0]}")/gpu_ec2_budget_guard.py" \
  --account-id "$EXPECTED_AWS_ACCOUNT_ID" --region "$AWS_REGION" --budget-name "$budget"

echo "Read-only preflight passed for the expected account, Canonical Ubuntu AMI, region, quota, type offering, and repository guardrails."
echo "No quota request or cloud mutation was made. Instance capacity is not reserved by this check."
