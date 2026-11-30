#!/usr/bin/env python3
"""Plot observed direct-vLLM benchmark aggregates from the sanitized JSON record."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt

SERIES = {
    "short": ("Short", "#1769aa"),
    "medium": ("Medium", "#e67e22"),
    "long-context": ("Long context", "#20845a"),
}


def grouped_records(records: list[dict]) -> dict[tuple[str, int], list[dict]]:
    grouped: dict[tuple[str, int], list[dict]] = defaultdict(list)
    for record in records:
        if not record["integrity_note"].startswith("included"):
            continue
        grouped[(record["workload"], int(record["concurrency"]))].append(record)
    return grouped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("docs/gpu-lab/benchmark-results/direct-vllm-summary.json"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("docs/gpu-lab/benchmark-results/direct-vllm-summary.png"),
    )
    args = parser.parse_args()

    records = json.loads(args.input.read_text(encoding="utf-8"))
    grouped = grouped_records(records)
    if not grouped or any(not values for values in grouped.values()):
        raise SystemExit("No valid benchmark aggregates were found.")

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), constrained_layout=True)
    measures = (
        ("p50_ttft_ms", "Median time to first token (ms)", True),
        ("p50_tpot_ms", "Median time per output token (ms)", False),
        ("output_throughput", "Output throughput (tokens/s)", False),
    )

    for axis, (field, title, log_scale) in zip(axes, measures, strict=True):
        for workload, (label, color) in SERIES.items():
            concurrency_values = sorted(
                concurrency
                for name, concurrency in grouped
                if name == workload
            )
            if not concurrency_values:
                continue
            medians = []
            lower = []
            upper = []
            for concurrency in concurrency_values:
                observations = [
                    float(row[field]) for row in grouped[(workload, concurrency)]
                ]
                center = statistics.median(observations)
                medians.append(center)
                lower.append(center - min(observations))
                upper.append(max(observations) - center)
            axis.errorbar(
                concurrency_values,
                medians,
                yerr=[lower, upper],
                marker="o",
                capsize=3,
                linewidth=1.8,
                color=color,
                label=label,
            )
        axis.set_title(title)
        axis.set_xlabel("Client concurrency")
        axis.set_xticks([1, 2, 4, 8])
        axis.grid(True, which="both", alpha=0.25)
        if log_scale:
            axis.set_yscale("log")
        axis.legend(frameon=False)

    fig.suptitle(
        "NVIDIA L4 · Qwen 2.5 1.5B · direct vLLM · three repetitions per point\n"
        "Whiskers show the observed min–max range, not a confidence interval",
        fontsize=12,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180, facecolor="white")
    print(f"Saved benchmark chart to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
