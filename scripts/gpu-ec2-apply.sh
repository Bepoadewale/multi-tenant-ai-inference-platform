#!/usr/bin/env bash
set -euo pipefail

[[ "${GPU_EC2_CONFIRM:-}" == "apply" ]] || {
  echo "refusing apply: set GPU_EC2_CONFIRM=apply only after reviewing the exact saved plan" >&2
  exit 1
}
: "${EXPECTED_AWS_ACCOUNT_ID:?set EXPECTED_AWS_ACCOUNT_ID}"
: "${GPU_EC2_AZ:?set GPU_EC2_AZ}"
: "${GPU_EC2_UBUNTU_AMI_ID:?set the same reviewed Canonical Ubuntu AMI ID used to plan}"
: "${GPU_EC2_EXPIRES_AT:?set the exact UTC expiry}"
: "${GPU_EC2_PLAN_SHA256:?set the reviewed saved-plan SHA-256}"

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
plan_file="${GPU_EC2_PLAN_FILE:-$root/.local/gpu-ec2.tfplan}"
plan_file="$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve())' "$plan_file")"
[[ -f "$plan_file" ]] || { echo "refusing apply: saved plan does not exist" >&2; exit 1; }
actual="$(python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$plan_file")"
[[ "$actual" == "$GPU_EC2_PLAN_SHA256" ]] || {
  echo "refusing apply: saved plan checksum does not match the reviewed checksum" >&2
  exit 1
}

export AWS_PROFILE="${AWS_PROFILE:-ai-platform-pilot-key}"
export AWS_REGION="${AWS_REGION:-us-east-1}"
export GPU_EC2_INSTANCE_TYPE="g6.xlarge"
"$root/scripts/gpu-ec2-preflight.sh"
terraform_root="$root/infrastructure/terraform/environments/gpu-ec2"
terraform -chdir="$terraform_root" show -json "$plan_file" |
  GPU_EC2_UBUNTU_AMI_ID="$GPU_EC2_UBUNTU_AMI_ID" \
    GPU_EC2_AZ="$GPU_EC2_AZ" \
    GPU_EC2_EXPIRES_AT="$GPU_EC2_EXPIRES_AT" \
    GPU_EC2_CURRENT_EXPIRY_AT="${GPU_EC2_CURRENT_EXPIRY_AT:-}" \
    python3 "$root/scripts/gpu_ec2_plan_summary.py" --mode "${GPU_EC2_PLAN_MODE:-initial}"

umask 077
run_id="${GPU_TERRAFORM_RUN_ID:-$(date -u +%Y%m%dT%H%M%SZ)-gpu-${GPU_EC2_PLAN_MODE:-initial}-apply}"
[[ "$run_id" =~ ^[0-9]{8}T[0-9]{6}Z-gpu-[a-z-]+-apply$ ]] || {
  echo "refusing apply: GPU_TERRAFORM_RUN_ID must use YYYYMMDDTHHMMSSZ-gpu-<mode>-apply" >&2
  exit 1
}
run_dir="$root/.local/terraform-runs/$run_id"
mkdir -p "$root/.local/terraform-runs"
mkdir -m 700 "$run_dir" || {
  echo "refusing apply: Terraform run ID already exists; inspect it before retrying" >&2
  exit 1
}
log_file="$run_dir/apply.log"
python3 - "$run_dir/run.json" "$run_id" "$terraform_root" "$plan_file" "$actual" "$log_file" <<'PY'
import json, sys
path, run_id, root, plan, digest, log = sys.argv[1:]
with open(path, "w", encoding="utf-8") as output:
    json.dump({"run_id": run_id, "root": root, "pid": None, "plan": plan,
               "plan_sha256": digest, "log": log, "status": "starting"}, output)
    output.write("\n")
PY
terraform -chdir="$terraform_root" apply -input=false "$plan_file" >"$log_file" 2>&1 &
terraform_pid=$!
python3 - "$run_dir/run.json" "$terraform_pid" <<'PY'
import json, sys
path, pid = sys.argv[1:]
with open(path, encoding="utf-8") as source:
    record = json.load(source)
record.update(pid=int(pid), status="running")
with open(path, "w", encoding="utf-8") as output:
    json.dump(record, output)
    output.write("\n")
PY
echo "Terraform run ID: $run_id"
echo "Terraform root: $terraform_root"
echo "Terraform PID: $terraform_pid"
echo "Terraform log: $log_file"
echo "Terraform run record: $run_dir/run.json"
while kill -0 "$terraform_pid" 2>/dev/null; do sleep 300; done
if wait "$terraform_pid"; then
  python3 - "$run_dir/run.json" <<'PY'
import json, sys
path = sys.argv[1]
with open(path, encoding="utf-8") as source:
    record = json.load(source)
record.update(status="succeeded")
with open(path, "w", encoding="utf-8") as output:
    json.dump(record, output)
    output.write("\n")
PY
  cat "$log_file"
else
  result=$?
  python3 - "$run_dir/run.json" <<'PY'
import json, sys
path = sys.argv[1]
with open(path, encoding="utf-8") as source:
    record = json.load(source)
record.update(status="failed_or_uncertain")
with open(path, "w", encoding="utf-8") as output:
    json.dump(record, output)
    output.write("\n")
PY
  cat "$log_file" >&2
  echo "Terraform apply failed or has an uncertain outcome; reconcile remote state and AWS before retrying." >&2
  exit "$result"
fi
