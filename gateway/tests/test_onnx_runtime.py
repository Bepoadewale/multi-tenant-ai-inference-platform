import asyncio

from inference_gateway.backends.onnx import OnnxRuntimeBackend
from inference_gateway.models import ChatCompletionRequest, ChatMessage


def test_cpu_onnx_runtime_executes_real_model():
    backend = OnnxRuntimeBackend()
    completion = asyncio.run(
        backend.complete(
            ChatCompletionRequest(
                model="chat-default",
                messages=[ChatMessage(role="user", content="this is good and safe")],
            )
        )
    )
    assert "classification=positive" in completion.content
    assert completion.usage.total_tokens > 0
    assert completion.duration_ms >= 0
    assert completion.finish_reason == "stop"
    assert asyncio.run(backend.health())
