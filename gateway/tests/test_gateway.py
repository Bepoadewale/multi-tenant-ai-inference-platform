import asyncio

import pytest
from fastapi import HTTPException
from inference_gateway.catalog.store import Catalog
from inference_gateway.limiting import redis_service
from inference_gateway.limiting.service import AdmissionReservation
from inference_gateway.models import ChatCompletionRequest, ChatMessage
from inference_gateway.services.gateway import GatewayService


def request(model="chat-default", max_tokens=5):
    return ChatCompletionRequest(
        model=model,
        messages=[ChatMessage(role="user", content="hello platform")],
        max_tokens=max_tokens,
    )


def test_authorized_completion_is_metered():
    service = GatewayService()
    result = asyncio.run(service.chat(Catalog().tenant("team-search"), request()))
    assert result["usage"]["total_tokens"] > 0
    assert service.meter.tenant_summary("team-search")["requests"] == 1


def test_model_authorization_is_tenant_scoped():
    with pytest.raises(HTTPException, match="not authorized"):
        asyncio.run(GatewayService().chat(Catalog().tenant("team-payments"), request("embeddings")))


def test_one_tenant_limit_does_not_affect_another():
    service, catalog = GatewayService(), Catalog()
    payments = catalog.tenant("team-payments")
    for _ in range(payments.quotas.requests_per_minute):
        asyncio.run(service.chat(payments, request()))
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.chat(payments, request()))
    assert error.value.status_code == 429
    assert (
        asyncio.run(service.chat(catalog.tenant("team-search"), request()))["object"]
        == "chat.completion"
    )


def test_unhealthy_backends_fail_closed():
    service = GatewayService()
    service.catalog.models["chat-default"].targets[0].healthy = False
    service.catalog.models["chat-default"].targets[1].healthy = False
    with pytest.raises(HTTPException) as error:
        asyncio.run(service.chat(Catalog().tenant("team-search"), request()))
    assert error.value.status_code == 503


def test_redis_admission_outage_fails_closed_and_releases_capacity():
    class UnavailableRedis:
        async def eval(self, *_args):
            raise redis_service.redis.RedisError("test Redis outage")

    service = GatewayService()
    limiter = redis_service.RedisTenantLimiter("redis://unavailable.test/0")
    limiter.client = UnavailableRedis()
    service.limiter = limiter
    tenant = Catalog().tenant("team-search")

    with pytest.raises(HTTPException) as error:
        asyncio.run(service.chat(tenant, request()))

    assert error.value.status_code == 503
    assert error.value.detail == "shared admission unavailable"
    assert service.capacity.pool_allocated == 0


def test_request_concurrency_admission_happens_before_gpu_capacity(monkeypatch):
    service = GatewayService()
    tenant = Catalog().tenant("research")
    calls = []

    async def reject_request_admission(*_args):
        calls.append("request_admission")
        raise HTTPException(429, "tenant concurrent_requests quota exceeded")

    async def should_not_reserve_gpu_capacity(*_args):
        calls.append("gpu_capacity")
        raise AssertionError("a request rejected by the tenant ledger cannot reserve GPU capacity")

    monkeypatch.setattr(service, "_admit", reject_request_admission)
    monkeypatch.setattr(service, "_admit_capacity", should_not_reserve_gpu_capacity)

    with pytest.raises(HTTPException, match="concurrent_requests"):
        asyncio.run(service.chat(tenant, request()))

    assert calls == ["request_admission"]


def test_gpu_capacity_rejection_releases_tenant_request_reservation(monkeypatch):
    service = GatewayService()
    tenant = Catalog().tenant("research")
    reservation = AdmissionReservation("test-request", 0)
    calls = []

    async def admit_request(*_args):
        calls.append("request_admission")
        return reservation

    async def reject_gpu_capacity(*_args):
        calls.append("gpu_capacity")
        raise HTTPException(429, "simulated GPU tenant capacity quota exceeded")

    async def release_request(_tenant, actual_reservation, actual_tokens):
        assert actual_reservation is reservation
        assert actual_tokens == 0
        calls.append("release_request")

    def start_lease(*_args):
        calls.append("start_capacity_lease")
        return reservation

    async def stop_lease(actual_task):
        assert actual_task is reservation
        calls.append("stop_capacity_lease")

    monkeypatch.setattr(service, "_admit", admit_request)
    monkeypatch.setattr(service, "_admit_capacity", reject_gpu_capacity)
    monkeypatch.setattr(service, "_release", release_request)
    monkeypatch.setattr(service, "_start_lease_watch", start_lease)
    monkeypatch.setattr(service, "_stop_lease_watch", stop_lease)

    with pytest.raises(HTTPException, match="simulated GPU tenant capacity"):
        asyncio.run(service.chat(tenant, request()))

    assert calls == [
        "request_admission",
        "start_capacity_lease",
        "gpu_capacity",
        "stop_capacity_lease",
        "release_request",
    ]
