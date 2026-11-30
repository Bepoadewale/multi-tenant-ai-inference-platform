#!/usr/bin/env bash
set -euo pipefail
[[ "${GPU_EC2_MIGRATION_CONFIRM:-}" == "migrate" ]] || {
  echo "refusing: set GPU_EC2_MIGRATION_CONFIRM=migrate only after reviewing the exact saved plan" >&2
  exit 1
}
: "${GPU_EC2_MIGRATION_PLAN_SHA256:?set the exact reviewed saved-plan SHA-256}"
: "${GPU_EC2_MIGRATION_RUN_ID:?set the plan's exact UTC run ID}"
export GPU_EC2_MIGRATION_APPLY=true
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gpu-ec2-migration-common.sh"
gpu_migration_init

actual_digest="$(python3 -c 'import hashlib,pathlib,sys; print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())' "$GPU_MIGRATION_PLAN")"
[[ "$actual_digest" == "$GPU_EC2_MIGRATION_PLAN_SHA256" ]] || {
  echo "refusing: saved plan SHA-256 differs from the reviewed digest" >&2
  exit 1
}
recorded="$(python3 - "$GPU_MIGRATION_RUN_DIR/run.json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    value = json.load(source)
print(value.get("plan_sha256", ""))
PY
)"
[[ "$recorded" == "$actual_digest" ]] || {
  echo "refusing: private run record does not bind this saved plan to its reviewed digest" >&2
  exit 1
}
gpu_migration_validate_saved_plan

terraform_pid=""
terraform -chdir="$GPU_TERRAFORM_ROOT" apply -input=false "$GPU_MIGRATION_PLAN" >"$GPU_MIGRATION_RUN_DIR/apply.log" 2>&1 &
terraform_pid=$!
python3 - "$GPU_MIGRATION_RUN_DIR/run.json" "$terraform_pid" "$GPU_TERRAFORM_ROOT" "$GPU_MIGRATION_RUN_ID" "$GPU_MIGRATION_PLAN" "$actual_digest" <<'PY'
import json, os, sys
path, pid, root, run_id, plan, digest = sys.argv[1:]
with open(path, encoding="utf-8") as source:
    record = json.load(source)
record.update({
    "pid": int(pid),
    "root": root,
    "apply_log": os.path.join(os.path.dirname(path), "apply.log"),
    "plan": plan,
    "plan_sha256": digest,
})
with open(path, "w", encoding="utf-8") as target:
    json.dump(record, target, sort_keys=True)
    target.write("\n")
PY
echo "Terraform migration PID: $terraform_pid"
echo "Terraform root: $GPU_TERRAFORM_ROOT"
echo "Apply log: $GPU_MIGRATION_RUN_DIR/apply.log"
echo "Run record: $GPU_MIGRATION_RUN_DIR/run.json"
while kill -0 "$terraform_pid" 2>/dev/null; do
  sleep 5
done
if wait "$terraform_pid"; then
  echo "Terraform AZ migration completed. Reconcile the new instance, SSM state, expiry, and remote state before starting GPU work."
else
  echo "Terraform AZ migration failed or has an uncertain outcome. Do not retry; reconcile the AWS instance inventory and remote state first." >&2
  exit 1
fi
