#!/usr/bin/env bash
set -euo pipefail

source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gpu-ec2-bootstrap-common.sh"
bootstrap_common_init
[[ "${GPU_EC2_BOOTSTRAP_CONFIRM:-}" == "migrate-local" ]] || {
  echo "refusing state migration: set GPU_EC2_BOOTSTRAP_CONFIRM=migrate-local after approving final teardown" >&2
  exit 1
}
[[ -d "$GPU_BOOTSTRAP_WORKDIR" ]] || {
  echo "refusing state migration: private bootstrap workspace is missing" >&2
  exit 1
}
bootstrap_verify_account
bootstrap_verify_local_state
bootstrap_assert_no_lock_items
bootstrap_verify_gpu_state_empty

backup="$GPU_BOOTSTRAP_ARTIFACT_DIR/gpu-ec2-bootstrap-${GPU_BOOTSTRAP_RUN_ID}-state-backup.json"
[[ ! -L "$backup" ]] || {
  echo "refusing state migration: private state backup path must not be a symlink" >&2
  exit 1
}
if [[ ! -e "$backup" ]]; then
  terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" state pull >"$backup" 2>"$GPU_BOOTSTRAP_WORKDIR/state-backup.log" || {
    echo "refusing state migration: cannot create the private state backup" >&2
    exit 1
  }
  chmod 600 "$backup"
fi
python3 - "$backup" <<'PY'
import json
import pathlib
import stat
import sys

path = pathlib.Path(sys.argv[1])
if not path.is_file() or stat.S_IMODE(path.stat().st_mode) & 0o077:
    raise SystemExit("refusing: state backup must be a private regular file")
try:
    payload = json.loads(path.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    raise SystemExit("refusing: private state backup is missing or malformed") from exc
if not isinstance(payload, dict) or not isinstance(payload.get("resources"), list):
    raise SystemExit("refusing: private state backup is not a Terraform state document")
PY

backend_metadata="$GPU_BOOTSTRAP_WORKDIR/.terraform/terraform.tfstate"
backend_type="$(python3 - "$backend_metadata" <<'PY'
import json
import pathlib
import sys

try:
    print(json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))["backend"]["type"])
except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
    raise SystemExit("refusing: cannot determine the initialized bootstrap backend") from exc
PY
)"

if [[ "$backend_type" == "s3" ]]; then
  python3 - "$GPU_BOOTSTRAP_WORKDIR/versions.tf" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
content = path.read_text(encoding="utf-8")
source = 'backend "s3" {}'
target = 'backend "local" { path = "terraform.tfstate" }'
if content.count(source) != 1:
    raise SystemExit("refusing: expected exactly one partial S3 backend declaration")
path.write_text(content.replace(source, target), encoding="utf-8")
PY
  terraform -chdir="$GPU_BOOTSTRAP_WORKDIR" init -migrate-state -force-copy -input=false \
    >"$GPU_BOOTSTRAP_WORKDIR/local-state-migration.log" 2>&1 || {
      echo "state migration failed or has an uncertain outcome; inspect the private log before retrying" >&2
      exit 1
    }
elif [[ "$backend_type" != "local" ]]; then
  echo "refusing state migration: initialized backend is neither the reviewed S3 nor local backend" >&2
  exit 1
fi

bootstrap_verify_local_backend
bootstrap_verify_local_state
bootstrap_assert_no_lock_items
bootstrap_verify_gpu_state_empty
bootstrap_verify_state_bucket_keys >/dev/null
echo "Bootstrap state is local, the private backup is permission-restricted, and the reviewed remote keys contain no unexpected objects."
echo "Private state backup: $backup"
echo "No AWS infrastructure was deleted. Review and separately approve the bootstrap destroy plan before continuing."
