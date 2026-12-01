import asyncio
import json

import httpx
import pytest
from fastapi import HTTPException
from inference_gateway.backends import vllm
from inference_gateway.backends.base import BackendCompletion, BackendStreamChunk
from inference_gateway.catalog.store import Catalog
from inference_gateway.limiting.service import TenantLimiter
from inference_gateway.metering.redis_service import RedisMeter
from inference_gateway.models import (
    ChatCompletionRequest,
    ChatMessage,
    StreamOptions,
    Usage,
    UsageRecord,
)
from inference_gateway.services.gateway import GatewayService


def chat_request(stream: bool = True, include_usage: bool = False) -> ChatCompletionRequest:
    return ChatCompletionRequest(
        model="chat-default",
        messages=[ChatMessage(role="user", content="hello platform")],
        max_tokens=8,
        stream=stream,
        stream_options=StreamOptions(include_usage=include_usage) if include_usage else None,
    )


def use_vllm_backend(service: GatewayService, backend: vllm.VllmBackend) -> None:
    service.catalog.models["chat-default"].runtime = "vllm"
    service.backend_for = lambda _model, _target: backend


def test_vllm_stream_requests_and_parses_final_usage(monkeypatch):
    seen = {}
    response_body = "".join(
        [
            'data: {"choices":[{"delta":{"content":"hello "}}]}\n\n',
            'data: {"choices":[{"delta":{"content":"world"}}]}\n\n',
            'data: {"choices":[{"delta":{},"finish_reason":"length"}]}\n\n',
            'data: {"choices":[],"usage":{"prompt_tokens":3,"completion_tokens":2,"total_tokens":5}}\n\n',
            "data: [DONE]\n\n",
        ]
    )

    async def handle(request: httpx.Request) -> httpx.Response:
        seen["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=response_body,
        )

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def collect():
        return [event async for event in backend.stream(chat_request())]

    events = asyncio.run(collect())
    assert seen["payload"]["stream_options"] == {"include_usage": True}
    assert [event.content for event in events if event.content] == ["hello ", "world"]
    assert [event.finish_reason for event in events if event.finish_reason] == ["length"]
    assert events[-1].usage == Usage(prompt_tokens=3, completion_tokens=2, total_tokens=5)


def test_vllm_non_streaming_completion_sends_alias_and_parses_usage(monkeypatch):
    seen = {}

    async def handle(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "model": "gpu-default",
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": "hello from L4"},
                        "finish_reason": "length",
                    }
                ],
                "usage": {
                    "prompt_tokens": 3,
                    "completion_tokens": 3,
                    "total_tokens": 6,
                },
            },
        )

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "gpu-default")

    completion = asyncio.run(backend.complete(chat_request(stream=False)))

    assert seen["url"].endswith("/v1/chat/completions")
    assert seen["payload"]["model"] == "gpu-default"
    assert seen["payload"]["stream"] is False
    assert completion.content == "hello from L4"
    assert completion.usage == Usage(prompt_tokens=3, completion_tokens=3, total_tokens=6)
    assert completion.duration_ms >= 0
    assert completion.finish_reason == "length"


def test_vllm_non_streaming_completion_rejects_missing_finish_reason(monkeypatch):
    async def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "partial"}, "finish_reason": None}
                ],
                "usage": {
                    "prompt_tokens": 1,
                    "completion_tokens": 1,
                    "total_tokens": 2,
                },
            },
        )

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "gpu-default")

    with pytest.raises(RuntimeError, match="without a finish reason"):
        asyncio.run(backend.complete(chat_request(stream=False)))


def test_vllm_stream_rejects_malformed_server_event(monkeypatch):
    async def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=b"data: {not-json}\n\n",
        )

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def collect():
        return [event async for event in backend.stream(chat_request())]

    with pytest.raises(RuntimeError, match="vLLM stream failed"):
        asyncio.run(collect())


def test_vllm_stream_rejects_upstream_error_event(monkeypatch):
    async def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=(
                b'data: {"choices":[{"delta":{"content":"partial"}}]}\n\n'
                b'data: {"error":{"message":"engine failed"}}\n\n'
            ),
        )

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")
    events = []

    async def collect():
        async for event in backend.stream(chat_request()):
            events.append(event)

    with pytest.raises(RuntimeError, match="vLLM stream failed"):
        asyncio.run(collect())
    assert [event.content for event in events if event.content] == ["partial"]


def test_gateway_uses_final_usage_and_measures_first_content_time():
    service = GatewayService()

    class UsageBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="hello ")
            yield BackendStreamChunk(content="world")
            yield BackendStreamChunk(finish_reason="length")
            yield BackendStreamChunk(
                usage=Usage(prompt_tokens=3, completion_tokens=2, total_tokens=5)
            )

    service.backend_for = lambda _model, _target: UsageBackend()
    tenant = Catalog().tenant("team-search")

    async def consume():
        response = await service.chat(tenant, chat_request(include_usage=True))
        return [chunk async for chunk in response.body_iterator]

    chunks = asyncio.run(consume())
    record = service.meter.records[-1]
    assert "hello " in "".join(chunks)
    assert record.usage == Usage(prompt_tokens=3, completion_tokens=2, total_tokens=5)
    assert record.ttft_ms is not None
    assert record.outcome == "success"
    assert record.usage_source == "backend_reported"
    body = "".join(chunks)
    assert '"choices": [], "usage": {"prompt_tokens": 3' in body
    finish_position = body.index('"delta": {}, "finish_reason": "length"')
    usage_position = body.index('"choices": [], "usage":')
    assert finish_position < usage_position < body.index("data: [DONE]")


def test_gateway_records_cancelled_stream_and_releases_local_slots():
    service = GatewayService()

    class WaitingBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="partial")
            await asyncio.Event().wait()

    service.backend_for = lambda _model, _target: WaitingBackend()
    tenant = Catalog().tenant("team-search")

    async def cancel_after_first_chunk():
        response = await service.chat(tenant, chat_request())
        stream = response.body_iterator
        await stream.__anext__()
        pending = asyncio.create_task(stream.__anext__())
        await asyncio.sleep(0)
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        return service.meter.records[-1]

    record = asyncio.run(cancel_after_first_chunk())
    assert record.outcome == "cancelled"
    assert record.usage.completion_tokens == 1
    assert not service.limiter.active[tenant.id]


def test_gateway_records_unclassified_stream_termination_as_cancelled():
    service = GatewayService()

    class StreamInterrupted(BaseException):
        pass

    class InterruptedBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="partial")
            raise StreamInterrupted

    service.backend_for = lambda _model, _target: InterruptedBackend()
    tenant = Catalog().tenant("team-search")

    async def consume_until_interrupted():
        response = await service.chat(tenant, chat_request())
        stream = response.body_iterator
        await stream.__anext__()
        with pytest.raises(StreamInterrupted):
            await stream.__anext__()
        return service.meter.records[-1]

    record = asyncio.run(consume_until_interrupted())
    assert record.outcome == "cancelled"
    assert record.usage.completion_tokens == 1
    assert not service.limiter.active[tenant.id]


def test_gateway_shields_outcome_recording_when_stream_is_cancelled():
    service = GatewayService()
    tenant = Catalog().tenant("team-search")
    recorded = []

    class WaitingBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="partial")
            await asyncio.Event().wait()

    service.backend_for = lambda _model, _target: WaitingBackend()

    async def verify_recording_survives_cancellation():
        recording_started = asyncio.Event()
        finish_recording = asyncio.Event()

        async def delayed_meter_record(record):
            recording_started.set()
            await finish_recording.wait()
            recorded.append(record)

        service.meter.record = delayed_meter_record
        stream = (await service.chat(tenant, chat_request())).body_iterator
        await stream.__anext__()
        pending = asyncio.create_task(stream.__anext__())
        await asyncio.sleep(0)
        pending.cancel()
        await recording_started.wait()
        # A second disconnect cancellation during the asynchronous Redis write
        # must not cancel the shared outcome-recording task.
        pending.cancel()
        await asyncio.sleep(0)
        assert not pending.done()
        finish_recording.set()
        with pytest.raises(asyncio.CancelledError):
            await pending

    asyncio.run(verify_recording_survives_cancellation())
    assert len(recorded) == 1
    assert recorded[0].outcome == "cancelled"


def test_gateway_bounds_stalled_outcome_recording_before_releasing_slots(monkeypatch):
    monkeypatch.setattr(
        "inference_gateway.services.gateway.OUTCOME_RECORD_TIMEOUT_SECONDS", 0.01
    )
    service = GatewayService()
    tenant = Catalog().tenant("team-search")
    recording_cancelled = asyncio.Event()

    class WaitingBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="partial")
            await asyncio.Event().wait()

    async def stalled_meter_record(_record):
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            recording_cancelled.set()
            raise

    service.backend_for = lambda _model, _target: WaitingBackend()
    service.meter.record = stalled_meter_record

    async def cancel_after_first_chunk():
        stream = (await service.chat(tenant, chat_request())).body_iterator
        await stream.__anext__()
        pending = asyncio.create_task(stream.__anext__())
        await asyncio.sleep(0)
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        await recording_cancelled.wait()

    asyncio.run(cancel_after_first_chunk())
    assert not service.limiter.active[tenant.id]


def test_gateway_records_stream_failure_and_releases_local_slots():
    service = GatewayService()

    class FailingBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="partial output")
            raise RuntimeError("upstream connection ended")

    service.backend_for = lambda _model, _target: FailingBackend()
    tenant = Catalog().tenant("team-search")

    async def consume_until_failure():
        response = await service.chat(tenant, chat_request())
        async for _chunk in response.body_iterator:
            pass

    with pytest.raises(RuntimeError, match="inference stream failed"):
        asyncio.run(consume_until_failure())

    assert service.meter.records[-1].outcome == "stream_error"
    assert service.meter.records[-1].usage_source == "gateway_estimate"
    assert not service.limiter.active[tenant.id]


def test_gateway_hides_usage_chunk_when_client_did_not_request_it():
    service = GatewayService()

    class UsageBackend:
        async def stream(self, _request):
            yield BackendStreamChunk(content="hello")
            yield BackendStreamChunk(
                usage=Usage(prompt_tokens=3, completion_tokens=1, total_tokens=4)
            )

    service.backend_for = lambda _model, _target: UsageBackend()
    tenant = Catalog().tenant("team-search")

    async def consume():
        response = await service.chat(tenant, chat_request())
        return "".join([chunk async for chunk in response.body_iterator])

    body = asyncio.run(consume())
    assert '"usage":' not in body
    assert '"delta": {}, "finish_reason": "stop"' in body
    assert service.meter.records[-1].usage_source == "backend_reported"


def test_gateway_emits_estimated_usage_for_string_stream_backend():
    service = GatewayService()

    class StringBackend:
        async def stream(self, _request):
            yield "hello "
            yield "world"

    service.backend_for = lambda _model, _target: StringBackend()
    tenant = Catalog().tenant("team-search")

    async def consume():
        response = await service.chat(tenant, chat_request(include_usage=True))
        return "".join([chunk async for chunk in response.body_iterator])

    body = asyncio.run(consume())
    assert body.count('"choices": [], "usage":') == 1
    assert body.index('"choices": [], "usage":') < body.index("data: [DONE]")
    assert '"delta": {}, "finish_reason": "stop"' in body
    record = service.meter.records[-1]
    assert record.usage_source == "gateway_estimate"
    assert record.usage.completion_tokens == 2


def test_redis_meter_persists_usage_source():
    class Pipeline:
        def __init__(self):
            self.request_fields = None

        def xadd(self, _key, fields, **_kwargs):
            self.event_fields = fields

        def hset(self, key, mapping=None, *_args):
            if key.startswith("inference:usage-request:"):
                self.request_fields = mapping

        def expire(self, *_args):
            pass

        def hincrby(self, *_args):
            pass

        async def execute(self):
            return []

    class RedisClient:
        def __init__(self):
            self.commands = Pipeline()

        def pipeline(self, **_kwargs):
            return self.commands

    meter = RedisMeter.__new__(RedisMeter)
    meter.client = RedisClient()
    record = UsageRecord(
        tenant_id="team-search",
        model="chat-default",
        backend="vllm",
        deployment_version="candidate-1",
        usage=Usage(prompt_tokens=3, completion_tokens=1, total_tokens=4),
        usage_source="backend_reported",
        latency_ms=8.0,
        ttft_ms=2.0,
        streaming=True,
        outcome="success",
    )

    asyncio.run(meter.record(record))

    assert meter.client.commands.request_fields["usage_source"] == "backend_reported"
    assert meter.client.commands.event_fields["usage_source"] == "backend_reported"


def test_non_stream_backend_duration_is_not_reported_as_ttft():
    service = GatewayService()
    tenant = Catalog().tenant("team-search")

    asyncio.run(service.chat(tenant, chat_request(stream=False)))

    record = service.meter.records[-1]
    assert record.ttft_ms is None
    assert record.usage_source == "gateway_estimate"


def test_vllm_tokenizer_uses_chat_template_and_validates_response(monkeypatch):
    seen = {}

    async def handle(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"count": 7, "max_model_len": 4096, "tokens": []})

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    assert asyncio.run(backend.count_tokens(chat_request())) == (7, 4096)
    assert seen["url"].endswith("/tokenize")
    assert seen["payload"]["model"] == "qwen-test"
    assert seen["payload"]["messages"] == [{"role": "user", "content": "hello platform"}]
    assert seen["payload"]["add_generation_prompt"] is True
    assert seen["payload"]["return_token_strs"] is False


def test_vllm_tokenizer_rejects_malformed_response(monkeypatch):
    async def handle(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"count": "seven", "max_model_len": 4096})

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    with pytest.raises(RuntimeError, match="vLLM tokenization request failed"):
        asyncio.run(backend.count_tokens(chat_request()))


def test_vllm_tokenizer_uses_short_timeout_and_wraps_timeout(monkeypatch):
    seen = {}

    async def handle(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("test tokenizer timeout", request=request)

    real_async_client = httpx.AsyncClient

    def client_with_mock(*args, **kwargs):
        seen["timeout"] = kwargs["timeout"]
        kwargs["transport"] = httpx.MockTransport(handle)
        return real_async_client(*args, **kwargs)

    monkeypatch.setenv("INFERENCE_TOKENIZER_TIMEOUT_SECONDS", "0.2")
    monkeypatch.setattr(vllm.httpx, "AsyncClient", client_with_mock)
    backend = vllm.VllmBackend("http://model.test", "qwen-test", timeout_seconds=30)

    with pytest.raises(RuntimeError, match="vLLM tokenization request failed"):
        asyncio.run(backend.count_tokens(chat_request()))

    assert seen["timeout"] == 0.2


def test_gateway_reserves_exact_prompt_and_output_cap_before_vllm_inference():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def count_tokens(_request):
        return 11, 4096

    async def complete(_request):
        return BackendCompletion(
            content="answer",
            usage=Usage(prompt_tokens=11, completion_tokens=3, total_tokens=14),
            duration_ms=1.0,
            finish_reason="length",
        )

    backend.count_tokens = count_tokens
    backend.complete = complete
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")

    response = asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert response["choices"][0]["finish_reason"] == "length"
    assert response["usage"]["total_tokens"] == 14
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 14
    assert not service.limiter.active[tenant.id]


def test_onnx_model_with_http_target_does_not_call_vllm_tokenizer():
    """Only a model declared as vLLM needs the vLLM-specific tokenizer route."""
    service = GatewayService()
    backend = vllm.VllmBackend("http://onnx-runtime.test", "fixture-model")
    tokenizer_called = False

    async def count_tokens(_request):
        nonlocal tokenizer_called
        tokenizer_called = True
        raise RuntimeError("ONNX target has no vLLM tokenizer route")

    async def complete(_request):
        return BackendCompletion(
            content="classification=positive",
            usage=Usage(prompt_tokens=2, completion_tokens=1, total_tokens=3),
            duration_ms=1.0,
        )

    backend.count_tokens = count_tokens
    backend.complete = complete
    service.backend_for = lambda _model, _target: backend
    tenant = Catalog().tenant("team-search")

    response = asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert response["choices"][0]["message"]["content"] == "classification=positive"
    assert tokenizer_called is False


def test_gateway_rejects_context_overflow_and_releases_preflight_reservation():
    service = GatewayService()
    service.catalog.models["chat-default"].max_model_len = 16
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def count_tokens(_request):
        return 11, 4096

    backend.count_tokens = count_tokens
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert rejected.value.status_code == 413
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 0
    assert not service.limiter.active[tenant.id]
    assert service.capacity.pool_allocated == 0


def test_gateway_renews_admission_lease_during_slow_tokenizer_preflight():
    service = GatewayService()
    service.limiter = TenantLimiter(lease_seconds=0.03)
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def count_tokens(_request):
        await asyncio.sleep(0.1)
        return 2, 4096

    async def complete(_request):
        return BackendCompletion(
            content="answer",
            usage=Usage(prompt_tokens=2, completion_tokens=1, total_tokens=3),
            duration_ms=1.0,
        )

    backend.count_tokens = count_tokens
    backend.complete = complete
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")

    response = asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert response["usage"]["total_tokens"] == 3
    assert not service.limiter.active[tenant.id]
    assert not service.limiter.reservations[tenant.id]


def test_gateway_fails_closed_when_vllm_tokenizer_is_unavailable():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")

    async def fail_tokenizer(_request):
        raise RuntimeError("tokenizer endpoint unavailable")

    backend.count_tokens = fail_tokenizer
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert rejected.value.status_code == 503
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 0
    assert not service.limiter.active[tenant.id]
    assert service.capacity.pool_allocated == 0


def test_gateway_cancels_vllm_preflight_and_releases_reservations():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")
    tokenizer_started = asyncio.Event()

    async def wait_for_cancellation(_request):
        tokenizer_started.set()
        await asyncio.Event().wait()

    backend.count_tokens = wait_for_cancellation
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")

    async def cancel_request():
        task = asyncio.create_task(service.chat(tenant, chat_request(stream=False)))
        await asyncio.wait_for(tokenizer_started.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancel_request())

    assert not service.limiter.active[tenant.id]
    assert not service.limiter.reservations[tenant.id]
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 0
    assert service.capacity.pool_allocated == 0


def test_gateway_enforces_tenant_prompt_limit_before_inference():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")
    completed = False

    async def count_tokens(_request):
        return 21, 4096

    async def complete(_request):
        nonlocal completed
        completed = True
        return BackendCompletion(
            content="answer",
            usage=Usage(prompt_tokens=21, completion_tokens=1, total_tokens=22),
            duration_ms=1.0,
        )

    backend.count_tokens = count_tokens
    backend.complete = complete
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")
    tenant.quotas.max_input_tokens = 20

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert rejected.value.status_code == 413
    assert completed is False
    assert len(service.limiter.requests[tenant.id]) == 1
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 0
    assert not service.limiter.active[tenant.id]
    assert service.capacity.pool_allocated == 0


def test_gateway_rejects_exact_token_reservation_before_inference():
    service = GatewayService()
    backend = vllm.VllmBackend("http://model.test", "qwen-test")
    completed = False

    async def count_tokens(_request):
        return 11, 4096

    async def complete(_request):
        nonlocal completed
        completed = True
        return BackendCompletion(
            content="answer",
            usage=Usage(prompt_tokens=11, completion_tokens=1, total_tokens=12),
            duration_ms=1.0,
        )

    backend.count_tokens = count_tokens
    backend.complete = complete
    use_vllm_backend(service, backend)
    tenant = Catalog().tenant("team-search")
    tenant.quotas.tokens_per_minute = 18

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert rejected.value.status_code == 429
    assert completed is False
    assert len(service.limiter.requests[tenant.id]) == 1
    assert sum(value for _, _, value in service.limiter.tokens[tenant.id]) == 0
    assert not service.limiter.active[tenant.id]
    assert service.capacity.pool_allocated == 0


def test_gateway_enforces_tenant_output_limit_before_admission():
    service = GatewayService()
    tenant = Catalog().tenant("team-search")
    tenant.quotas.max_output_tokens = 4

    with pytest.raises(HTTPException) as rejected:
        asyncio.run(service.chat(tenant, chat_request(stream=False)))

    assert rejected.value.status_code == 413
    assert not service.limiter.requests[tenant.id]
    assert service.capacity.pool_allocated == 0
