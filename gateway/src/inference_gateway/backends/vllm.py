"""OpenAI-compatible vLLM adapter; tenant policy remains exclusively in the gateway."""

import json
import os
from collections.abc import AsyncIterator
from time import perf_counter

import httpx
from inference_gateway.backends.base import BackendCompletion, BackendStreamChunk
from inference_gateway.models import ChatCompletionRequest, Usage


class VllmBackend:
    def __init__(self, base_url: str, model_id: str, timeout_seconds: float | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_id = model_id
        self.timeout_seconds = timeout_seconds or float(
            os.getenv("INFERENCE_BACKEND_TIMEOUT_SECONDS", "30")
        )

    def _payload(self, request: ChatCompletionRequest, stream: bool) -> dict:
        payload = {
            "model": self.model_id,
            "messages": [message.model_dump() for message in request.messages],
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
            "stream": stream,
        }
        if stream:
            payload["stream_options"] = {"include_usage": True}
        return payload

    async def count_tokens(self, request: ChatCompletionRequest) -> tuple[int, int]:
        """Return the rendered prompt token count and the server context limit."""
        timeout_seconds = min(
            self.timeout_seconds,
            float(os.getenv("INFERENCE_TOKENIZER_TIMEOUT_SECONDS", "3")),
        )
        payload = {
            "model": self.model_id,
            "messages": [message.model_dump() for message in request.messages],
            "add_generation_prompt": True,
            "return_token_strs": False,
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url, timeout=timeout_seconds
            ) as client:
                response = await client.post("/tokenize", json=payload)
                response.raise_for_status()
            result = response.json()
            count, max_model_len = result.get("count"), result.get("max_model_len")
            if (
                type(count) is not int
                or count < 0
                or type(max_model_len) is not int
                or max_model_len < 1
            ):
                raise ValueError("tokenizer response has invalid count or context length")
            return count, max_model_len
        except (httpx.HTTPError, ValueError, TypeError, AttributeError) as error:
            raise RuntimeError("vLLM tokenization request failed") from error

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=3) as client:
                return (await client.get("/health")).is_success
        except httpx.HTTPError:
            return False

    async def complete(self, request: ChatCompletionRequest) -> BackendCompletion:
        started = perf_counter()
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url, timeout=self.timeout_seconds
            ) as client:
                response = await client.post(
                    "/v1/chat/completions", json=self._payload(request, False)
                )
                response.raise_for_status()
        except httpx.HTTPError as error:
            raise RuntimeError("vLLM request failed") from error
        payload = response.json()
        usage = Usage(**payload["usage"])
        choice = payload["choices"][0]
        content = choice["message"]["content"]
        finish_reason = choice.get("finish_reason")
        if not isinstance(finish_reason, str) or not finish_reason:
            raise RuntimeError("vLLM returned a completion without a finish reason")
        # vLLM non-streaming does not expose true TTFT; record it only from streaming instrumentation.
        return BackendCompletion(
            content=content,
            usage=usage,
            duration_ms=(perf_counter() - started) * 1000,
            finish_reason=finish_reason,
        )

    async def stream(self, request: ChatCompletionRequest) -> AsyncIterator[BackendStreamChunk]:
        # Streaming is intentionally not retried: a client can have received partial output.
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url, timeout=self.timeout_seconds
            ) as client:
                async with client.stream(
                    "POST", "/v1/chat/completions", json=self._payload(request, True)
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line.removeprefix("data:").strip()
                        if data == "[DONE]":
                            break
                        payload = json.loads(data)
                        if not isinstance(payload, dict):
                            raise TypeError("vLLM stream event must be an object")
                        if "error" in payload:
                            raise ValueError("vLLM returned an error event")
                        raw_usage = payload.get("usage")
                        usage = Usage(**raw_usage) if raw_usage is not None else None
                        if usage is not None:
                            yield BackendStreamChunk(usage=usage)
                        choices = payload.get("choices", [])
                        if choices:
                            choice = choices[0]
                            if not isinstance(choice, dict):
                                raise TypeError("vLLM stream choice must be an object")
                            delta = choice.get("delta", {})
                            if not isinstance(delta, dict):
                                raise TypeError("vLLM stream delta must be an object")
                            content = delta.get("content")
                            if content is not None and not isinstance(content, str):
                                raise TypeError("vLLM stream content must be text")
                            finish_reason = choice.get("finish_reason")
                            if finish_reason is not None and (
                                not isinstance(finish_reason, str) or not finish_reason
                            ):
                                raise TypeError("vLLM stream finish reason must be non-empty text")
                            if content or finish_reason is not None:
                                yield BackendStreamChunk(
                                    content=content,
                                    finish_reason=finish_reason,
                                )
        except (
            httpx.HTTPError,
            json.JSONDecodeError,
            KeyError,
            TypeError,
            ValueError,
            AttributeError,
        ) as error:
            raise RuntimeError("vLLM stream failed") from error
