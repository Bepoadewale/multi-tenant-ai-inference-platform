#!/usr/bin/env bash

gpu_migration_init() {
  set -euo pipefail
  umask 077
  local scripts_dir terraform_root state_bucket state_key lock_table

  scripts_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  GPU_MIGRATION_ROOT="$(cd "$scripts_dir/.." && pwd)"
  GPU_TERRAFORM_ROOT="$GPU_MIGRATION_ROOT/infrastructure/terraform/environments/gpu-ec2"
  export AWS_PROFILE="${AWS_PROFILE:-ai-platform-pilot-key}"
  export AWS_REGION="${AWS_REGION:-us-east-1}"
  export AWS_SDK_LOAD_CONFIG=true
  export GPU_EC2_INSTANCE_TYPE="g6.xlarge"
  : "${EXPECTED_AWS_ACCOUNT_ID:?set EXPECTED_AWS_ACCOUNT_ID}"
  : "${GPU_EC2_SOURCE_AZ:?set the recorded source AZ}"
  : "${GPU_EC2_AZ:?set an offered target AZ}"
  : "${GPU_EC2_UBUNTU_AMI_ID:?set the reviewed Canonical Ubuntu AMI ID}"
  : "${GPU_EC2_EXPIRES_AT:?set the exact existing UTC expiry}"
  [[ "$AWS_REGION" == "us-east-1" && "$EXPECTED_AWS_ACCOUNT_ID" =~ ^[0-9]{12}$ ]] || {
    echo "refusing: migration is restricted to the reviewed account in us-east-1" >&2
    return 1
  }
  [[ "$GPU_EC2_SOURCE_AZ" =~ ^us-east-1[a-z]$ && "$GPU_EC2_AZ" =~ ^us-east-1[a-z]$ && "$GPU_EC2_SOURCE_AZ" != "$GPU_EC2_AZ" ]] || {
    echo "refusing: source and target must be different us-east-1 AZs" >&2
    return 1
  }

  local account_id
  account_id="$(aws sts get-caller-identity --query Account --output text)"
  [[ "$account_id" == "$EXPECTED_AWS_ACCOUNT_ID" ]] || {
    echo "refusing: authenticated AWS account does not match the reviewed account" >&2
    return 1
  }

  GPU_MIGRATION_RUN_ID="${GPU_EC2_MIGRATION_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)}"
  [[ "$GPU_MIGRATION_RUN_ID" =~ ^[0-9]{8}T[0-9]{6}Z$ ]] || {
    echo "refusing: GPU_EC2_MIGRATION_RUN_ID must use YYYYMMDDTHHMMSSZ" >&2
    return 1
  }
  GPU_MIGRATION_ARTIFACT_DIR="${GPU_EC2_MIGRATION_ARTIFACT_DIR:-$GPU_MIGRATION_ROOT/.local/terraform-runs}"
  GPU_MIGRATION_ARTIFACT_DIR="$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve())' "$GPU_MIGRATION_ARTIFACT_DIR")"
  mkdir -p "$GPU_MIGRATION_ARTIFACT_DIR"
  GPU_MIGRATION_RUN_DIR="$GPU_MIGRATION_ARTIFACT_DIR/$GPU_MIGRATION_RUN_ID-az-migration"
  GPU_MIGRATION_PLAN="$GPU_MIGRATION_ROOT/.local/gpu-ec2-migration-$GPU_MIGRATION_RUN_ID.tfplan"
  mkdir -p "$GPU_MIGRATION_ROOT/.local"
  if [[ "${GPU_EC2_MIGRATION_APPLY:-}" == "true" ]]; then
    [[ -d "$GPU_MIGRATION_RUN_DIR" && -f "$GPU_MIGRATION_PLAN" && -f "$GPU_MIGRATION_RUN_DIR/run.json" ]] || {
      echo "refusing: exact migration run artifacts are missing; do not create a replacement plan implicitly" >&2
      return 1
    }
  else
    [[ ! -e "$GPU_MIGRATION_RUN_DIR" && ! -e "$GPU_MIGRATION_PLAN" ]] || {
      echo "refusing: migration run ID already has private artifacts; reconcile before retrying" >&2
      return 1
    }
    mkdir -m 700 "$GPU_MIGRATION_RUN_DIR"
  fi
  GPU_MIGRATION_LOG="$GPU_MIGRATION_RUN_DIR/apply.log"
  state_bucket="multi-tenant-ai-inference-platform-tfstate-${EXPECTED_AWS_ACCOUNT_ID}"
  lock_table="multi-tenant-ai-inference-platform-pilot-terraform-locks"
  state_key="gpu-ec2/us-east-1/terraform.tfstate"
  terraform -chdir="$GPU_TERRAFORM_ROOT" init -reconfigure -input=false \
    -backend-config="bucket=$state_bucket" \
    -backend-config="key=$state_key" \
    -backend-config="region=$AWS_REGION" \
    -backend-config="dynamodb_table=$lock_table" \
    -backend-config="encrypt=true" \
    -backend-config="use_lockfile=true" >"$GPU_MIGRATION_RUN_DIR/init.log" 2>&1 || {
      echo "refusing: Terraform remote-state initialization failed; inspect the private run log" >&2
      return 1
    }

  local state_fields
  state_fields="$(terraform -chdir="$GPU_TERRAFORM_ROOT" show -json 2>"$GPU_MIGRATION_RUN_DIR/state.log" |
    python3 -c 'import json,sys; x=json.load(sys.stdin); r=x.get("values",{}).get("root_module",{}).get("resources",[]); a=[v for v in r if v.get("address")=="aws_instance.gpu"]; assert len(a)==1, "expected one GPU instance in remote state"; v=a[0]["values"]; t=v.get("tags") or {}; print("\t".join([v.get("id",""),v.get("availability_zone",""),v.get("ami",""),v.get("instance_type",""),t.get("expires_at","")]))')" || {
      echo "refusing: remote state does not contain exactly one readable project GPU instance" >&2
      return 1
    }
  IFS=$'\t' read -r GPU_MIGRATION_INSTANCE_ID GPU_MIGRATION_STATE_AZ GPU_MIGRATION_STATE_AMI GPU_MIGRATION_STATE_TYPE GPU_MIGRATION_STATE_EXPIRY <<<"$state_fields"
  [[ "$GPU_MIGRATION_INSTANCE_ID" =~ ^i-[0-9a-f]{8,17}$ && "$GPU_MIGRATION_STATE_AZ" == "$GPU_EC2_SOURCE_AZ" && "$GPU_MIGRATION_STATE_AMI" == "$GPU_EC2_UBUNTU_AMI_ID" && "$GPU_MIGRATION_STATE_TYPE" == "g6.xlarge" && "$GPU_MIGRATION_STATE_EXPIRY" == "$GPU_EC2_EXPIRES_AT" ]] || {
    echo "refusing: remote state does not match the recorded instance, AMI, source AZ, type, and existing expiry" >&2
    return 1
  }
  export GPU_EC2_MIGRATION_INSTANCE_ID="$GPU_MIGRATION_INSTANCE_ID"
  export GPU_EC2_SOURCE_AZ
  "$GPU_MIGRATION_ROOT/scripts/gpu-ec2-preflight.sh"
}

gpu_migration_validate_saved_plan() {
  terraform -chdir="$GPU_TERRAFORM_ROOT" show -json "$GPU_MIGRATION_PLAN" 2>"$GPU_MIGRATION_RUN_DIR/show.log" |
    python3 "$GPU_MIGRATION_ROOT/scripts/gpu_ec2_migration_summary.py" \
      --ami "$GPU_EC2_UBUNTU_AMI_ID" \
      --source-az "$GPU_EC2_SOURCE_AZ" \
      --target-az "$GPU_EC2_AZ" \
      --expiry "$GPU_EC2_EXPIRES_AT" \
      --source-instance-id "$GPU_MIGRATION_INSTANCE_ID"
}
