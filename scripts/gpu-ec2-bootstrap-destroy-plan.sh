#!/usr/bin/env bash
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gpu-ec2-bootstrap-common.sh"
bootstrap_common_init
[[ -d "$GPU_BOOTSTRAP_WORKDIR" ]] || {
  echo "refusing: private bootstrap workspace is missing" >&2
  exit 1
}
bootstrap_verify_account
bootstrap_verify_local_backend
bootstrap_verify_local_state
backup="$GPU_BOOTSTRAP_ARTIFACT_DIR/gpu-ec2-bootstrap-${GPU_BOOTSTRAP_RUN_ID}-state-backup.json"
[[ -f "$backup" ]] || {
  echo "refusing: private pre-migration state backup is missing" >&2
  exit 1
}
python3 - "$backup" <<'PY'
import pathlib
import stat
import sys

path = pathlib.Path(sys.argv[1])
if path.is_symlink() or stat.S_IMODE(path.stat().st_mode) & 0o077:
    raise SystemExit("refusing: Terraform state backup must be a private regular file")
PY
bootstrap_verify_local_state
bootstrap_assert_no_lock_items
bootstrap_verify_gpu_state_empty
version_count="$(bootstrap_verify_state_bucket_keys)"

plan_file="${GPU_EC2_BOOTSTRAP_DESTROY_PLAN_FILE:-$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy.tfplan}"
plan_file="$(python3 -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve())' "$plan_file")"
python3 - "$GPU_BOOTSTRAP_WORKDIR" "$plan_file" <<'PY'
import pathlib
import sys

root, plan = map(pathlib.Path, sys.argv[1:])
try:
    plan.relative_to(root.resolve())
except ValueError as exc:
    raise SystemExit("refusing: destroy plan must remain in the private bootstrap workspace") from exc
if plan.exists():
    raise SystemExit("refusing: destroy plan path already exists; choose a new private plan path")
PY
mkdir -p "$(dirname "$plan_file")"
chmod 700 "$(dirname "$plan_file")"
plan_log="$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-plan.log"
terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" plan -destroy -input=false \
  -var="expected_account_id=${EXPECTED_AWS_ACCOUNT_ID}" \
  -var='budget_alert_email=teardown@example.invalid' \
  -out="$plan_file" >"$plan_log" 2>&1 || {
    echo "bootstrap destroy planning failed; inspect the private log at $plan_log" >&2
    exit 1
  }
plan_json="$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-plan.json"
terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" show -json "$plan_file" >"$plan_json" 2>"$GPU_BOOTSTRAP_WORKDIR/bootstrap-destroy-show.log" || {
  echo "refusing: cannot inspect the private destroy plan" >&2
  exit 1
}
chmod 600 "$plan_json"
EXPECTED_AWS_ACCOUNT_ID="$EXPECTED_AWS_ACCOUNT_ID" \
  python3 "$GPU_BOOTSTRAP_REPO_ROOT/scripts/gpu_ec2_bootstrap_plan_summary.py" \
  --destroy <"$plan_json"
digest="$(python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$plan_file")"
echo "Run ID: $GPU_BOOTSTRAP_RUN_ID"
echo "Destroy plan SHA-256: $digest"
echo "Private destroy plan: $plan_file"
echo "Versioned state objects and delete markers reviewed: $version_count"
echo "No AWS resource was deleted. Review this exact plan and approve state-version deletion plus bootstrap teardown separately."
