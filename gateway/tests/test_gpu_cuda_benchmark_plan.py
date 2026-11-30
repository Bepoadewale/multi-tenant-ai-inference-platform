import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from benchmarks.cuda_performance.torch_matmul import (  # noqa: E402
    median_and_gflops,
    plan_record,
    validate_parameters,
    validate_precision_error,
)


def test_cuda_plan_is_static_and_reports_correct_workload_bounds():
    plan = plan_record([256, 512], warmups=3, repeats=10, max_runtime_seconds=600)

    assert plan["network_requests"] == 0
    assert plan["gpu_operations"] == 0
    assert plan["sizes"] == [256, 512]


def test_matrix_sizes_and_repeat_counts_are_bounded():
    validate_parameters([2048], warmups=0, repeats=1, max_runtime_seconds=600)

    try:
        validate_parameters([4096], warmups=1, repeats=1, max_runtime_seconds=600)
    except ValueError as error:
        assert "between 16 and 2048" in str(error)
    else:
        raise AssertionError("an unbounded matrix size was accepted")
    try:
        validate_parameters([1024], warmups=1, repeats=1, max_runtime_seconds=601)
    except ValueError as error:
        assert "between 1 and 600 seconds" in str(error)
    else:
        raise AssertionError("a benchmark runtime above the hard cap was accepted")


def test_median_and_gflops_use_synchronized_sample_median():
    metrics = median_and_gflops([2.0, 4.0, 6.0], size=100)

    assert metrics["median_ms"] == 4.0
    assert metrics["median_gflops"] == 0.5


def test_reduced_precision_error_gate_accepts_values_within_both_limits():
    fp16 = validate_precision_error("float16", 0.0003025, 0.002)
    bf16 = validate_precision_error("bfloat16", 0.0024164, 0.015)
    live_l4_bf16 = validate_precision_error("bfloat16", 0.003, 0.0218)

    assert fp16["relative_l2_error"] == 0.0003025
    assert bf16["relative_l2_error"] == 0.0024164
    assert live_l4_bf16["max_error_over_reference_rms"] == 0.0218


def test_precision_error_gate_rejects_nonfinite_or_large_error():
    try:
        validate_precision_error("float16", float("nan"), 0.001)
    except AssertionError as error:
        assert "non-finite" in str(error)
    else:
        raise AssertionError("non-finite numerical error was accepted")

    try:
        validate_precision_error("float16", 0.01, 0.001)
    except AssertionError as error:
        assert "relative_l2" in str(error)
    else:
        raise AssertionError("excessive relative L2 error was accepted")

    try:
        validate_precision_error("float16", 0.0001, 0.006)
    except AssertionError as error:
        assert "max_error_over_reference_rms" in str(error)
    else:
        raise AssertionError("an excessive peak-scaled error was accepted")

    try:
        validate_precision_error("bfloat16", 0.003, 0.031)
    except AssertionError as error:
        assert "max_error_over_reference_rms" in str(error)
    else:
        raise AssertionError("an excessive BF16 peak-scaled error was accepted")
