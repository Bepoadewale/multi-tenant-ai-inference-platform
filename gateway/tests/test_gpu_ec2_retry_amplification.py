import io
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import scripts.gpu_ec2_retry_amplification as retry


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        ('[{"State":"exited (0)"}]', "exited (0)"),
        ('{"State":"running"}', "running"),
        ('{"Service":"vllm","State":"exited (137)"}\n', "exited (137)"),
    ],
)
def test_reads_compose_state_from_array_object_or_json_lines(monkeypatch, stdout, expected):
    monkeypatch.setattr(
        retry,
        "_compose",
        lambda *args, **_kwargs: SimpleNamespace(stdout=stdout),
    )

    assert retry._vllm_service_state() == expected


def test_backend_error_metric_parser_does_not_depend_on_label_order(monkeypatch):
    metrics = (
        b'inference_gateway_requests_total{model="chat-default",outcome="backend_error",'
        b'tenant="research"} 2.0\n'
    )
    monkeypatch.setattr(retry, "urlopen", lambda *_args, **_kwargs: io.BytesIO(metrics))

    assert retry._backend_error_count() == 2


def test_backend_error_metric_parser_ignores_other_outcomes_and_tenants(monkeypatch):
    metrics = (
        b'inference_gateway_requests_total{model="chat-default",outcome="success",'
        b'tenant="research"} 5.0\n'
        b'inference_gateway_requests_total{model="chat-default",outcome="backend_error",'
        b'tenant="customer-support"} 3.0\n'
    )
    monkeypatch.setattr(retry, "urlopen", lambda *_args, **_kwargs: io.BytesIO(metrics))

    assert retry._backend_error_count() == 0


def _prepare_failed_attempt(monkeypatch, restore):
    vllm_readiness_checks = 0

    def ready(url):
        nonlocal vllm_readiness_checks
        if "8081" in url or "8082" in url:
            return True
        vllm_readiness_checks += 1
        return vllm_readiness_checks == 1

    monkeypatch.setattr(retry, "verify_host", lambda **_kwargs: {"region": "us-east-1"})
    monkeypatch.setattr(retry, "_token_file", lambda _path: {"research": "synthetic"})
    monkeypatch.setattr(retry, "_ready", ready)
    monkeypatch.setattr(retry, "_redis_state", lambda *_args: {"counter": 0})
    monkeypatch.setattr(retry, "_active_counts", lambda: {"gauge": 0})
    monkeypatch.setattr(retry, "_backend_error_count", lambda: 0)
    monkeypatch.setattr(retry, "_compose", lambda *_args, **_kwargs: SimpleNamespace(stdout=""))
    monkeypatch.setattr(retry, "_vllm_service_state", lambda: "exited (0)")
    monkeypatch.setattr(retry, "_request", lambda _token: (503, "request-id"))
    restore_mock = Mock(side_effect=restore if restore is not None else None, return_value=0.0)
    monkeypatch.setattr(retry, "_restore_vllm", restore_mock)
    return restore_mock


def test_primary_request_failure_stage_is_preserved_after_recovery(monkeypatch, tmp_path):
    restore = _prepare_failed_attempt(monkeypatch, None)

    with pytest.raises(RuntimeError, match="unavailable backend"):
        retry.run(tmp_path / "unused-token-file")

    restore.assert_called_once_with()
    assert retry.CURRENT_STAGE == "bounded-gateway-attempts"


def test_recovery_failure_reports_original_request_failure_stage(monkeypatch, tmp_path):
    restore = _prepare_failed_attempt(
        monkeypatch, RuntimeError("vLLM did not recover within the four-minute safety bound")
    )

    with pytest.raises(RuntimeError, match="retry stage bounded-gateway-attempts failed"):
        retry.run(tmp_path / "unused-token-file")

    restore.assert_called_once_with()
    assert retry.CURRENT_STAGE == "restore-vllm"
