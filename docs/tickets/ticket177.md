# Ticket 177 — Verify recovery from one gateway replica loss

## Objective

Exercise and document a reversible failure of one gateway container while the other gateway continues serving real L4 inference. Fix the readiness retry issue discovered during recovery and add a repeatable, bounded command.

## Starting state

- PR #176 merged as `67a7b80`; branch started from current `main`.
- One `g6.xlarge` and one NVIDIA L4 remained in `us-east-1b`.
- SSM was Online. The EC2 tag and enabled EventBridge Scheduler deadline were `2026-12-02T01:58:00Z`; IMDSv2 was required.
- Read-only SSM preflight verified 13 project Compose services running, both gateways ready, vLLM ready, and host GPU identification.
- Private synthetic tenant token file was mode 0600.

## Actual drill

At 17:30:45 UTC, the test stopped only `gateway-2`. Gateway 2 became unreachable; authenticated inference through gateway 1 returned HTTP 200 from the vLLM L4 backend and reported 35 total tokens. No prompt or completion text was retained.

The first restart probe received `ConnectionResetError` immediately after Docker reported the service started. The retry loop omitted this `OSError` subclass, so that invocation exited. Its recovery trap requested a gateway start. An independent SSM recovery operation then waited for gateway 1, gateway 2, and vLLM readiness, completed another signed inference through gateway 2, and verified ten Redis counters plus four gateway active gauges at zero. Independent verification completed at 17:34:27 UTC. The measured 221.641 seconds is an upper bound to verification, not the exact time the endpoint first became ready.

## Failed approaches and fix

1. A first SSM invocation used `set -o pipefail`, which `/bin/sh` rejected before command tasks; no application state changed. A fresh read-only check confirmed all services healthy. The actual bounded script was then explicitly run with Bash.
2. The first post-restart check did not retry `ConnectionResetError`. The committed helper now retries `OSError` and other expected startup failures for at most 60 seconds. It always requests gateway-2 restart in `finally` and requires an independent recovery check if the helper itself fails.

## Changes in this package

- Add `scripts/gpu_ec2_gateway_failover.py`, which requires explicit environment confirmation, verifies L4 and token-file mode, stops only gateway 2, checks gateway-1 inference, waits for gateway-2 readiness, checks recovered inference, and requires clear Redis/gateway admission state.
- Add focused tests for transient connection-reset recovery and L4 response validation.
- Add `make gpu-ec2-gateway-failover` guarded by the existing host-action wrapper.
- Add an incident report, sanitized evidence, execution-journal record, and runbook/status updates.

## Validation

- Five focused tests pass with Python 3.14 in the preserved local virtual environment.
- Ruff passes for the new helper/tests; shell syntax and `git diff --check` pass.
- Real AWS failure and independent recovery executed as described above. The committed helper still needs its own post-merge live invocation before claiming the automated path was validated.

## Acceptance

- [x] One gateway container was stopped and observed unavailable.
- [x] The other gateway continued authenticated NVIDIA L4 inference.
- [x] Gateway 2 recovered and served authenticated NVIDIA L4 inference.
- [x] All Redis and gateway admission state returned to zero.
- [x] Failure, troubleshooting, and recovery are retained without secret or prompt content.
- [ ] Run the committed helper on the L4 after CI/merge to verify automation end-to-end.

This is a single-host lab result. It does not establish EC2 high availability, production failover, physical isolation, or zero downtime.
