import io
from types import SimpleNamespace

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
