# Container GPU visibility preflight — 2026-12-01

- **Capture time:** 11:39–11:54 UTC.
- **Phase:** 10.
- **PR:** #168, merged as `6f2965c`.
- **Execution type:** real AWS Systems Manager read-only host commands; no test
  container was created by these preflight commands.
- **SSM operations:** `8d6fd5b9-fba0-4065-adc9-42e70768b97c` and
  `3e68b6c1-3424-438f-8583-fec03b3087fc`.

The first successful preflight reported a clean host source checkout at `7162f42`, a
digest-pinned vLLM image in the host's existing Docker cache, and one host-visible
`NVIDIA L4`. A second command ran `nvidia-smi --query-gpu=name --format=csv,noheader`
inside the already-running vLLM container and returned:

```text
NVIDIA L4
```

An earlier preflight command failed before running host checks because Systems Manager
uses the Bourne shell, which does not support `pipefail`. The corrected command used
POSIX shell syntax. No host or infrastructure state changed during either attempt.

These commands were read-only preparation evidence. The actual negative and positive
drill ran later; see
[`2026-12-01-container-gpu-visibility-drill.md`](2026-12-01-container-gpu-visibility-drill.md)
for its real L4 result, cleanup checks, and limitations.
