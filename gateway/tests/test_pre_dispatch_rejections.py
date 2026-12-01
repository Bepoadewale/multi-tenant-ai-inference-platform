"""Rejections that happen before a completion is dispatched must carry a request ID and be counted.

These paths write no usage record, so the request-ID header and the
inference_gateway_pre_dispatch_rejections_total counter are the only evidence an operator
or a fault drill has for them.
"""

import asyncio

import pytest
from fastapi import HTTPException
from inference_gateway.backends import vllm
from inference_gateway.catalog.store import Catalog
from inference_gateway.models import ChatCompletionRequest, ChatMessage
from inference_gateway.services.gateway import GatewayService
from prometheus_client import REGISTRY

METRIC = "inference_gateway_pre_dispatch_rejections_total"


def chat_request(model: str = "chat-default") -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model=model,
        messages=[ChatMessage(role="user", content="hello platform")],
        max_tokens=5,
        stream=False,
    )


def rejection_count(tenant: str, model: str, reason: str) -> float:
    value = REGISTRY.get_sample_value(METRIC, {"tenant": tenant, "model": model, "reason": reason})
    return value or 0.0


def use_vllm_backend(service: GatewayService, backend: vllm.VllmBackend) -> None:
    service.catalog.models["chat-default"].runtime = "vllm"
    service.backend_for = lambda _model, _target: backend


def test_no_healthy_backend_returns_request_id_and_is_counted():
    service = GatewayService()
    for target in service.catalog.models["chat-default"].targets:
        target.healthy = False
    before = rejection_count("team-search", "chat-default", "no_healthy_backend")

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(Catalog().tenant("team-search"), chat_request()))

    assert rejected.value.status_code == 503
    assert rejected.value.headers["Retry-After"] == "5"
    assert rejected.value.headers["X-Request-ID"]
    assert rejection_count("team-search", "chat-default", "no_healthy_backend") == before + 1


def test_unauthorized_model_returns_request_id_and_is_counted():
    service = GatewayService()
    before = rejection_count("team-payments", "embeddings", "unauthorized_model")

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(Catalog().tenant("team-payments"), chat_request("embeddings")))

    assert rejected.value.status_code == 403
    assert rejected.value.headers["X-Request-ID"]
    assert rejection_count("team-payments", "embeddings", "unauthorized_model") == before + 1


def test_tokenizer_unavailable_returns_request_id_and_is_counted_without_dispatch():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")
    dispatched = []

    async def fail_tokenizer(_request):
        raise RuntimeError("tokenizer endpoint unavailable")

    async def record_completion(*_args, **_kwargs):
        dispatched.append(True)
        raise AssertionError("completion must not be dispatched when the tokenizer fails")

    backend.count_tokens = fail_tokenizer
    backend.complete = record_completion
    use_vllm_backend(service, backend)
    before = rejection_count("team-search", "chat-default", "tokenizer_unavailable")

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(Catalog().tenant("team-search"), chat_request()))

    assert rejected.value.status_code == 503
    assert rejected.value.detail == "model tokenizer unavailable"
    assert rejected.value.headers["X-Request-ID"]
    assert dispatched == []
    assert rejection_count("team-search", "chat-default", "tokenizer_unavailable") == before + 1


def test_successful_request_does_not_increment_rejection_counter():
    service = GatewayService()
    before = {
        reason: rejection_count("team-search", "chat-default", reason)
        for reason in ("no_healthy_backend", "unauthorized_model", "tokenizer_unavailable")
    }

    result = asyncio.run(service.chat(Catalog().tenant("team-search"), chat_request()))

    assert result["usage"]["total_tokens"] > 0
    for reason, value in before.items():
        assert rejection_count("team-search", "chat-default", reason) == value
