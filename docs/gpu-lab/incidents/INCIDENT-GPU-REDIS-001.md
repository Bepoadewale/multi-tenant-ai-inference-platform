# Incident: live GPU gateways failed readiness before Redis drill; Redis outage recovered

## 1. Incident identifier and title

`INCIDENT-GPU-REDIS-001` — A precondition check found stopped gateways; after restoring
their existing containers, the controlled Redis outage returned HTTP 503 and recovered.

## 2. Date and time

2026-11-30, approximately 15:40–16:06 UTC. The sanitized host snapshot was captured
at 15:40:58 UTC; the alert drill started at about 16:05 UTC. The exact elapsed time
from Redis stop to recovered readiness was not recorded; the basic drill's recovery
wait is bounded to 60 seconds.

## 3. Affected components

The two loopback-only gateway containers, shared Redis, and the single-host vLLM
service on the project's `g6.xlarge` with one NVIDIA L4. No public ingress was added.

## 4. Expected behavior

With Redis unavailable, both gateways must fail closed with HTTP 503. After Redis is
started again, Redis must answer `PONG` and both gateways and vLLM must pass readiness.
The incident drill must restore Redis even if an assertion fails.

## 5. Fault-injection procedure

The repository's exact Redis drill script was SHA-256 checked against the local source
before execution. The script first requires healthy gateways and vLLM, then stops only
the Compose `redis` service, checks both gateway health endpoints, starts Redis, waits
up to 60 seconds for `PONG`, and repeats the readiness check. Its exit trap restarts
Redis if the drill exits while Redis is stopped.

## 6. Observed behavior

The first drill attempt did not inject a fault: the initial smoke precheck returned
`URLError`. A sanitized host snapshot then showed the vLLM and Redis containers healthy
but no gateway containers running, with both gateway readiness values `null`. The
reason those gateway containers had stopped was not established. Starting the two
existing gateway containers restored readiness. The actual Redis drill then observed
HTTP 503 from both gateways while Redis was stopped, restarted Redis, and observed
`PONG` plus HTTP 200 readiness for both gateways and vLLM. A second bounded
75-second Redis outage caused the Prometheus alert to enter `firing`; Redis was
restored and `PONG` was verified.

## 7. Detection mechanism

The pre-drill smoke check detected unreachable gateway endpoints. During the controlled
Redis outage, the drill asserted each gateway's HTTP status directly. The extended
outage made Prometheus's `RedisTargetUnavailable` alert enter `firing`; Redis recovery
was independently verified with `PONG`.

## 8. Triggered alerts

The extended 75-second Redis outage caused Prometheus to report the configured
`RedisTargetUnavailable` warning in the `firing` state. The alert uses the
`redis_up == 0` rule with a one-minute pending period. Alertmanager's external
notification delivery was not configured or verified; this proves Prometheus
detection, not that an operator received a page.

## 9. Relevant dashboards

The sanitized host snapshot recorded container state and readiness. The alert query
was made through Prometheus's API, but no dashboard screenshot or time-aligned panel
was captured, so dashboard correlation is not demonstrated by this report.

## 10. Investigation commands

The commands were run through AWS Systems Manager (SSM), not public SSH:

```bash
python3 scripts/gpu_ec2_smoke.py --readiness-only --wait-seconds 120
docker compose --env-file deployments/single-gpu/.env \
  -f deployments/single-gpu/compose.yaml start gateway-1 gateway-2
EXPECTED_AWS_ACCOUNT_ID=<approved-account> \
GPU_EC2_INSTANCE_ID=<project-instance> \
GPU_EC2_INCIDENT_CONFIRM=redis-outage \
  ./scripts/gpu-ec2-redis-outage.sh
```

The script hash was `72cf7eacb8d848312f80011a777978a3aef816796a8138bd3aae01b6f72fe10b`.
The sanitized host snapshot is stored privately on the EC2 host under
`/var/tmp/gpu-lab/evidence/status-after-smoke-20261130T1540Z/host-snapshot.json` and
was not copied to public Git.

## 11. Relevant logs

The SSM command output recorded the two HTTP 503 results, Redis recovery, three HTTP
200 readiness checks, and one firing `RedisTargetUnavailable` result. No application
logs, prompts, completions, tokens, or authentication values were collected. The
first attempt's SSM result was `GPU inference smoke failed: URLError` before Redis was
stopped.

## 12. Root cause

The Redis fail-closed behavior worked as designed. The separate precondition failure
was caused by gateway containers not running when the first drill began. The cause of
their stopped state is unknown; the evidence supports the state, not why it happened.

## 13. Alternative hypotheses considered

The vLLM service and Redis were healthy in the sanitized snapshot, while both gateway
ports were unreachable. This points to stopped gateway containers rather than a GPU,
model, or Redis failure. No evidence was gathered to distinguish a deliberate stop
after a previous workload from an unexpected container exit.

## 14. Failed troubleshooting attempts

The first Redis drill invocation failed its initial readiness precheck and made no
Redis change. A first attempt to format the sanitized JSON through a remote one-line
Python command had shell-quoting errors; it changed no host state. Reading the existing
sanitized snapshot directly succeeded.

## 15. Successful fix

Started the two already-defined gateway containers with `docker compose start`, without
rebuilding or changing their configuration. Both gateway and vLLM readiness checks
returned HTTP 200. Then reran the verified Redis drill; it stopped and restarted only
Redis.

## 16. Why the fix worked

The initial smoke failure was a container lifecycle issue: the gateway processes were
not listening. Starting those existing containers restored their listeners. When
Redis was stopped afterward, the gateways could reach the request path and correctly
refuse service with HTTP 503 instead of allowing admission without shared state.

## 17. Recovery verification

The same drill observed Redis `PONG`, then HTTP 200 readiness from gateway ports 8081
and 8082 and vLLM port 8000. The drill exited successfully. No inference request was
sent during the outage.

## 18. Measured recovery duration

An exact duration was not captured. The script fails if Redis does not return `PONG`
within 60 seconds, and the full SSM invocation completed successfully. Treat this as a
bounded recovery check, not a precise recovery-time objective measurement.

## 19. Preventive improvements

- Preserve the readiness precheck before fault injection.
- Add an explicit container-state snapshot before each incident drill.
- Capture start/end timestamps around the Redis stop and recovery check.
- Add a dashboard and Alertmanager-history capture to the drill evidence process.
- Keep the safe restoration trap and bounded 60-second Redis recovery wait.

## 20. Production implications

The exercise demonstrates logical fail-closed behavior and recovery on one EC2 host.
It does not demonstrate Redis high availability, gateway availability across hosts,
alert delivery, or production recovery time. A production deployment would need a
highly available shared admission store, independent gateway failure domains, and
measured end-to-end SLOs.

## 21. Remaining limitations

The cause of the initially stopped gateways is unknown; exact Redis recovery duration,
Alertmanager delivery, and dashboard correlation were not captured. This was a
controlled lab drill, not a production incident. Other Phase 10 fault scenarios remain
incomplete.

## 22. References

- [GPU batch runbook](../GPU_BATCH_RUNBOOK.md)
- [Execution journal](../EXECUTION_JOURNAL.md)
- [Redis incident drill script](../../../scripts/gpu-ec2-redis-outage.sh)
- PR #141, commit `2c9b5ba`
