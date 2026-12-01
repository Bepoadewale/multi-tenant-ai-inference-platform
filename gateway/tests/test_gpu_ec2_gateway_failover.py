import io
import json

import pytest

import scripts.gpu_ec2_gateway_failover as failover


class _Response(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        self.close()


def test_wait_ready_retries_connection_reset(monkeypatch):
    attempts = 0

    def opener(_url, *, timeout):
        nonlocal attempts
        assert timeout == 5
        attempts += 1
        if attempts == 1:
            raise ConnectionResetError("startup connection reset")
        return _Response()

    monkeypatch.setattr(failover.time, "monotonic", lambda: 1.0)
    failover._wait_ready(8082, timeout_seconds=5, opener=opener, sleeper=lambda _seconds: None)
    assert attempts == 2


def test_inference_accepts_only_successful_l4_payload():
    payload = json.dumps({"x_backend": "vllm-single-l4", "usage": {"total_tokens": 12}}).encode()

    def opener(request, *, timeout):
        assert request.full_url.endswith("/v1/chat/completions")
        assert request.get_header("Authorization") == "Bearer synthetic-token"
        assert timeout == 45
        return _Response(payload)

    assert failover._inference(8081, "synthetic-token", opener=opener) == {
        "status": 200,
        "tokens": 12,
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"x_backend": "cpu-onnx", "usage": {"total_tokens": 12}},
        {"x_backend": "vllm-single-l4", "usage": {"total_tokens": 0}},
        {"x_backend": "vllm-single-l4", "usage": {}},
    ],
)
def test_inference_rejects_non_l4_or_missing_usage(payload):
    response = _Response(json.dumps(payload).encode())

    with pytest.raises(RuntimeError, match="valid L4-backed result"):
        failover._inference(8081, "synthetic-token", opener=lambda *_a, **_k: response)


def test_inference_reports_status_without_exposing_error_body():
    response = _Response(b'{"detail":"synthetic private detail"}')
    response.status = 401

    with pytest.raises(RuntimeError, match="inference returned HTTP 401") as caught:
        failover._inference(8081, "synthetic-token", opener=lambda *_a, **_k: response)
    assert "synthetic private detail" not in str(caught.value)
