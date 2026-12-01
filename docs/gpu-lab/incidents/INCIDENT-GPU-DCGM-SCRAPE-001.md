# Incident drill: interrupt and restore the GPU metrics scrape

**ID:** `INCIDENT-GPU-DCGM-SCRAPE-001`

**Date:** 2026-12-01, during the live L4 batch

**Phase:** 7, GPU observability; 10, incident response

**Environment:** one AWS `g6.xlarge` with one NVIDIA L4 and the private Compose monitoring stack
**Status:** passed as a controlled laboratory drill.

## Purpose and expected behavior

This drill checks whether Prometheus and the configured alert rule detect loss of the
NVIDIA Data Center GPU Manager (DCGM) Exporter scrape target, and whether the target
returns after the exporter is resumed. The target is scraped every five seconds. The
`DCGMExporterUnavailable` warning requires one minute of continuous scrape failure.

## Fault injection and observed behavior

The project-scoped `dcgm-exporter` Compose container was paused for 75 seconds. No host
driver or GPU setting was changed. While paused, Prometheus query `up{job="dcgm"}`
returned `0`, and
`ALERTS{alertname="DCGMExporterUnavailable",alertstate="firing"}` returned an active
series. The container was then resumed. The same target returned `up=1` within the
30-second bounded recovery check.

## Detection and investigation

Prometheus's `up` series detected scrape failure, and the one-minute alert rule fired.
This distinguishes an exporter/scrape-path problem from a confirmed GPU hardware
failure: `up=0` means Prometheus cannot scrape the target; it does not identify why.
The experiment paused only the exporter container, so the injected root cause was
known. In an unplanned incident, check the container state and logs, Compose network,
port binding, and exporter access to the NVIDIA driver before concluding that the GPU
or driver failed.

## Recovery and verification

Resuming the exporter restored `up=1` within the bounded 30-second check. No driver
reinstall or host reboot was required. The run did not measure the exact recovery
latency and did not independently query the alert's resolved state after recovery.

## Limitations and production implications

- This was a controlled fault on one host, not a production outage.
- Alert firing was verified in Prometheus; external Alertmanager delivery was not
  checked during this drill.
- A scrape failure can result from exporter failure, network or configuration error,
  driver access problems, or host failure. The alert alone cannot distinguish them.
- One EC2 host and a local Prometheus stack are single points of failure.
- The drill preserved the model and gateway containers; it does not prove inference
  availability during GPU telemetry loss.

## Evidence

The actual query output was `dcgm_up_while_paused=[0]`,
`alert_firing_while_paused=true`, and `dcgm_up_after_resume=[1]`, with
`recovered=true`. No prompt, credentials, cloud identifiers, GPU UUID, or host name
were captured. See the execution journal and evidence manifest for the command and
timestamp record.
