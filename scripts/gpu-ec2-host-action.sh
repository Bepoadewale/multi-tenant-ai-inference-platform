#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
profile="${repo_root}/deployments/single-gpu"
identity_guard=(python3 "${repo_root}/scripts/gpu_ec2_host_guard.py")
l4_guard=(python3 "${repo_root}/scripts/gpu_ec2_host_guard.py" --require-l4)

require_confirmation() {
  local variable="$1" expected="$2"
  [[ "${!variable:-}" == "$expected" ]] || {
    echo "refusing host operation: set ${variable}=${expected} after reviewing the runbook" >&2
    exit 1
  }
}

verify_expiry() {
  local expiry="${GPU_EC2_EXPIRES_AT:-}"
  [[ "$expiry" =~ ^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$ ]] || {
    echo "refusing host operation: GPU_EC2_EXPIRES_AT must be exact UTC RFC3339 ending in Z" >&2
    exit 1
  }
  python3 - "$expiry" <<'PY'
from datetime import datetime, timezone
import sys

expiry = datetime.fromisoformat(sys.argv[1].replace("Z", "+00:00"))
remaining = (expiry - datetime.now(timezone.utc)).total_seconds()
if not 0 < remaining <= 12 * 60 * 60:
    raise SystemExit("refusing: guest expiry must be in the future and within 12 hours")
PY
}

compose() {
  docker compose --env-file "${profile}/.env" -f "${profile}/compose.yaml" "$@"
}

case "${1:-}" in
  configure)
    require_confirmation GPU_EC2_CONFIGURE_CONFIRM apply
    : "${GPU_EC2_EXPIRES_AT:?set the reviewed exact UTC expiry}"
    verify_expiry
    "${identity_guard[@]}"
    ansible_dir="${repo_root}/infrastructure/ansible"
    ansible="${ansible_dir}/.venv/bin/ansible-playbook"
    [[ -x "$ansible" ]] || { echo "missing pinned Ansible environment; follow infrastructure/ansible/README.md" >&2; exit 1; }
    cd "$ansible_dir"
    timeout 90m env ANSIBLE_CONFIG=ansible.cfg "$ansible" playbooks/configure-gpu-host.yml \
      --extra-vars "gpu_lab_expires_at=${GPU_EC2_EXPIRES_AT}"
    ;;
  renew-expiry)
    require_confirmation GPU_EC2_RENEW_EXPIRY_CONFIRM renew
    : "${GPU_EC2_EXPIRES_AT:?set the reviewed exact UTC expiry}"
    verify_expiry
    "${l4_guard[@]}"
    ansible_dir="${repo_root}/infrastructure/ansible"
    ansible="${ansible_dir}/.venv/bin/ansible-playbook"
    [[ -x "$ansible" ]] || { echo "missing pinned Ansible environment; follow infrastructure/ansible/README.md" >&2; exit 1; }
    cd "$ansible_dir"
    timeout 5m env ANSIBLE_CONFIG=ansible.cfg "$ansible" playbooks/renew-gpu-expiry.yml \
      --extra-vars "gpu_lab_expires_at=${GPU_EC2_EXPIRES_AT}"
    ;;
  deploy)
    require_confirmation GPU_EC2_DEPLOY_CONFIRM deploy
    [[ "${EUID}" -eq 0 ]] || { echo "run Compose from a root shell; Docker socket access is root-level" >&2; exit 1; }
    "${l4_guard[@]}"
    python3 "${repo_root}/scripts/gpu_ec2_deploy_preflight.py" "${profile}/.env"
    compose config --quiet
    if ! timeout 45m docker compose --env-file "${profile}/.env" \
      -f "${profile}/compose.yaml" up --build --detach; then
      compose stop vllm gateway-1 gateway-2 >/dev/null 2>&1 || true
      echo "Compose build or startup failed or exceeded 45 minutes; inference services were stopped" >&2
      exit 1
    fi
    if ! python3 "${repo_root}/scripts/gpu_ec2_smoke.py" --readiness-only --wait-seconds 1200; then
      compose stop vllm gateway-1 gateway-2
      echo "inference readiness timed out; inference services were stopped for cost control" >&2
      exit 1
    fi
    ;;
  evaluate)
    require_confirmation GPU_EC2_EVALUATE_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the Docker evaluation from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    timeout 20m docker compose --env-file "${profile}/.env" \
      -f "${profile}/compose.yaml" --profile gpu-evaluation run --build --rm -T evaluator
    ;;
  release-rejection)
    require_confirmation GPU_EC2_RELEASE_REJECTION_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the release API rejection check from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    : "${GPU_EVALUATION_RUN_ID:?set the failed MLflow evaluation run ID}"
    report="${GPU_EVALUATION_REPORT:-/var/tmp/gpu-lab/evaluation/${GPU_EVALUATION_RUN_ID}.json}"
    timeout 45s python3 "${repo_root}/scripts/gpu_ec2_release_rejection.py" \
      --evaluation-run-id "${GPU_EVALUATION_RUN_ID}" --report "${report}"
    ;;
  tenant-concurrency)
    require_confirmation GPU_EC2_TENANT_CONCURRENCY_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the bounded tenant drill from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    timeout 2m python3 "${repo_root}/scripts/gpu_ec2_tenant_concurrency.py"
    ;;
  noisy-tenant)
    require_confirmation GPU_EC2_NOISY_TENANT_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the bounded noisy-tenant drill from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    timeout 3m python3 "${repo_root}/scripts/gpu_ec2_noisy_tenant.py"
    ;;
  gateway-failover)
    require_confirmation GPU_EC2_GATEWAY_FAILOVER_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the gateway recovery drill from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    timeout 3m python3 "${repo_root}/scripts/gpu_ec2_gateway_failover.py"
    ;;
  retry-amplification)
    require_confirmation GPU_EC2_RETRY_AMPLIFICATION_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the bounded retry drill from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    timeout 8m python3 "${repo_root}/scripts/gpu_ec2_retry_amplification.py"
    ;;
  gpu-visibility)
    require_confirmation GPU_EC2_GPU_VISIBILITY_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the container visibility drill from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    PYTHONPATH="${repo_root}" timeout 3m python3 "${repo_root}/scripts/gpu_ec2_container_gpu_visibility.py"
    ;;
  benchmark)
    require_confirmation GPU_EC2_BENCHMARK_CONFIRM run
    [[ "${EUID}" -eq 0 ]] || { echo "run the Docker benchmark from a root shell" >&2; exit 1; }
    "${l4_guard[@]}"
    max_minutes="${GPU_EC2_BENCHMARK_MAX_MINUTES:-60}"
    [[ "$max_minutes" =~ ^[0-9]+$ ]] && (( max_minutes >= 1 && max_minutes <= 120 )) || {
      echo "GPU_EC2_BENCHMARK_MAX_MINUTES must be an integer from 1 to 120" >&2
      exit 1
    }
    GPU_BENCHMARK_MAX_RUNTIME_MINUTES="$max_minutes" timeout "$((max_minutes + 10))m" \
      make -C "$repo_root" gpu-benchmark
    make -C "$repo_root" gpu-gateway-benchmark
    ;;
  *)
    echo "usage: $0 {configure|renew-expiry|deploy|evaluate|release-rejection|benchmark|tenant-concurrency|noisy-tenant|gateway-failover|retry-amplification|gpu-visibility}" >&2
    exit 2
    ;;
esac
