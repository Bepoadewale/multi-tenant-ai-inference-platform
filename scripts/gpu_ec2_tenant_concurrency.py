"""Exercise research-tenant concurrency across both gateways on the single L4."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gpu_ec2_host_guard import verify_host  # noqa: E402

TOKEN_FILE = ROOT / ".local/identity/tokens.json"
COMPOSE_FILE = ROOT / "deployments/single-gpu/compose.yaml"
ENV_FILE = ROOT / "deployments/single-gpu/.env"
TENANT_ID = "research"
TENANT_KEY = "research"
GATEWAYS = (8081, 8082)
LEASE_KEY = f"inference:{{{TENANT_ID}}}:active-leases"
RESERVATION_KEY = f"inference:{{{TENANT_ID}}}:reservations"
QUEUE_KEY = f"inference:{{{TENANT_ID}}}:queued"
CAPACITY_POOL_KEY = "inference:capacity:{single-l4-logical}:allocated"
CAPACITY_TENANT_KEY = f"inference:capacity:{{single-l4-logical}}:tenant:{TENANT_ID}:allocated"
CAPACITY_QUEUE_KEY = "inference:capacity:{single-l4-logical}:queued"


def _token(path: Path) -> str:
    if stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError("tenant token file must have mode 0600")
    value = json.loads(path.read_text(encoding="utf-8")).get(TENANT_KEY)
    if not isinstance(value, str) or not value:
        raise ValueError("tenant token file is missing the research test identity")
    return value


def _http(port: int, path: str, *, token: str | None = None, body: dict | None = None):
    encoded = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if encoded is not None:
        headers["Content-Type"] = "application/json"
    request = Request(
        f"http://127.0.0.1:{port}{path}",
        data=encoded,
        headers=headers,
        method="POST" if encoded is not None else "GET",
    )
    try:
        with urlopen(request, timeout=35) as response:
            maximum_bytes = 2 * 1024 * 1024 if path == "/metrics" else 16 * 1024
            payload = _read_bounded(response, maximum_bytes)
            return response.status, payload
    except HTTPError as error:
        return error.code, error.read(4096)


def _read_bounded(response, maximum_bytes: int) -> bytes:
    payload = response.read(maximum_bytes + 1)
    if len(payload) > maximum_bytes:
        raise RuntimeError(f"bounded response exceeded {maximum_bytes} bytes")
    return payload


def _redis_counts(compose_file: Path, env_file: Path) -> dict[str, int]:
    commands = {
        "active_leases": ("ZCARD", LEASE_KEY),
        "reservations": ("HLEN", RESERVATION_KEY),
        "queued": ("GET", QUEUE_KEY),
        "capacity_pool_allocated": ("GET", CAPACITY_POOL_KEY),
        "capacity_tenant_allocated": ("GET", CAPACITY_TENANT_KEY),
        "capacity_queued": ("GET", CAPACITY_QUEUE_KEY),
    }
    counts = {}
    for name, args in commands.items():
        result = subprocess.run(
            [
                "docker", "compose", "--env-file", str(env_file), "-f", str(compose_file),
                "exec", "-T", "redis", "redis-cli", "--raw", *args,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        raw = result.stdout.strip()
        counts[name] = int(raw) if raw else 0
    return counts


def _active_count(port: int) -> int:
    status, payload = _http(port, "/metrics")
    if status != 200:
        raise RuntimeError("gateway metrics endpoint did not return HTTP 200")
    pattern = re.compile(
        rf'^inference_gateway_active_requests\{{tenant="{re.escape(TENANT_ID)}"\}}\s+'
        r"([0-9.eE+-]+)$",
        re.MULTILINE,
    )
    match = pattern.search(payload.decode("utf-8", errors="replace"))
    return int(float(match.group(1))) if match else 0


def _counts_are_clear(redis_counts: dict[str, int], active_counts: list[int]) -> bool:
    return not any(redis_counts.values()) and not any(active_counts)


def _wait_clear(compose_file: Path, env_file: Path, timeout_seconds: float = 15) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_redis: dict[str, int] = {}
    last_active: list[int] = []
    while time.monotonic() < deadline:
        last_redis = _redis_counts(compose_file, env_file)
        last_active = [_active_count(port) for port in GATEWAYS]
        if _counts_are_clear(last_redis, last_active):
            return
        time.sleep(0.1)
    raise RuntimeError(
        "tenant admission state did not clear after both requests "
        f"(redis={last_redis}, gateway_active={last_active})"
    )


def _result_summary(result: tuple[int, bytes]) -> dict[str, object]:
    status, payload = result
    summary: dict[str, object] = {"status": status}
    if status == 200:
        try:
            response = json.loads(payload)
        except json.JSONDecodeError as error:
            raise RuntimeError("admitted inference returned invalid JSON") from error
        usage = response.get("usage", {})
        summary["total_tokens"] = usage.get("total_tokens")
        if response.get("x_backend") != "vllm-single-l4":
            raise RuntimeError("admitted request did not use the vLLM L4 backend")
        if not isinstance(summary["total_tokens"], int) or summary["total_tokens"] < 1:
            raise RuntimeError("admitted request did not report token usage")
    elif status == 429:
        try:
            detail = json.loads(payload).get("detail", "")
        except (json.JSONDecodeError, AttributeError) as error:
            raise RuntimeError("rejected inference did not return a bounded JSON reason") from error
        if not isinstance(detail, str):
            raise RuntimeError("rejected inference returned an unknown bounded reason")
        known_reasons = (
            "tenant queue wait exceeded",
            "tenant concurrent_requests quota exceeded",
            "simulated GPU tenant capacity quota exceeded",
            "simulated GPU capacity queue full",
            "simulated GPU capacity queue wait exceeded",
            "tenant requests_per_minute quota exceeded",
            "tenant tokens_per_minute quota exceeded",
            "tenant daily_token_quota quota exceeded",
            "shared admission unavailable",
            "shared admission lease unavailable",
        )
        reason = next((candidate for candidate in known_reasons if candidate in detail), "unknown")
        summary["rejection_reason"] = reason
        summary["rejection_layer"] = (
            "tenant_gpu_slot_capacity"
            if reason in known_reasons[2:5]
            else "tenant_request_admission"
        )
        if reason in known_reasons[3:5]:
            raise RuntimeError("shared GPU pool was congested; this is not tenant-quota evidence")
        if reason not in known_reasons[:3]:
            raise RuntimeError(f"request was rejected for unexpected quota category: {reason}")
    return summary


def validate_trial(results: list[tuple[int, bytes]], redis_counts: dict[str, int], active: list[int]) -> None:
    statuses = sorted(status for status, _ in results)
    if statuses != [200, 429]:
        raise RuntimeError(
            "expected one admitted inference and one tenant concurrency rejection; "
            f"observed HTTP statuses {statuses}"
        )
    _result_summary(next(result for result in results if result[0] == 200))
    rejected = _result_summary(next(result for result in results if result[0] == 429))
    if rejected.get("rejection_layer") != "tenant_request_admission":
        raise RuntimeError(
            "expected the separate tenant request-concurrency ledger to reject the request"
        )
    if rejected.get("rejection_reason") not in (
        "tenant queue wait exceeded",
        "tenant concurrent_requests quota exceeded",
    ):
        raise RuntimeError("rejection was not caused by tenant request concurrency")
    if not _counts_are_clear(redis_counts, active):
        raise RuntimeError("tenant Redis leases or gateway active-request gauges did not clear")


def run(
    token_file: Path = TOKEN_FILE,
    compose_file: Path = COMPOSE_FILE,
    env_file: Path = ENV_FILE,
) -> dict[str, object]:
    identity = verify_host(require_l4=True)
    token = _token(token_file)
    initial = _redis_counts(compose_file, env_file)
    initial_active = [_active_count(port) for port in GATEWAYS]
    if not _counts_are_clear(initial, initial_active):
        raise RuntimeError("research tenant already has active admission state; wait and retry")

    barrier = threading.Barrier(2)

    def request(port: int) -> tuple[int, bytes]:
        barrier.wait(timeout=5)
        return _http(
            port,
            "/v1/chat/completions",
            token=token,
            body={
                "model": "chat-default",
                "messages": [{"role": "user", "content": "Write a detailed synthetic explanation of GPU inference."}],
                "max_tokens": 256,
                "temperature": 0,
            },
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(request, port) for port in GATEWAYS]
        results = []
        failures = []
        for future in futures:
            try:
                results.append(future.result(timeout=40))
            except Exception as error:  # keep waiting for peer request before cleanup check
                failures.append(type(error).__name__)

    _wait_clear(compose_file, env_file)
    if failures:
        raise RuntimeError("a bounded request failed; cleanup completed before exit")
    final_redis = _redis_counts(compose_file, env_file)
    final_active = [_active_count(port) for port in GATEWAYS]
    validate_trial(results, final_redis, final_active)
    summaries = [_result_summary(result) for result in results]
    return {
        "passed": True,
        "region": identity["region"],
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "tenant": TENANT_ID,
        "tenant_concurrency_limit": 1,
        "tenant_gpu_slot_limit": 1,
        "gateways": list(GATEWAYS),
        "request_results": summaries,
        "redis_state_after": final_redis,
        "gateway_active_requests_after": final_active,
        "request_content_saved": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", type=Path, default=TOKEN_FILE)
    parser.add_argument("--compose-file", type=Path, default=COMPOSE_FILE)
    parser.add_argument("--env-file", type=Path, default=ENV_FILE)
    args = parser.parse_args()
    if os.getenv("GPU_EC2_TENANT_CONCURRENCY_CONFIRM") != "run":
        parser.error("set GPU_EC2_TENANT_CONCURRENCY_CONFIRM=run after reviewing the bounded drill")
    try:
        print(json.dumps(run(args.token_file, args.compose_file, args.env_file), sort_keys=True))
    except RuntimeError as error:
        print(f"GPU tenant concurrency drill failed: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"GPU tenant concurrency drill failed: {type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
