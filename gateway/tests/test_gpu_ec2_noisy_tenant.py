import io
from concurrent.futures import Future

import pytest
from inference_gateway.services.gateway import GatewayService
from prometheus_client import REGISTRY, generate_latest

import scripts.gpu_ec2_noisy_tenant as noisy_tenant
from scripts.gpu_ec2_noisy_tenant import validate_trial


def _success(tenant: str, port: int) -> tuple[str, int, tuple[int, bytes]]:
    return tenant, port, (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":9}}')


def _rejected(reason: str) -> tuple[str, int, tuple[int, bytes]]:
    return "research", 8082, (429, f'{{"detail":"{reason}"}}'.encode())


def _clear_state() -> tuple[dict[str, int], dict[str, int]]:
    return ({"leases": 0, "reservations": 0, "gpu_allocated": 0}, {"research": 0, "support": 0})


def test_noisy_tenant_is_rejected_while_other_tenant_succeeds():
    redis_state, active = _clear_state()
    summaries = validate_trial(
        [
            _success("research", 8081),
            _rejected("tenant queue wait exceeded"),
            _success("customer-support", 8082),
        ],
        redis_state,
        active,
        overlap_observed=True,
    )
    assert [item["status"] for item in summaries] == [200, 429, 200]


def test_gpu_capacity_rejection_is_not_accepted_as_tenant_isolation():
    redis_state, active = _clear_state()
    with pytest.raises(
        RuntimeError, match="request was not rejected by its tenant concurrency limit"
    ):
        validate_trial(
            [
                _success("research", 8081),
                _rejected("simulated GPU tenant capacity quota exceeded"),
                _success("customer-support", 8082),
            ],
            redis_state,
            active,
            overlap_observed=True,
        )


def test_other_tenant_must_remain_serviceable():
    redis_state, active = _clear_state()
    with pytest.raises(RuntimeError, match="other tenant did not remain serviceable"):
        validate_trial(
            [
                _success("research", 8081),
                _rejected("tenant concurrent_requests quota exceeded"),
                ("customer-support", 8082, (429, b'{"detail":"temporary capacity issue"}')),
            ],
            redis_state,
            active,
            overlap_observed=True,
        )


def test_stale_redis_or_gateway_state_fails_validation():
    redis_state, active = _clear_state()
    redis_state["research_reservations"] = 1
    with pytest.raises(RuntimeError, match="state or a gateway active gauge remained nonzero"):
        validate_trial(
            [
                _success("research", 8081),
                _rejected("tenant queue wait exceeded"),
                _success("customer-support", 8082),
            ],
            redis_state,
            active,
            overlap_observed=True,
        )


def test_rejection_reason_is_sanitized():
    redis_state, active = _clear_state()
    with pytest.raises(RuntimeError) as caught:
        validate_trial(
            [
                _success("research", 8081),
                _rejected("private synthetic payload detail"),
                _success("customer-support", 8082),
            ],
            redis_state,
            active,
            overlap_observed=True,
        )
    assert "private synthetic payload detail" not in str(caught.value)


def test_other_tenant_success_after_research_finishes_is_not_overlap():
    redis_state, active = _clear_state()
    with pytest.raises(RuntimeError, match="while research remained active"):
        validate_trial(
            [
                _success("research", 8081),
                _rejected("tenant queue wait exceeded"),
                _success("customer-support", 8082),
            ],
            redis_state,
            active,
            overlap_observed=False,
        )


def test_missing_active_metric_fails_closed(monkeypatch):
    monkeypatch.setattr(
        noisy_tenant, "urlopen", lambda *_args, **_kwargs: io.BytesIO(b"# no gauge\n")
    )
    with pytest.raises(RuntimeError, match="active-request metric is missing"):
        noisy_tenant._active_count(8081, "research")


def test_active_metric_zero_is_observed(monkeypatch):
    monkeypatch.setattr(
        noisy_tenant,
        "urlopen",
        lambda *_args, **_kwargs: io.BytesIO(
            b'inference_gateway_active_requests{tenant="research"} 0\n'
        ),
    )
    assert noisy_tenant._active_count(8081, "research") == 0


def test_overlap_requires_both_tenants_active_while_research_future_is_pending(monkeypatch):
    future = Future()
    monkeypatch.setattr(
        noisy_tenant,
        "_active_count",
        lambda port, tenant: (
            1 if (port, tenant) in {(8081, "research"), (8082, "customer-support")} else 0
        ),
    )
    assert noisy_tenant._overlap_active(future, 8081, 8082)
    future.set_result((200, b"{}"))
    assert not noisy_tenant._overlap_active(future, 8081, 8082)


def test_overlap_is_false_without_customer_support_active_gauge(monkeypatch):
    future = Future()
    monkeypatch.setattr(
        noisy_tenant,
        "_active_count",
        lambda _port, tenant: 1 if tenant == "research" else 0,
    )
    assert not noisy_tenant._overlap_active(future, 8081, 8082)


def test_support_response_must_complete_before_research_request(monkeypatch):
    future = Future()
    monkeypatch.setattr(noisy_tenant, "_active_count", lambda *_args: 1)
    noisy_tenant._require_research_still_active(future)
    future.set_result((200, b"{}"))
    with pytest.raises(
        RuntimeError, match="customer-support response completed after research ended"
    ):
        noisy_tenant._require_research_still_active(future)


def test_gateway_initializes_configured_tenant_gauges_to_zero():
    service = GatewayService()
    metrics = generate_latest(REGISTRY).decode()
    for tenant in service.catalog.tenants.values():
        assert f'inference_gateway_active_requests{{tenant="{tenant.id}"}} 0.0' in metrics
        assert f'inference_gateway_queue_depth{{tenant="{tenant.id}"}} 0.0' in metrics
