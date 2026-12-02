import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts import gpu_ec2_observability_export as export  # noqa: E402


def _prom_ok(rows):
    return {"status": "success", "data": {"resultType": "vector", "result": rows}}


def test_prometheus_instant_returns_labels_and_scalar_values():
    def fetch(url):
        assert "/api/v1/query?" in url
        return _prom_ok([{"metric": {"outcome": "success"}, "value": [1764640000, "12"]}])

    rows = export.prometheus_instant("sum by (outcome) (x)", fetch=fetch)

    assert rows == [{"labels": {"outcome": "success"}, "value": "12"}]


def test_prometheus_failure_is_an_error_not_an_empty_result():
    with pytest.raises(RuntimeError, match="did not succeed"):
        export.prometheus_instant("up", fetch=lambda url: {"status": "error"})


def test_summarize_covers_every_query_name_and_uses_the_same_fetch():
    seen = []

    def fetch(url):
        seen.append(url)
        return _prom_ok([])

    summary = export.summarize_prometheus(fetch=fetch)

    assert set(summary) == set(export.QUERIES)
    assert len(seen) == len(export.QUERIES)


def test_every_query_is_an_aggregate_or_a_named_gauge_not_raw_request_content():
    # Raw series would expose per-tenant identifiers or per-request labels. Each query must
    # reduce over labels (sum/avg/max/histogram_quantile) or read one unlabelled gauge.
    allowed_prefixes = (
        "sum",
        "avg",
        "max",
        "histogram_quantile",
        "up",
        "node_memory_MemAvailable_bytes",
    )
    for name, query in export.QUERIES.items():
        assert query.startswith(allowed_prefixes), name


def test_tempo_summary_counts_traces_by_root_service_without_trace_contents():
    search = {
        "traces": [
            {"traceID": "a", "rootServiceName": "gateway", "rootTraceName": "POST /v1/chat"},
            {"traceID": "b", "rootServiceName": "gateway", "rootTraceName": "GET /healthz"},
            {"traceID": "c"},
        ]
    }

    summary = export.tempo_summary(search)

    assert summary["trace_count"] == 3
    assert summary["root_services"] == {"gateway": 2, "unknown": 1}
    assert summary["count_is_capped_by_search_limit"] is False
    assert "rootTraceName" not in str(summary)


def test_tempo_count_is_marked_capped_when_it_reaches_the_search_limit():
    traces = [
        {"traceID": str(i), "rootServiceName": "gateway"} for i in range(export.TEMPO_SEARCH_LIMIT)
    ]

    summary = export.tempo_summary({"traces": traces})

    assert summary["count_is_capped_by_search_limit"] is True


def test_cost_join_reports_boot_uptime_and_leaves_compute_unset_without_inputs():
    join = export.telemetry_to_cost(0.0123456789, 5400, None, None)

    assert join["host_uptime_since_boot_hours"] == 1.5
    assert join["estimated_request_cost_usd"] == 0.012346
    assert join["compute_estimate_usd"] is None
    assert "not cloud billing" in join["note"]


def test_cost_join_needs_both_the_rate_and_operator_supplied_instance_hours():
    rate_only = export.telemetry_to_cost(0.0, 999, "0.8048", None)

    assert rate_only["compute_estimate_usd"] is None


def test_cost_join_multiplies_instance_hours_not_boot_uptime_by_the_rate():
    join = export.telemetry_to_cost(
        0.0, boot_uptime_seconds=60, hourly_usd="0.8048", instance_hours="2"
    )

    assert join["compute_estimate_usd"] == 1.6096
    assert join["host_uptime_since_boot_hours"] == 0.017


def test_collect_refuses_a_destination_inside_the_repository(monkeypatch):
    monkeypatch.setattr(
        export,
        "verify_host",
        lambda require_l4: {"region": "us-east-1", "instance_type": "g6.xlarge", "gpu": "L4"},
    )
    inside = export.ROOT / "tmp-observability-should-not-exist"

    with pytest.raises(ValueError, match="outside the repository"):
        export.collect(destination=inside)

    assert not inside.exists()
