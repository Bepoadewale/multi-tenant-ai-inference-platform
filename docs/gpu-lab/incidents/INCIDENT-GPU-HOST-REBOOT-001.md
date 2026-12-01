# Incident report: planned L4 host reboot and recovery

## 1. Incident title

Planned reboot of the single-L4 inference host with full service recovery.

## 2. Incident identifier

`GPU-HOST-REBOOT-001`

## 3. Date and time

2026-12-01, 19:53–20:02 UTC. The host reboot was scheduled at 19:53:59 UTC for
one minute later. The new Linux boot time was 19:55:13 UTC. The complete recovery
check ran from 20:01:09 to 20:01:12 UTC.

## 4. Affected components

One AWS `g6.xlarge` virtual machine in `us-east-1b`, with one NVIDIA L4; the host
Linux kernel, NVIDIA driver, Docker daemon, vLLM, two inference gateways, Redis,
Prometheus, Grafana, Alertmanager, OpenTelemetry Collector, Tempo, MLflow, and the
other services in the 13-service Compose profile.

## 5. Expected behavior

The planned reboot should briefly interrupt inference, then return the same L4,
enforce the already configured instance expiry, start Docker and the Compose services,
load the recorded 1.5B champion, restore monitoring, and accept authenticated tenant
inference. No Terraform or model release should occur.

## 6. Fault-injection procedure

Before reboot, a guarded read-only SSM check verified the exact instance/L4 identity,
Docker active, the guest expiry timer active at `2026-12-02T01:58:00Z`, 13 running
services, all three inference readiness endpoints, and zero values in ten Redis
admission counters and four gateway active-request gauges. The same deadline was
already verified in the EC2 expiry tag and enabled EventBridge Scheduler target.

The host then ran:

```bash
/usr/sbin/shutdown -r +1 'bounded L4 host reboot recovery drill'
```

This schedules a guest reboot after one minute. It did not replace the EC2 instance
or change its Terraform state.

## 7. Observed behavior

The shutdown command was accepted at 19:53:59 UTC for 19:54:59 UTC. A subsequent SSM
command read `uptime -s` as `2026-12-01T19:55:13Z`, proving a new boot after the
scheduled reboot. NVIDIA `nvidia-smi` again identified the L4. Docker and the guest
expiry timer were active, with the same next expiry. The readiness check returned
HTTP 200 from both gateway replicas and vLLM. The authenticated smoke completed four
inference requests and one stream, while also verifying tenant-header spoofing stayed
scoped, invalid identity returned 401, and unauthorized model access returned 403.
All 13 Compose services were running afterward.

## 8. Detection mechanism

The procedure used a bounded SSM ping watcher and then a post-reboot SSM command that
checked the kernel boot time directly. The watcher did not observe an SSM `Offline`
state before the host was verified again. The boot timestamp, not the watcher, is the
evidence that the reboot happened.

## 9. Triggered alerts

No alert was recorded. This was a planned reboot, and the alerting evidence does not
show that an alert should fire for this short maintenance event. No external paging or
production on-call path was tested.

## 10. Relevant dashboards

The reboot report contains no screenshot. After recovery, Prometheus reported all six
active scrape targets `up`, and Grafana's loopback health endpoint returned HTTP 200
with database status `ok`. This proves endpoint and scrape recovery at the check time;
it does not prove every dashboard panel or historical time series was correct.

## 11. Investigation commands

The actual checks included:

```bash
uname -a
uptime -s
nvidia-smi --query-gpu=name,temperature.gpu,memory.used,memory.total --format=csv,noheader
systemctl is-active docker
systemctl is-active gpu-lab-expiry.timer
systemctl show gpu-lab-expiry.timer -p NextElapseUSecRealtime -p ActiveState
docker compose --env-file deployments/single-gpu/.env -f deployments/single-gpu/compose.yaml ps --status running --services
curl --max-time 5 -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8081/healthz
curl --max-time 5 -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8082/healthz
curl --max-time 5 -sS -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/health
```

The repository smoke helper checked authenticated tenant requests, streaming,
authorization, and identity behavior. A read-only Prometheus query verified all active
targets. The Grafana health check used its configured loopback host port, 3002.

## 12. Relevant logs and evidence

- Guarded pre-reboot checks: SSM `42a8e7b3-e510-4f6f-a90a-2d3f67b6905f`.
- Scheduled reboot: SSM `b28b866e-4419-4cc8-81a9-a8d928b30f91`.
- Post-reboot boot, GPU, readiness, signed inference, streaming, and admission cleanup:
  SSM `b1e4f1da-13e3-4fc6-81fa-e4505445bcfe`.
- Prometheus target check: SSM `59e18d28-6a9c-4404-aaea-114860c9a899`.
- Corrected Grafana and champion check: SSM `a7026bb3-bfa4-4c6a-90f4-cb6bb0ed3d9d`.
- Sanitized summary: `../evidence/incidents/2026-12-01-host-reboot-recovery.md`.

## 13. Root cause

There was no unplanned failure. The exercise intentionally restarted the guest
operating system to test whether the configured software stack returns after a reboot.
The guest expiry timer is named `gpu-lab-expiry.timer`; it remained active and retained
its approved deadline. The external EventBridge termination schedule and EC2 expiry
tag were not changed.

## 14. Alternative hypotheses considered

The checks distinguished a successful guest reboot from an EC2 replacement: the
instance identity and type remained the same, and the kernel boot time advanced. The
L4 was visible after reboot, the private model configuration still matched the active
champion, and the admission state was clear. This rules out a model change or leaked
tenant reservation as the explanation for service recovery.

## 15. Failed troubleshooting attempts

The first preflight checked a guessed unit name, `gpu-ec2-expiry.timer`, and stopped
before reboot. Read-only diagnosis found the actual active unit, `gpu-lab-expiry.timer`,
with the expected deadline. A later Grafana health probe used port 3000 and received
connection refused. The Compose file maps Grafana to loopback port 3002; the corrected
check returned HTTP 200 and `database=ok`. A 30-second SSM ping watcher did not observe
the brief offline interval; therefore it cannot supply a measured SSM outage duration.
No host setting was changed to work around these check errors.

## 16. Successful fix

No repair was required. Docker and the Compose restart configuration restored the
services. The repository's readiness and authenticated smoke checks then verified the
serving path, and a separate query verified Prometheus and Grafana recovery.

## 17. Recovery verification

Recovery passed: the boot time was later than the scheduled reboot; the single NVIDIA
L4 was visible; Docker and the guest expiry timer were active; the 1.5B champion in
the active release record matched the private `.env`; both gateways and vLLM were
ready; four signed tenant inferences and one stream succeeded; identity and model
authorization checks returned their expected outcomes; all 13 Compose services were
running; all ten Redis counters and four gateway active gauges returned to zero; all
six Prometheus targets were up; and Grafana returned a healthy response.

## 18. Measured recovery duration

The guest reboot deadline was 19:54:59 UTC and the new kernel boot time was
19:55:13 UTC, a 14-second difference. The full SSM recovery check completed at
20:01:12 UTC, 6 minutes 13 seconds after the scheduled reboot deadline. The check
began after the reboot, and the watcher missed the short offline period, so the actual
inference interruption and time to first successful post-reboot request were not
measured. Treat 6m13s as the time to complete independent verification, not as a
service recovery time or production recovery objective.

## 19. Preventive improvements

- Reboot runbooks should name the exact guest timer `gpu-lab-expiry.timer` and the
  Grafana host port `3002`.
- Reboot monitoring should compare a captured pre-reboot boot ID or boot timestamp
  with the post-reboot value, rather than requiring an SSM Offline observation.
- Record the first post-reboot successful health and inference timestamps if a future
  run needs an actual recovery-time measurement.
- Keep the EC2 expiry tag and external termination schedule enabled during host
  troubleshooting so a disconnected agent cannot leave the GPU running indefinitely.

## 20. Production implications

A planned reboot is a single-host interruption. The two gateways share this same EC2
instance, so their existence does not provide host high availability. Production use
would need capacity outside this host, tested traffic failover, alerting, and an
explicit recovery-time objective. This lab exercise does not establish those
capabilities.

## 21. Remaining limitations

The SSM watcher did not capture the disconnect, no alert was expected or observed,
and exact service downtime was not measured. The check verifies one restart of this
configured image and host; it does not prove repeated reboot reliability, a clean-room
rebuild, or production-scale recovery.

## 22. Related implementation

See [ticket #182](../../tickets/ticket182.md), the [execution journal](../EXECUTION_JOURNAL.md),
and the [evidence manifest](../EVIDENCE_MANIFEST.md).
