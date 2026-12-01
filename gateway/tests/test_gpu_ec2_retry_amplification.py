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


def unexpected_outcome(_token):
    return 502, "request-id", "inference backend failed"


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
    monkeypatch.setattr(retry, "_pre_dispatch_rejection_count", lambda: 0)
    monkeypatch.setattr(retry, "_compose", lambda *_args, **_kwargs: SimpleNamespace(stdout=""))
    monkeypatch.setattr(retry, "_vllm_service_state", lambda: "exited (0)")
    monkeypatch.setattr(retry, "_request", unexpected_outcome)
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


def test_unexpected_status_fails_with_actual_status_and_detail(monkeypatch, tmp_path):
    restore = _prepare_failed_attempt(monkeypatch, None)
    monkeypatch.setattr(
        retry, "_request", lambda _token: (502, "request-id", "inference backend failed")
    )

    with pytest.raises(RuntimeError, match=r"HTTP 502 detail='inference backend failed'"):
        retry.run(tmp_path / "unused-token-file")

    restore.assert_called_once_with()


def test_metric_parser_matches_exact_labels_regardless_of_order(monkeypatch):
    metrics = (
        b'inference_gateway_pre_dispatch_rejections_total{model="chat-default",'
        b'reason="tokenizer_unavailable",tenant="research"} 4.0\n'
        b'inference_gateway_pre_dispatch_rejections_total{model="chat-default",'
        b'reason="no_healthy_backend",tenant="research"} 9.0\n'
    )
    monkeypatch.setattr(retry, "urlopen", lambda *_args, **_kwargs: io.BytesIO(metrics))

    assert retry._pre_dispatch_rejection_count() == 4


def test_error_detail_is_extracted_only_from_json_detail_field():
    assert retry._error_detail(b'{"detail":"model tokenizer unavailable"}') == (
        "model tokenizer unavailable"
    )
    assert retry._error_detail(b"<html>not json</html>") is None
    assert retry._error_detail(b'{"detail":["not","text"]}') is None


def test_expected_rejection_passes_only_with_request_ids_and_rejection_metric(
    monkeypatch, tmp_path
):
    vllm_readiness_checks = 0

    def ready(url):
        nonlocal vllm_readiness_checks
        if "8081" in url or "8082" in url:
            return True
        vllm_readiness_checks += 1
        return vllm_readiness_checks == 1

    request_ids = iter(["req-1", "req-2"])
    rejection_counts = iter([0, 2])
    monkeypatch.setattr(
        retry,
        "verify_host",
        lambda **_kwargs: {"region": "us-east-1", "instance_type": "g6.xlarge", "gpu": "NVIDIA L4"},
    )
    monkeypatch.setattr(retry, "_token_file", lambda _path: {"research": "synthetic"})
    monkeypatch.setattr(retry, "_ready", ready)
    monkeypatch.setattr(retry, "_redis_state", lambda *_args: {"counter": 0})
    monkeypatch.setattr(retry, "_state_clear", lambda *_args: True)
    monkeypatch.setattr(retry, "_active_counts", lambda: {"gauge": 0})
    monkeypatch.setattr(retry, "_backend_error_count", lambda: 0)
    monkeypatch.setattr(retry, "_pre_dispatch_rejection_count", lambda: next(rejection_counts))
    monkeypatch.setattr(retry, "_compose", lambda *_args, **_kwargs: SimpleNamespace(stdout=""))
    monkeypatch.setattr(retry, "_vllm_service_state", lambda: "exited (0)")
    monkeypatch.setattr(
        retry, "_request", lambda _token: (503, next(request_ids), "model tokenizer unavailable")
    )
    monkeypatch.setattr(retry, "_restore_vllm", lambda: 12.5)
    monkeypatch.setattr(retry, "_wait_clear", lambda: None)
    monkeypatch.setattr(retry, "run_smoke", lambda **_kwargs: {"passed": True})

    result = retry.run(tmp_path / "unused-token-file")

    assert result["failed_attempt_statuses"] == [503, 503]
    assert result["failed_attempt_details"] == ["model tokenizer unavailable"] * 2
    assert result["distinct_gateway_request_ids"] == 2
    assert result["gateway_pre_dispatch_rejection_metric_delta"] == 2
    assert result["gateway_backend_error_metric_delta"] == 0
    assert result["passed"] is True
