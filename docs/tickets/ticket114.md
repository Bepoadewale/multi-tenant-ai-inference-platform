# Ticket 114: Preserve upstream completion reasons in gateway responses

## Objective

Make the gateway preserve the inference backend's completion reason in both
non-streaming and streaming OpenAI-compatible responses. Keep the existing CPU ONNX,
mock, and vLLM paths working through one explicit backend result type.

## Current state

The vLLM adapter parsed the final streamed usage but discarded `finish_reason`. The
gateway therefore could not distinguish a normal stop from a length-limited response,
and non-streaming gateway responses always reported `stop`. The local runtime stream
also sent `[DONE]` without a final choice chunk. The gateway already requests vLLM
token usage in streams and records first-content timing; those existing behaviors are
covered by the current tests and are not new claims in this ticket.

## Research and design

The OpenAI-compatible response shape includes a choice-level `finish_reason`; streamed
responses send the final choice chunk before `[DONE]`. A CLI fetch of the official
OpenAI OpenAPI YAML was used to confirm the response schema. Attempts to retrieve the
relevant vLLM rendered documentation did not expose the needed detail in this session,
so the adapter behavior is also guarded by repository tests and must be checked against
the pinned vLLM release during GPU execution.

The backend completion is represented by `BackendCompletion`, containing content,
usage, duration, and finish reason. Streaming uses `BackendStreamChunk` for content,
final usage, and finish reason. The gateway forwards a provider reason when present;
for existing string-stream backends it supplies `stop` after a successful stream. If
usage is requested, it is emitted after the finish chunk and before `[DONE]`. Errors or
cancellations do not receive a synthetic successful finish chunk.

## Implementation tasks

- [x] Add typed backend completion and stream finish-reason fields.
- [x] Parse and validate non-streaming and streaming vLLM finish reasons.
- [x] Preserve finish reasons through gateway, local runtime, and edge-agent responses.
- [x] Emit final stream chunks in finish, optional usage, `[DONE]` order.
- [x] Add tests for upstream `length`, missing non-stream finish reason, stream ordering,
  successful string-stream fallback, and local runtime ordering.
- [x] Run final-head GitHub CI and automated review.
- [x] Merge after required checks and review pass.

## Validation performed

- Python 3.12 `ast.parse` passed for all ten changed Python files.
- `git diff --check` passed.
- Repository search found no remaining tuple-unpacking consumers of backend completion.
- The local environment lacks the gateway test dependencies; no local pytest suite was
  run. The PR workflow is the required full test and single clean-room validation.
- No AWS call, GPU use, Docker image pull, or cloud mutation was performed.

## Issues and resolution

- A first broad patch did not apply because the surrounding code had changed; the edits
  were split into smaller patches and then reviewed as a complete diff.
- The environment does not have the project's Python test dependencies. Avoided
  installing them because workstation storage is nearly full; GitHub CI will provide
  the full test run.

## Security and cost

No secrets or prompt contents are added to logs. This is a non-GPU source change and
has no AWS cost. Logical tenant limits and hardware isolation claims are unchanged.

## Evidence and limits

This ticket records source and static validation only until the PR completes CI. It
does not demonstrate vLLM runtime compatibility, GPU inference, or AWS behavior. Those
remain L4-dependent acceptance items.

## Outstanding work

During the eventual L4 batch, verify actual vLLM finish reasons and stream ordering
against the pinned server version. This remains an unverified GPU runtime behavior.

## Final acceptance

PR [#114](https://github.com/Bepoadewale/multi-tenant-ai-inference-platform/pull/114)
merged as `d65b8a1` on 2026-11-29 16:42:59 UTC. All six required checks passed in run
`46284977204`, including the single local clean-room workflow. Automated review
completed with no findings. GitHub confirmed merge before the local and remote source
branches were removed. Static validation, PR CI, and local clean-room results do not
prove actual vLLM or GPU behavior.
