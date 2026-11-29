from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Protocol

from inference_gateway.models import ChatCompletionRequest, Usage


@dataclass(frozen=True)
class BackendCompletion:
    """Completed response fields needed by OpenAI-compatible callers."""

    content: str
    usage: Usage
    duration_ms: float
    finish_reason: str = "stop"


@dataclass(frozen=True)
class BackendStreamChunk:
    """Internal text, finish, or final-usage event from a streaming backend."""

    content: str | None = None
    usage: Usage | None = None
    finish_reason: str | None = None


class InferenceBackend(Protocol):
    async def complete(self, request: ChatCompletionRequest) -> BackendCompletion: ...
    async def stream(
        self, request: ChatCompletionRequest
    ) -> AsyncIterator[str | BackendStreamChunk]: ...
    async def health(self) -> bool: ...
