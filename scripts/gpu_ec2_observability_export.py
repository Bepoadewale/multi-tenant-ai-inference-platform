"""Export sanitized observability evidence from the running single-GPU stack.

The exporter is read-only. It queries Prometheus on loopback, asks Tempo and Grafana
from inside the gateway container's Compose network, and writes an aggregate record
outside the repository. It never copies request bodies, tokens, prompts, logs, or the
Grafana password. Cost figures are local fixture estimates from the gateway counter, not
cloud billing; the compute estimate uses only a rate the operator supplies.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.gpu_ec2_host_guard import verify_host  # noqa: E402

PROMETHEUS_URL = "http://127.0.0.1:9090"
COMPOSE = [
    "docker",
    "compose",
    "--env-file",
    str(ROOT / "deployments/single-gpu/.env"),
    "-f",
    str(ROOT / "deployments/single-gpu/compose.yaml"),
]

# Only metric names confirmed on the live stack are queried. Results are aggregates.
QUERIES = {
    "scrape_targets_up": "up",
    "gateway_requests_by_outcome": "sum by (outcome) (inference_gateway_requests_total)",
    "gateway_pre_dispatch_rejections_by_reason": (
        "sum by (reason) (inference_gateway_pre_dispatch_rejections_total)"
    ),
    "gateway_tokens_by_type": "sum by (type) (inference_gateway_tokens_total)",
    "gateway_request_latency_p95_seconds": (
        "histogram_quantile(0.95, sum by (le) (inference_gateway_request_duration_seconds_bucket))"
    ),
    "gateway_ttft_p95_seconds": "histogram_quantile(0.95, sum by (le) (inference_gateway_ttft_seconds_bucket))",
    "gateway_queue_wait_observations": "sum(inference_gateway_queue_wait_seconds_count)",
    "gateway_estimated_cost_usd_total": "sum(inference_gateway_estimated_cost_usd_total)",
    "vllm_e2e_latency_observations": "sum(vllm:e2e_request_latency_seconds_count)",
    "vllm_admission_rejections": "sum(vllm:admission_rejections_total)",
    "gpu_utilization_ratio_average": "avg(DCGM_FI_DEV_GPU_UTIL_RATIO)",
    "gpu_framebuffer_used_bytes_max": "max(DCGM_FI_DEV_FB_USED_BYTES)",
    "host_memory_available_bytes": "node_memory_MemAvailable_bytes",
}

TEMPO_SEARCH_LIMIT = 200
TEMPO_SEARCH = (
    "import urllib.request;"
    f"print(urllib.request.urlopen('http://tempo:3200/api/search?limit={TEMPO_SEARCH_LIMIT}', timeout=10).read().decode())"
)
GRAFANA_HEALTH = (
    "import urllib.request;"
    "print(urllib.request.urlopen('http://grafana:3000/api/health', timeout=10).status)"
)


def _http_json(url: str) -> dict:
    with urlopen(url, timeout=10) as response:  # noqa: S310 - loopback Prometheus only
        return json.loads(response.read().decode("utf-8"))


def prometheus_instant(query: str, *, fetch=_http_json) -> list[dict]:
    payload = fetch(f"{PROMETHEUS_URL}/api/v1/query?{urlencode({'query': query})}")
    if payload.get("status") != "success":
        raise RuntimeError("prometheus query did not succeed")
    return [
        {"labels": dict(row.get("metric", {})), "value": row["value"][1]}
        for row in payload["data"]["result"]
    ]


def summarize_prometheus(*, fetch=_http_json) -> dict:
    return {name: prometheus_instant(query, fetch=fetch) for name, query in QUERIES.items()}


def tempo_summary(search: dict) -> dict:
    traces = search.get("traces", [])
    services: dict[str, int] = {}
    for trace in traces:
        root = str(trace.get("rootServiceName", "unknown"))
        services[root] = services.get(root, 0) + 1
    return {
        "trace_count": len(traces),
        "search_limit": TEMPO_SEARCH_LIMIT,
        "count_is_capped_by_search_limit": len(traces) >= TEMPO_SEARCH_LIMIT,
        "root_services": dict(sorted(services.items())),
    }


def telemetry_to_cost(
    estimated_usd: float,
    boot_uptime_seconds: float,
    hourly_usd: str | None,
    instance_hours: str | None,
) -> dict:
    # Instance hours must be supplied by the operator from the apply record. Kernel uptime
    # resets at every reboot, so it is reported for context and never multiplied by a rate.
    compute = (
        None
        if hourly_usd is None or instance_hours is None
        else round(float(instance_hours) * float(hourly_usd), 4)
    )
    return {
        "estimated_request_cost_usd": round(estimated_usd, 6),
        "host_uptime_since_boot_hours": round(boot_uptime_seconds / 3600, 3),
        "instance_hours_input": instance_hours,
        "compute_hourly_rate_usd_input": hourly_usd,
        "compute_estimate_usd": compute,
        "note": "Local fixture token-cost estimate and operator-supplied compute rate; not cloud billing.",
    }


def _gateway_exec(code: str) -> str:
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", "gateway-1", "python3", "-c", code],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    return result.stdout.strip()


def collect(
    destination: Path | None = None,
    *,
    hourly_usd: str | None = None,
    instance_hours: str | None = None,
) -> Path:
    identity = verify_host(require_l4=True)
    now = datetime.now(UTC)
    if destination is None:
        destination = Path("/var/tmp/gpu-lab/observability") / now.strftime("%Y%m%dT%H%M%S.%fZ")
    destination = destination.resolve()
    if destination.is_relative_to(ROOT.resolve()):
        raise ValueError("observability export directory must be outside the repository")
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    os.chmod(destination, 0o700)

    prometheus = summarize_prometheus()
    tempo = tempo_summary(json.loads(_gateway_exec(TEMPO_SEARCH)))
    grafana_status = int(_gateway_exec(GRAFANA_HEALTH))
    cost_total = prometheus["gateway_estimated_cost_usd_total"]
    estimated = float(cost_total[0]["value"]) if cost_total else 0.0
    uptime = float(Path("/proc/uptime").read_text(encoding="utf-8").split()[0])

    record = {
        "captured_at_utc": now.isoformat(),
        "source_commit": subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip(),
        "region": identity["region"],
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "evidence_scope": (
            "aggregate Prometheus values, Tempo trace counts by root service, Grafana health, "
            "and a cost join; no request bodies, tokens, prompts, logs, or secrets"
        ),
        "prometheus": prometheus,
        "tempo": tempo,
        "grafana": {"health_http_status": grafana_status},
        "telemetry_to_cost": telemetry_to_cost(estimated, uptime, hourly_usd, instance_hours),
    }
    output = destination / "observability-export.json"
    fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(record, file, indent=2, sort_keys=True)
        file.write("\n")
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--hourly-usd",
        default=os.environ.get("GPU_EC2_HOURLY_USD_ESTIMATE"),
        help="operator-supplied instance-hour rate for the compute estimate",
    )
    parser.add_argument(
        "--instance-hours",
        default=os.environ.get("GPU_EC2_INSTANCE_HOURS_INPUT"),
        help="operator-supplied instance runtime in hours, from the apply record",
    )
    args = parser.parse_args()
    output = collect(hourly_usd=args.hourly_usd, instance_hours=args.instance_hours)
    print(f"observability export written: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
