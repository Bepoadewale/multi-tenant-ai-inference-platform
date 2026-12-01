# Evidence summary: L4 host reboot and recovery

**Captured:** 2026-12-01 19:53–20:02 UTC

**Host:** existing project `g6.xlarge`, one NVIDIA L4, `us-east-1b`

**Guest reboot:** scheduled for 19:54:59 UTC; kernel boot time afterward was
19:55:13 UTC.

**External expiry:** EC2 expiry tag and enabled EventBridge target remained aligned at
`2026-12-02T01:58:00Z`; guest `gpu-lab-expiry.timer` remained active at that deadline.

## Results

- Pre-reboot readiness passed for both gateways and vLLM, all 13 services were
  running, and ten Redis counters plus four gateway gauges were zero.
- The same host returned with the NVIDIA L4 visible and Docker active.
- Both gateway health endpoints and vLLM returned HTTP 200.
- Four signed tenant inference requests and one stream succeeded; spoofed tenant,
  invalid identity, and unauthorized-model checks had the expected results.
- All 13 Compose services were running after the smoke, and Redis/gateway admission
  state returned to zero.
- All six active Prometheus targets were `up`; Grafana returned HTTP 200 and
  `database=ok` on loopback port 3002.
- The active model manifest and private `.env` still identified the same 1.5B
  champion; the environment file remained mode 0600.
- No Terraform or AWS resource change occurred.

The SSM ping watcher did not observe an offline interval. The boot timestamp proves a
reboot occurred, but exact inference downtime was not captured. The full recovery
verification completed 6m13s after the scheduled reboot deadline; that is verification
time, not a measured service recovery objective. See
[the complete incident report](../../incidents/INCIDENT-GPU-HOST-REBOOT-001.md).
