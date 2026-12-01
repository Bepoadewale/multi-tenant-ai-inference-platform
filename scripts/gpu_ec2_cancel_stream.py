"""Cancel authenticated streams against both single-L4 gateways and check cleanup."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from scripts.gpu_ec2_host_guard import verify_host  # noqa: E402

TOKEN_FILE = REPO / ".local/identity/tokens.json"
TENANT_ID = "customer-support"
TENANT_KEY = "customer_support"
GATEWAY_PORTS = (8081, 8082)
LEASE_KEY = f"inference:{{{TENANT_ID}}}:active-leases"
PROMPT = (
    "Write a detailed explanation of how an inference request moves through a GPU serving system."
)


def active_requests(metrics: str) -> float:
    pattern = re.compile(
        rf'^inference_gateway_active_requests\{{tenant="{re.escape(TENANT_ID)}"\}}\s+'
        r"([0-9.eE+-]+)$",
        re.MULTILINE,
    )
    match = pattern.search(metrics)
    return float(match.group(1)) if match else 0.0


def cancelled_requests(metrics: str) -> float:
    sample = re.compile(
        r'^inference_gateway_requests_total\{(?P<labels>[^}]*)\}\s+'
        r'(?P<value>[0-9.eE+-]+)(?:\s+\d+)?$',
        re.MULTILINE,
    )
    label = re.compile(
        r'\s*(?P<name>[a-zA-Z_][a-zA-Z0-9_]*)="'
        r'(?P<value>(?:\\.|[^"\\])*)"\s*(?:,|$)'
    )
    expected = {
        "tenant": TENANT_ID,
        "model": "chat-default",
        "outcome": "cancelled",
    }
    for match in sample.finditer(metrics):
        labels_text = match.group("labels")
        labels: dict[str, str] = {}
        offset = 0
        while offset < len(labels_text):
            label_match = label.match(labels_text, offset)
            if label_match is None:
                break
            labels[label_match.group("name")] = json.loads(
                f'"{label_match.group("value")}"'
            )
            offset = label_match.end()
        if offset == len(labels_text) and all(labels.get(k) == v for k, v in expected.items()):
            return float(match.group("value"))
    return 0.0


def is_content_event(line: bytes) -> bool:
    if not line.startswith(b"data: "):
        return False
    data = line.removeprefix(b"data: ").strip()
    if not data or data == b"[DONE]":
        return False
    try:
        payload = json.loads(data)
    except json.JSONDecodeError:
        return False
    if not isinstance(payload, dict):
        return False
    choices = payload.get("choices")
    if not isinstance(choices, list):
        return False
    return any(
        isinstance(choice, dict)
        and isinstance(choice.get("delta"), dict)
        and isinstance(choice["delta"].get("content"), str)
        and bool(choice["delta"]["content"])
        for choice in choices
    )


def _http(port: int, path: str, *, token: str | None = None, body: dict | None = None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    encoded = json.dumps(body).encode() if body is not None else None
    headers = {"Accept": "application/json"}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    if encoded is not None:
        headers["Content-Type"] = "application/json"
    connection.request(
        "POST" if encoded is not None else "GET", path, body=encoded, headers=headers
    )
    return connection, connection.getresponse()


def _token(path: Path) -> str:
    if stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError("tenant token file must have mode 0600")
    values = json.loads(path.read_text(encoding="utf-8"))
    token = values.get(TENANT_KEY)
    if not isinstance(token, str) or not token:
        raise ValueError("tenant token file is missing the customer-support test identity")
    return token


def _lease_count(compose_file: Path, env_file: Path) -> int:
    result = subprocess.run(
        [
            "docker",
            "compose",
            "--env-file",
            str(env_file),
            "-f",
            str(compose_file),
            "exec",
            "-T",
            "redis",
            "redis-cli",
            "HLEN",
            LEASE_KEY,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=5,
    )
    return int(result.stdout.strip())


def _wait_released(
    port: int,
    compose_file: Path,
    env_file: Path,
    cancelled_before: float,
    timeout: float = 5,
) -> None:
    deadline = time.monotonic() + timeout
    active = lease_count = -1
    while time.monotonic() < deadline:
        connection, response = _http(port, "/metrics")
        body = response.read().decode("utf-8", errors="replace")
        connection.close()
        if response.status != 200:
            raise RuntimeError("gateway metrics endpoint did not return HTTP 200")
        active = active_requests(body)
        cancelled = cancelled_requests(body)
        lease_count = _lease_count(compose_file, env_file)
        if active == 0 and lease_count == 0 and cancelled > cancelled_before:
            return
        time.sleep(0.1)
    raise RuntimeError(
        "cancelled stream was not recorded and released "
        f"(active={active}, leases={lease_count}, cancelled={cancelled})"
    )


def run(iterations: int, token_file: Path, compose_file: Path, env_file: Path) -> dict:
    verify_host(require_l4=True)
    token = _token(token_file)
    starting = _lease_count(compose_file, env_file)
    if starting != 0:
        raise RuntimeError("customer-support already has active Redis leases; wait and retry")
    records = []
    for index in range(iterations):
        port = GATEWAY_PORTS[index % len(GATEWAY_PORTS)]
        metrics_connection, metrics_response = _http(port, "/metrics")
        metrics_body = metrics_response.read().decode("utf-8", errors="replace")
        metrics_connection.close()
        if metrics_response.status != 200:
            raise RuntimeError("gateway metrics endpoint did not return HTTP 200")
        cancelled_before = cancelled_requests(metrics_body)
        connection, response = _http(
            port,
            "/v1/chat/completions",
            token=token,
            body={
                "model": "chat-default",
                "messages": [{"role": "user", "content": PROMPT}],
                "stream": True,
                "max_tokens": 128,
                "temperature": 0,
            },
        )
        if response.status != 200:
            connection.close()
            raise RuntimeError(f"stream request returned HTTP {response.status}")
        content_event = False
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            line = response.readline()
            if is_content_event(line):
                content_event = True
                break
            if not line:
                break
        connection.close()
        if not content_event:
            raise RuntimeError("stream ended before a content event could be cancelled")
        _wait_released(port, compose_file, env_file, cancelled_before)
        records.append(
            {
                "gateway_port": port,
                "http_status": response.status,
                "cancelled_outcome_recorded": True,
                "released": True,
            }
        )

    connection, response = _http(
        GATEWAY_PORTS[1],
        "/v1/chat/completions",
        token=token,
        body={
            "model": "chat-default",
            "messages": [{"role": "user", "content": "Reply with OK."}],
            "stream": False,
            "max_tokens": 4,
            "temperature": 0,
        },
    )
    response.read()
    connection.close()
    if response.status != 200:
        raise RuntimeError("post-cancellation inference did not recover")
    return {
        "cancelled_streams": len(records),
        "results": records,
        "post_cancellation_inference_status": response.status,
        "content_saved": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iterations", type=int, default=4)
    parser.add_argument("--token-file", type=Path, default=TOKEN_FILE)
    parser.add_argument(
        "--compose-file", type=Path, default=REPO / "deployments/single-gpu/compose.yaml"
    )
    parser.add_argument("--env-file", type=Path, default=REPO / "deployments/single-gpu/.env")
    args = parser.parse_args()
    if not 1 <= args.iterations <= 6:
        parser.error("--iterations must be from 1 to 6")
    if os.getenv("GPU_EC2_CANCEL_STREAM_CONFIRM") != "run":
        parser.error("set GPU_EC2_CANCEL_STREAM_CONFIRM=run after reviewing the bounded drill")
    try:
        print(
            json.dumps(
                run(args.iterations, args.token_file, args.compose_file, args.env_file),
                sort_keys=True,
            )
        )
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"GPU stream-cancellation drill failed: {type(error).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
