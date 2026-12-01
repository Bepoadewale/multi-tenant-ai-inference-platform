"""Run a bounded, reversible loss-and-recovery check for gateway replica two."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gpu_ec2_host_guard import verify_host  # noqa: E402
from scripts.gpu_ec2_noisy_tenant import (  # noqa: E402
    COMPOSE_FILE,
    ENV_FILE,
    TOKEN_FILE,
    _active_counts,
    _redis_state,
    _state_clear,
    _token_file,
)

GATEWAY_1 = 8081
GATEWAY_2 = 8082
MODEL = "chat-default"
MAX_RESPONSE_BYTES = 16 * 1024
READINESS_TIMEOUT_SECONDS = 60


def _compose(*args: str, timeout: int = 20) -> str:
    command = [
        "docker",
        "compose",
        "--env-file",
        str(ENV_FILE),
        "-f",
        str(COMPOSE_FILE),
        *args,
    ]
    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return result.stdout.strip()


def _readiness(port: int, *, opener: Callable = urlopen) -> None:
    with opener(f"http://127.0.0.1:{port}/healthz", timeout=5) as response:
        if response.status != 200:
            raise RuntimeError("gateway readiness returned a non-200 status")


def _wait_ready(
    port: int,
    *,
    timeout_seconds: int = READINESS_TIMEOUT_SECONDS,
    opener: Callable = urlopen,
    sleeper: Callable = time.sleep,
) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: OSError | HTTPError | RuntimeError | None = None
    while time.monotonic() < deadline:
        try:
            _readiness(port, opener=opener)
            return
        except (OSError, HTTPError, URLError, RuntimeError) as error:
            # A container can accept a TCP connection before its HTTP server is ready.
            # Retry connection resets and other startup errors within the fixed bound.
            last_error = error
            sleeper(0.5)
    error_class = type(last_error).__name__ if last_error else "TimeoutError"
    raise RuntimeError(f"gateway readiness timed out ({error_class})") from None


def _inference(port: int, token: str, *, opener: Callable = urlopen) -> dict[str, int]:
    body = {
        "model": MODEL,
        "messages": [{"role": "user", "content": "Reply with OK."}],
        "max_tokens": 4,
        "temperature": 0,
    }
    request = Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with opener(request, timeout=45) as response:
            status = response.status
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as error:
        status = error.code
        payload = error.read(MAX_RESPONSE_BYTES + 1)
    if len(payload) > MAX_RESPONSE_BYTES:
        raise RuntimeError("inference response exceeded its size limit")
    try:
        result = json.loads(payload)
    except json.JSONDecodeError:
        raise RuntimeError("inference response was not valid JSON") from None
    if not isinstance(result, dict):
        raise RuntimeError("inference did not return a valid L4-backed result")
    if status != 200:
        raise RuntimeError(f"inference returned HTTP {status}")
    usage = result.get("usage", {})
    tokens = usage.get("total_tokens") if isinstance(usage, dict) else None
    if result.get("x_backend") != "vllm-single-l4" or not isinstance(tokens, int) or tokens < 1:
        raise RuntimeError("inference did not return a valid L4-backed result")
    return {"status": status, "tokens": tokens}


def _require_clear_state() -> None:
    redis_state = _redis_state(COMPOSE_FILE, ENV_FILE)
    active = _active_counts()
    if not _state_clear(redis_state, active):
        raise RuntimeError("tenant admission state is not clear")


def _verify_vllm() -> None:
    with urlopen("http://127.0.0.1:8000/health", timeout=5) as response:
        if response.status != 200:
            raise RuntimeError("vLLM is not ready")


def run() -> dict[str, object]:
    if os.getenv("GPU_EC2_GATEWAY_FAILOVER_CONFIRM") != "run":
        raise RuntimeError("set GPU_EC2_GATEWAY_FAILOVER_CONFIRM=run after reviewing the runbook")
    identity = verify_host(require_l4=True)
    token_mode = stat.S_IMODE(TOKEN_FILE.stat().st_mode)
    if token_mode != 0o600:
        raise RuntimeError("synthetic tenant token file must have mode 0600")
    tokens = _token_file(TOKEN_FILE)
    research_token = tokens.get("research")
    if not research_token:
        raise RuntimeError("synthetic research identity is missing")

    _readiness(GATEWAY_1)
    _readiness(GATEWAY_2)
    _verify_vllm()
    _require_clear_state()

    started = datetime.now(UTC)
    outage_class: str | None = None
    recovery_verified: datetime | None = None
    first_result: dict[str, int] | None = None
    recovered_result: dict[str, int] | None = None
    stage = "gateway2_stop"
    try:
        _compose("stop", "--timeout", "10", "gateway-2")
        stage = "gateway2_outage_detection"
        try:
            _readiness(GATEWAY_2)
        except (OSError, HTTPError, URLError):
            outage_class = "unreachable"
        else:
            raise RuntimeError("gateway-2 remained ready after its container was stopped")

        stage = "gateway1_inference"
        _readiness(GATEWAY_1)
        first_result = _inference(GATEWAY_1, research_token)

        stage = "gateway2_start"
        _compose("start", "gateway-2")
        stage = "gateway2_readiness"
        _wait_ready(GATEWAY_2)
        _readiness(GATEWAY_1)
        _verify_vllm()
        stage = "gateway2_recovery_inference"
        recovered_result = _inference(GATEWAY_2, research_token)
        stage = "admission_cleanup"
        _require_clear_state()
        recovery_verified = datetime.now(UTC)
    except Exception as error:
        raise RuntimeError(f"stage={stage}; error_class={type(error).__name__}") from None
    finally:
        # The test only stops one project container. Always request its restart even
        # when an assertion or client request fails; the independent check is still
        # required before an operator records recovery as complete.
        _compose("start", "gateway-2")

    if (
        outage_class is None
        or first_result is None
        or recovered_result is None
        or recovery_verified is None
    ):
        raise RuntimeError("gateway failure/recovery evidence is incomplete")

    return {
        "captured_at_utc": recovery_verified.isoformat(),
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "failure": {"service": "gateway-2", "observation": outage_class},
        "surviving_gateway": {"service": "gateway-1", "inference": first_result},
        "recovery": {"service": "gateway-2", "inference": recovered_result},
        "recovery_elapsed_seconds": round((recovery_verified - started).total_seconds(), 3),
        "redis_and_gateway_admission_state_clear": True,
        "prompt_or_completion_retained": False,
        "scope_limit": "two loopback replicas on one EC2 host; this is not host-level high availability",
    }


def main() -> int:
    try:
        print(json.dumps(run(), sort_keys=True))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError, KeyError) as error:
        print(f"gateway failover drill failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
