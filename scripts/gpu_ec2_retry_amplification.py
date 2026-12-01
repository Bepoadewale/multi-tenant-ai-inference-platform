"""Exercise one original request plus one bounded retry against an unavailable vLLM."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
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
    _wait_clear,
)
from scripts.gpu_ec2_smoke import run_smoke  # noqa: E402

GATEWAY = "http://127.0.0.1:8081/v1/chat/completions"
GATEWAY_METRICS = "http://127.0.0.1:8081/metrics"
MAX_ATTEMPTS = 2
RECOVERY_TIMEOUT_SECONDS = 240
# With vLLM stopped, the gateway's tokenizer preflight fails before any completion is
# dispatched. It returns 503 (not 502) and records a pre-dispatch rejection, not a
# backend_error. Source: gateway/src/inference_gateway/services/gateway.py.
EXPECTED_STATUS = 503
EXPECTED_DETAIL = "model tokenizer unavailable"
EXPECTED_REJECTION_REASON = "tokenizer_unavailable"
CURRENT_STAGE = "startup"


def _compose(*args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    command = ["docker", "compose", "--env-file", str(ENV_FILE), "-f", str(COMPOSE_FILE), *args]
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout)


def _ready(url: str) -> bool:
    try:
        with urlopen(url, timeout=3) as response:
            return response.status == 200
    except Exception:
        return False


def _vllm_service_state() -> str:
    result = _compose("ps", "--all", "--format", "json", "vllm")
    raw = result.stdout.strip()
    rows: list[dict[str, object]] = []
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        rows.append(parsed)
    elif isinstance(parsed, list):
        rows.extend(row for row in parsed if isinstance(row, dict))
    else:
        for line in raw.splitlines():
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, dict):
                rows.append(value)
    if len(rows) != 1 or not isinstance(rows[0].get("State"), str):
        raise RuntimeError("vLLM container state could not be verified")
    return rows[0]["State"].lower()


def _error_detail(body: bytes) -> str | None:
    try:
        parsed = json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    detail = parsed.get("detail") if isinstance(parsed, dict) else None
    return detail if isinstance(detail, str) else None


def _request(token: str) -> tuple[int, str | None, str | None]:
    request = Request(
        GATEWAY,
        data=json.dumps(
            {
                "model": "chat-default",
                "messages": [{"role": "user", "content": "bounded synthetic retry drill"}],
                "max_tokens": 1,
                "temperature": 0,
            }
        ).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            body = response.read(4096)
            return response.status, response.headers.get("X-Request-ID"), _error_detail(body)
    except HTTPError as error:
        body = error.read(4096)
        return error.code, error.headers.get("X-Request-ID"), _error_detail(body)


def _metric_value(metric: str, expected_labels: dict[str, str]) -> int:
    with urlopen(GATEWAY_METRICS, timeout=5) as response:
        payload = response.read(2 * 1024 * 1024 + 1)
    if len(payload) > 2 * 1024 * 1024:
        raise RuntimeError("gateway metrics response exceeded the bounded body size")
    sample = re.compile(rf"^{re.escape(metric)}\{{([^}}]+)\}}\s+([0-9.eE+-]+)$", re.MULTILINE)
    labels = re.compile(r'([a-zA-Z_]+)="([^"]*)"')
    for label_text, value in sample.findall(payload.decode("utf-8", errors="replace")):
        if dict(labels.findall(label_text)) == expected_labels:
            return int(float(value))
    return 0


def _backend_error_count() -> int:
    return _metric_value(
        "inference_gateway_requests_total",
        {"tenant": "research", "model": "chat-default", "outcome": "backend_error"},
    )


def _pre_dispatch_rejection_count() -> int:
    return _metric_value(
        "inference_gateway_pre_dispatch_rejections_total",
        {
            "tenant": "research",
            "model": "chat-default",
            "reason": EXPECTED_REJECTION_REASON,
        },
    )


def _restore_vllm() -> float:
    started = time.monotonic()
    _compose("up", "-d", "vllm", timeout=60)
    deadline = started + RECOVERY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if _ready("http://127.0.0.1:8000/health"):
            return round(time.monotonic() - started, 3)
        time.sleep(2)
    try:
        service_state = _vllm_service_state()
    except Exception as error:
        service_state = f"unknown ({type(error).__name__})"
    elapsed = time.monotonic() - started
    raise RuntimeError(
        f"vLLM readiness timeout after {elapsed:.1f}s; last_container_state={service_state}"
    )


def run(token_file: Path = TOKEN_FILE) -> dict[str, object]:
    global CURRENT_STAGE
    CURRENT_STAGE = "host-identity"
    identity = verify_host(require_l4=True)
    CURRENT_STAGE = "tenant-token-check"
    tokens = _token_file(token_file)
    CURRENT_STAGE = "service-preflight"
    if not _ready("http://127.0.0.1:8000/health"):
        raise RuntimeError("vLLM is not ready before the bounded retry drill")
    if not _ready("http://127.0.0.1:8081/healthz") or not _ready("http://127.0.0.1:8082/healthz"):
        raise RuntimeError("both gateways must be ready before the bounded retry drill")
    before_redis = _redis_state(COMPOSE_FILE, ENV_FILE)
    before_active = _active_counts()
    if not _state_clear(before_redis, before_active):
        raise RuntimeError("tenant admission state must be clear before the drill")
    before_backend_errors = _backend_error_count()
    before_rejections = _pre_dispatch_rejection_count()

    stopped = False
    observed: list[tuple[int, str | None, str | None]] = []
    primary_error: Exception | None = None
    primary_error_stage: str | None = None
    recovery_error: Exception | None = None
    recovery_seconds: float | None = None
    try:
        # Set the recovery guard before issuing the stop: a command can fail after
        # Docker has already changed the container state.
        stopped = True
        CURRENT_STAGE = "stop-vllm"
        _compose("stop", "-t", "5", "vllm")
        CURRENT_STAGE = "verify-vllm-stopped"
        if _vllm_service_state() == "running":
            raise RuntimeError("vLLM container still reports running after the scoped stop")
        deadline = time.monotonic() + 10
        while _ready("http://127.0.0.1:8000/health") and time.monotonic() < deadline:
            time.sleep(0.2)
        if _ready("http://127.0.0.1:8000/health"):
            raise RuntimeError("vLLM remained ready after the scoped stop")

        # One logical client operation: its initial attempt and at most one retry.
        CURRENT_STAGE = "bounded-gateway-attempts"
        for attempt in range(MAX_ATTEMPTS):
            observed.append(_request(tokens["research"]))
            status, _request_id, detail = observed[-1]
            if status != EXPECTED_STATUS or detail != EXPECTED_DETAIL:
                raise RuntimeError(
                    f"unavailable backend produced HTTP {status} detail={detail!r}; "
                    f"expected HTTP {EXPECTED_STATUS} detail={EXPECTED_DETAIL!r}"
                )
            if attempt + 1 < MAX_ATTEMPTS:
                time.sleep(0.1)
    except Exception as error:
        primary_error = error
        primary_error_stage = CURRENT_STAGE
    finally:
        if stopped:
            CURRENT_STAGE = "restore-vllm"
            try:
                recovery_seconds = _restore_vllm()
            except Exception as error:
                recovery_error = error

    if recovery_error is not None:
        detail = type(recovery_error).__name__
        if isinstance(recovery_error, RuntimeError):
            detail = str(recovery_error)
        primary_detail = "none"
        if primary_error is not None:
            primary_detail = type(primary_error).__name__
            if isinstance(primary_error, RuntimeError):
                primary_detail = str(primary_error)
        raise RuntimeError(
            f"retry stage {primary_error_stage or 'no-injected-failure'} failed ({primary_detail}); "
            f"vLLM recovery failed: {detail}"
        ) from recovery_error
    if primary_error is not None:
        CURRENT_STAGE = primary_error_stage or "unknown"
        detail = type(primary_error).__name__
        if isinstance(primary_error, RuntimeError):
            detail = str(primary_error)
        elapsed = "unknown" if recovery_seconds is None else f"{recovery_seconds:.3f}s"
        raise RuntimeError(
            f"retry stage {CURRENT_STAGE} failed: {detail}; vLLM recovered in {elapsed}"
        ) from primary_error

    CURRENT_STAGE = "request-id-check"
    if len(observed) != MAX_ATTEMPTS or len({item[1] for item in observed}) != MAX_ATTEMPTS:
        raise RuntimeError("the bounded client retry did not produce two distinct gateway requests")
    CURRENT_STAGE = "rejection-metric-check"
    rejection_delta = _pre_dispatch_rejection_count() - before_rejections
    if rejection_delta != MAX_ATTEMPTS:
        raise RuntimeError(
            "gateway metrics did not record exactly the two bounded pre-dispatch rejections"
        )
    CURRENT_STAGE = "backend-error-metric-check"
    backend_error_delta = _backend_error_count() - before_backend_errors
    if backend_error_delta != 0:
        raise RuntimeError("tokenizer-preflight rejections must not be recorded as backend errors")
    CURRENT_STAGE = "admission-cleanup"
    _wait_clear()
    CURRENT_STAGE = "recovery-smoke"
    smoke = run_smoke(token_file=token_file)
    CURRENT_STAGE = "independent-state-check"
    after_redis = _redis_state(COMPOSE_FILE, ENV_FILE)
    after_active = _active_counts()
    if not _state_clear(after_redis, after_active):
        raise RuntimeError("tenant admission state remained after backend recovery")
    return {
        "passed": True,
        "region": identity["region"],
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "original_client_operations": 1,
        "maximum_attempts_per_operation": MAX_ATTEMPTS,
        "observed_attempts": len(observed),
        "amplification_factor": len(observed),
        "failed_attempt_statuses": [status for status, _request_id, _detail in observed],
        "failed_attempt_details": [detail for _status, _request_id, detail in observed],
        "distinct_gateway_request_ids": len(
            {request_id for _status, request_id, _detail in observed}
        ),
        "gateway_pre_dispatch_rejection_metric_delta": rejection_delta,
        "gateway_backend_error_metric_delta": backend_error_delta,
        "gateway_retries_backend_calls_automatically": False,
        "recovery_smoke_passed": bool(smoke["passed"]),
        "vllm_recovery_seconds": recovery_seconds,
        "redis_state_after": after_redis,
        "gateway_active_requests_after": after_active,
        "request_content_saved": False,
        "last_stage": CURRENT_STAGE,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", type=Path, default=TOKEN_FILE)
    args = parser.parse_args()
    if os.getenv("GPU_EC2_RETRY_AMPLIFICATION_CONFIRM") != "run":
        parser.error(
            "set GPU_EC2_RETRY_AMPLIFICATION_CONFIRM=run after reviewing the two-attempt bound"
        )
    try:
        print(json.dumps(run(args.token_file), indent=2))
    except Exception as error:
        detail = str(error) if isinstance(error, RuntimeError) else type(error).__name__
        print(
            f"bounded retry drill failed during {CURRENT_STAGE} ({type(error).__name__}): {detail}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
