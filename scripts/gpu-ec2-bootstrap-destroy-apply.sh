#!/usr/bin/env bash
set -euo pipefail

[[ "${GPU_EC2_BOOTSTRAP_CONFIRM:-}" == "destroy" ]] || {
  echo "refusing destroy: set GPU_EC2_BOOTSTRAP_CONFIRM=destroy after reviewing the exact plan and approving state-version deletion" >&2
  exit 1
}
: "${GPU_EC2_BOOTSTRAP_DESTROY_PLAN_SHA256:?set the reviewed bootstrap destroy-plan SHA-256}"

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gpu-ec2-bootstrap-common.sh"
bootstrap_common_init
[[ -d "$GPU_BOOTSTRAP_WORKDIR" ]] || {
  echo "refusing destroy: private bootstrap workspace is missing" >&2
  exit 1
}
plan_file="${GPU_EC2_BOOTSTRAP_DESTROY_PLAN_FILE:-$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy.tfplan}"
plan_file="$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve())' "$plan_file")"
python3 - "$GPU_BOOTSTRAP_WORKDIR" "$plan_file" <<'PY'
import pathlib
import sys

root, plan = map(pathlib.Path, sys.argv[1:])
try:
    plan.relative_to(root.resolve())
except ValueError as exc:
    raise SystemExit("refusing destroy: plan must remain in the private bootstrap workspace") from exc
if plan.is_symlink() or not plan.is_file():
    raise SystemExit("refusing destroy: private saved plan is missing or not a regular file")
PY
actual_digest="$(python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$plan_file")"
[[ "$actual_digest" == "$GPU_EC2_BOOTSTRAP_DESTROY_PLAN_SHA256" ]] || {
  echo "refusing destroy: saved-plan SHA-256 does not match the reviewed digest" >&2
  exit 1
}
bootstrap_verify_account
bootstrap_verify_local_backend
bootstrap_verify_local_state
backup="$GPU_BOOTSTRAP_ARTIFACT_DIR/gpu-ec2-bootstrap-${GPU_BOOTSTRAP_RUN_ID}-state-backup.json"
[[ -f "$backup" ]] || {
  echo "refusing destroy: private pre-migration state backup is missing" >&2
  exit 1
}
python3 - "$backup" <<'PY'
import pathlib
import stat
import sys

path = pathlib.Path(sys.argv[1])
if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) & 0o077:
    raise SystemExit("refusing destroy: Terraform state backup must be a private regular file")
PY
plan_json="$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-plan.json"
terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" show -json "$plan_file" >"$plan_json" 2>"$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-show.log" || {
  echo "refusing destroy: cannot inspect the private saved plan" >&2
  exit 1
}
chmod 600 "$plan_json"
EXPECTED_AWS_ACCOUNT_ID="$EXPECTED_AWS_ACCOUNT_ID" \
  python3 "$GPU_BOOTSTRAP_REPO_ROOT/scripts/gpu_ec2_bootstrap_plan_summary.py" \
  --destroy <"$plan_json"
bootstrap_assert_no_lock_items
bootstrap_verify_gpu_state_empty

inventory_file="$GPU_BOOTSTRAP_WORKDIR/state-version-inventory.json"
delete_file="$GPU_BOOTSTRAP_WORKDIR/state-version-delete.json"
delete_result="$GPU_BOOTSTRAP_WORKDIR/state-version-delete-result.json"
helper="$GPU_BOOTSTRAP_REPO_ROOT/scripts/gpu_ec2_bootstrap_state_versions.py"
version_count="$(bootstrap_verify_state_bucket_keys)"
python3 "$helper" \
  --allowed-key "bootstrap/us-east-1/terraform.tfstate" \
  --allowed-key "gpu-ec2/us-east-1/terraform.tfstate" \
  --allowed-key "bootstrap/us-east-1/terraform.tfstate.tflock" \
  --allowed-key "gpu-ec2/us-east-1/terraform.tfstate.tflock" \
  --delete-payload <"$inventory_file" >"$delete_file"
chmod 600 "$inventory_file" "$delete_file"
object_count="$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1], encoding="utf-8")).get("Objects", [])))' "$delete_file")"
if [[ "$object_count" != "0" ]]; then
  aws s3api delete-objects --bucket "$GPU_BOOTSTRAP_BUCKET" \
    --expected-bucket-owner "$EXPECTED_AWS_ACCOUNT_ID" --region "$AWS_REGION" \
    --delete "file://${delete_file}" >"$delete_result" || {
      echo "state-version deletion failed; inspect private response and reconcile before retrying" >&2
      exit 1
    }
  python3 "$helper" \
    --allowed-key "bootstrap/us-east-1/terraform.tfstate" \
    --allowed-key "gpu-ec2/us-east-1/terraform.tfstate" \
    --allowed-key "bootstrap/us-east-1/terraform.tfstate.tflock" \
    --allowed-key "gpu-ec2/us-east-1/terraform.tfstate.tflock" \
    --expected-delete-payload "$delete_file" \
    --verify-delete-result <"$delete_result"
fi
aws s3api list-object-versions --bucket "$GPU_BOOTSTRAP_BUCKET" \
  --expected-bucket-owner "$EXPECTED_AWS_ACCOUNT_ID" --region "$AWS_REGION" \
  --output json >"$inventory_file" || {
    echo "refusing destroy: cannot verify removal of the project state versions" >&2
    exit 1
  }
python3 "$helper" \
  --allowed-key "bootstrap/us-east-1/terraform.tfstate" \
  --allowed-key "gpu-ec2/us-east-1/terraform.tfstate" \
  --allowed-key "bootstrap/us-east-1/terraform.tfstate.tflock" \
  --allowed-key "gpu-ec2/us-east-1/terraform.tfstate.tflock" \
  --verify-empty <"$inventory_file"
echo "Verified and removed $version_count versioned state object(s) and delete marker(s)."

apply_log="$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-apply.log"
terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" apply -input=false "$plan_file" >"$apply_log" 2>&1 || {
  echo "bootstrap teardown failed or is uncertain; inspect private state and log before retrying: $apply_log" >&2
  exit 1
}
bootstrap_verify_local_state_empty
bootstrap_assert_resources_absent
echo "Bootstrap teardown completed; state versions, S3 bucket, lock table, and project Budget are absent."
echo "Private recovery state backup remains at $backup. Review and handle it only under the approved retention process."
echo "Apply log: $apply_log"
