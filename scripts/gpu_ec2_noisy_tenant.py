"""Bounded noisy-tenant check for the single-L4 gateway deployment."""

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
GATEWAYS = (8081, 8082)
NOISY_TENANT = "research"
OTHER_TENANT = "customer-support"
TOKEN_KEYS = {NOISY_TENANT: "research", OTHER_TENANT: "customer_support"}
TENANTS = (NOISY_TENANT, OTHER_TENANT)
POOL = "single-l4-logical"
REQUESTS = (
    (NOISY_TENANT, 8081, 256),
    (NOISY_TENANT, 8082, 256),
    (OTHER_TENANT, 8082, 32),
)


def _token_file(path: Path) -> dict[str, str]:
    if stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise ValueError("tenant token file must have mode 0600")
    values = json.loads(path.read_text(encoding="utf-8"))
    if any(not isinstance(values.get(key), str) or not values[key] for key in TOKEN_KEYS.values()):
        raise ValueError("tenant token file is missing a required synthetic identity")
    return values


def _redis_state(compose_file: Path, env_file: Path) -> dict[str, int]:
    operations: dict[str, tuple[str, str]] = {}
    for tenant in TENANTS:
        prefix = f"inference:{{{tenant}}}"
        operations.update(
            {
                f"{tenant}_active_leases": ("ZCARD", f"{prefix}:active-leases"),
                f"{tenant}_reservations": ("HLEN", f"{prefix}:reservations"),
                f"{tenant}_queued": ("GET", f"{prefix}:queued"),
                f"{tenant}_gpu_allocated": (
                    "GET",
                    f"inference:capacity:{{{POOL}}}:tenant:{tenant}:allocated",
                ),
            }
        )
    operations.update(
        {
            "gpu_pool_allocated": ("GET", f"inference:capacity:{{{POOL}}}:allocated"),
            "gpu_capacity_queued": ("GET", f"inference:capacity:{{{POOL}}}:queued"),
        }
    )
    compose = ["docker", "compose", "--env-file", str(env_file), "-f", str(compose_file)]
    state: dict[str, int] = {}
    for name, (command, key) in operations.items():
        result = subprocess.run(
            [*compose, "exec", "-T", "redis", "redis-cli", "--raw", command, key],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        raw = result.stdout.strip()
        state[name] = int(raw) if raw else 0
    return state


def _active_count(port: int, tenant: str) -> int:
    request = Request(f"http://127.0.0.1:{port}/metrics")
    with urlopen(request, timeout=5) as response:
        payload = response.read(2 * 1024 * 1024 + 1)
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("gateway metrics response exceeded its bound")
    pattern = re.compile(
        rf'^inference_gateway_active_requests\{{tenant="{re.escape(tenant)}"\}}\s+'
        r"([0-9.eE+-]+)$",
        re.MULTILINE,
    )
    match = pattern.search(payload.decode("utf-8", errors="replace"))
    if match is None:
        raise RuntimeError("gateway active-request metric is missing for a tenant")
    return int(float(match.group(1)))


def _active_counts() -> dict[str, int]:
    return {
        f"{tenant}_{port}": _active_count(port, tenant) for tenant in TENANTS for port in GATEWAYS
    }


def _all_zero(values: dict[str, int]) -> bool:
    return not any(values.values())


def _state_clear(redis_state: dict[str, int], active: dict[str, int]) -> bool:
    return _all_zero(redis_state) and _all_zero(active)


def _wait_clear(timeout_seconds: float = 15) -> None:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        redis_state = _redis_state(COMPOSE_FILE, ENV_FILE)
        active = _active_counts()
        if _state_clear(redis_state, active):
            return
        time.sleep(0.1)
    raise RuntimeError("tenant admission state did not clear after the bounded trial")


def _post(url: str, token: str, body: dict[str, object]) -> tuple[int, bytes]:
    request = Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=40) as response:
            payload = response.read(16 * 1024 + 1)
            if len(payload) > 16 * 1024:
                raise RuntimeError("inference response exceeded its bound")
            return response.status, payload
    except HTTPError as error:
        return error.code, error.read(4096)


def _summary(tenant: str, port: int, result: tuple[int, bytes]) -> dict[str, object]:
    status, payload = result
    summary: dict[str, object] = {"tenant": tenant, "gateway_port": port, "status": status}
    try:
        response = json.loads(payload)
    except json.JSONDecodeError as error:
        raise RuntimeError("bounded response was not valid JSON") from error
    if not isinstance(response, dict):
        raise RuntimeError("bounded response JSON must be an object")
    if status == 200:
        usage = response.get("usage", {})
        total_tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
        if response.get("x_backend") != "vllm-single-l4":
            raise RuntimeError("successful request did not use the L4 vLLM backend")
        if not isinstance(total_tokens, int) or total_tokens < 1:
            raise RuntimeError("successful inference did not report token usage")
        summary["total_tokens"] = total_tokens
        return summary
    if status != 429:
        raise RuntimeError("bounded request returned an unexpected HTTP status")
    detail = response.get("detail", "")
    if not isinstance(detail, str):
        raise RuntimeError("rejected request returned an unrecognized reason")
    allowed = ("tenant queue wait exceeded", "tenant concurrent_requests quota exceeded")
    reason = next((candidate for candidate in allowed if candidate in detail), None)
    if reason is None:
        raise RuntimeError("request was not rejected by its tenant concurrency limit")
    summary["rejection_layer"] = "tenant_request_admission"
    summary["rejection_reason"] = reason
    return summary


def validate_trial(
    results: list[tuple[str, int, tuple[int, bytes]]],
    redis_state: dict[str, int],
    active: dict[str, int],
) -> list[dict[str, object]]:
    research_results = [(t, p, r) for t, p, r in results if t == NOISY_TENANT]
    other_results = [(t, p, r) for t, p, r in results if t == OTHER_TENANT]
    if len(other_results) != 1 or other_results[0][2][0] != 200:
        raise RuntimeError("the other tenant did not remain serviceable during noisy-tenant load")
    research = [_summary(t, p, r) for t, p, r in research_results]
    other = [_summary(t, p, r) for t, p, r in other_results]
    if sorted(item["status"] for item in research) != [200, 429]:
        raise RuntimeError(
            "noisy tenant did not show one success and one bounded concurrency rejection"
        )
    rejected = next(item for item in research if item["status"] == 429)
    if rejected.get("rejection_layer") != "tenant_request_admission":
        raise RuntimeError("shared GPU capacity rejection is not tenant-concurrency evidence")
    if not _state_clear(redis_state, active):
        raise RuntimeError("tenant Redis state or a gateway active gauge remained nonzero")
    return research + other


def run(token_file: Path = TOKEN_FILE) -> dict[str, object]:
    identity = verify_host(require_l4=True)
    tokens = _token_file(token_file)
    for port in GATEWAYS:
        with urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as response:
            if response.status != 200:
                raise RuntimeError("gateway readiness failed before the bounded trial")
    with urlopen("http://127.0.0.1:8000/health", timeout=5) as response:
        if response.status != 200:
            raise RuntimeError("vLLM readiness failed before the bounded trial")
    initial_redis = _redis_state(COMPOSE_FILE, ENV_FILE)
    initial_active = _active_counts()
    if not _state_clear(initial_redis, initial_active):
        raise RuntimeError("tenant admission state is not clear before the trial")

    barrier = threading.Barrier(len(REQUESTS))

    def request(item: tuple[str, int, int]) -> tuple[str, int, tuple[int, bytes]]:
        tenant, port, max_tokens = item
        barrier.wait(timeout=5)
        result = _post(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            tokens[TOKEN_KEYS[tenant]],
            {
                "model": "chat-default",
                "messages": [
                    {
                        "role": "user",
                        "content": "Give a detailed synthetic explanation of how an AI inference service manages shared GPU requests.",
                    }
                ],
                "max_tokens": max_tokens,
                "temperature": 0,
            },
        )
        return tenant, port, result

    results: list[tuple[str, int, tuple[int, bytes]]] = []
    failures = []
    with ThreadPoolExecutor(max_workers=len(REQUESTS)) as pool:
        futures = [pool.submit(request, item) for item in REQUESTS]
        for future in futures:
            try:
                results.append(future.result(timeout=45))
            except Exception as error:  # wait for peers before verifying their cleanup
                failures.append(type(error).__name__)
    _wait_clear()
    if failures:
        raise RuntimeError("a bounded request failed; cleanup completed before reporting failure")
    final_redis = _redis_state(COMPOSE_FILE, ENV_FILE)
    final_active = _active_counts()
    summaries = validate_trial(results, final_redis, final_active)
    return {
        "passed": True,
        "region": identity["region"],
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "noisy_tenant": NOISY_TENANT,
        "other_tenant": OTHER_TENANT,
        "concurrent_requests": len(REQUESTS),
        "request_results": summaries,
        "redis_state_after": final_redis,
        "gateway_active_requests_after": final_active,
        "request_content_saved": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", type=Path, default=TOKEN_FILE)
    args = parser.parse_args()
    if os.getenv("GPU_EC2_NOISY_TENANT_CONFIRM") != "run":
        parser.error("set GPU_EC2_NOISY_TENANT_CONFIRM=run after reviewing the bounded drill")
    try:
        print(json.dumps(run(args.token_file), sort_keys=True))
    except RuntimeError as error:
        print(f"GPU noisy-tenant drill failed: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"GPU noisy-tenant drill failed: {type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
