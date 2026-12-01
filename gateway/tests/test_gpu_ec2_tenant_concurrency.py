from io import BytesIO

import pytest

from scripts.gpu_ec2_tenant_concurrency import _counts_are_clear, _read_bounded, validate_trial


def test_trial_requires_one_success_and_one_concurrency_rejection():
    validate_trial(
        [
            (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
            (429, b'{"detail":"tenant queue wait exceeded"}'),
        ],
        {"active_leases": 0, "reservations": 0, "queued": 0},
        [0, 0],
    )


def test_trial_does_not_accept_gpu_slot_quota_as_request_concurrency_evidence():
    with pytest.raises(RuntimeError, match="separate tenant request-concurrency ledger"):
        validate_trial(
            [
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
                (429, b'{"detail":"simulated GPU tenant capacity quota exceeded"}'),
            ],
            {
                "active_leases": 0,
                "reservations": 0,
                "queued": 0,
                "capacity_pool_allocated": 0,
                "capacity_tenant_allocated": 0,
                "capacity_queued": 0,
            },
            [0, 0],
        )


def test_trial_does_not_accept_pool_wide_queue_pressure_as_tenant_quota():
    try:
        validate_trial(
            [
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
                (429, b'{"detail":"simulated GPU capacity queue wait exceeded"}'),
            ],
            {"active_leases": 0, "reservations": 0, "queued": 0},
            [0, 0],
        )
    except RuntimeError as error:
        assert "not tenant-quota evidence" in str(error)
    else:
        raise AssertionError("pool-wide congestion cannot prove a tenant quota")


def test_trial_rejects_two_successes():
    try:
        validate_trial(
            [
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
            ],
            {"active_leases": 0, "reservations": 0, "queued": 0},
            [0, 0],
        )
    except RuntimeError as error:
        assert "one admitted inference" in str(error)
        assert "observed HTTP statuses [200, 200]" in str(error)
    else:
        raise AssertionError("two concurrent admissions must not both succeed")


def test_trial_rejects_unrelated_429():
    try:
        validate_trial(
            [
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
                (429, b'{"detail":"tenant requests_per_minute quota exceeded"}'),
            ],
            {"active_leases": 0, "reservations": 0, "queued": 0},
            [0, 0],
        )
    except RuntimeError as error:
        assert "unexpected quota category: tenant requests_per_minute quota exceeded" in str(error)
    else:
        raise AssertionError("a request-rate rejection is not concurrency evidence")


def test_unrecognized_rejection_does_not_echo_response_text():
    try:
        validate_trial(
            [
                (200, b'{"x_backend":"vllm-single-l4","usage":{"total_tokens":3}}'),
                (429, b'{"detail":"unrecognized diagnostic payload"}'),
            ],
            {"active_leases": 0, "reservations": 0, "queued": 0},
            [0, 0],
        )
    except RuntimeError as error:
        assert "unexpected quota category: unknown" in str(error)
        assert "diagnostic payload" not in str(error)
    else:
        raise AssertionError("an unknown rejection reason must fail safely")


def test_metrics_response_uses_separate_large_but_bounded_limit():
    exposition = b"x" * (32 * 1024)
    assert _read_bounded(BytesIO(exposition), 2 * 1024 * 1024) == exposition
    try:
        _read_bounded(BytesIO(exposition), 16 * 1024)
    except RuntimeError as error:
        assert "16384 bytes" in str(error)
    else:
        raise AssertionError("the small inference response limit must remain enforced")


def test_trial_rejects_stale_redis_reservation():
    assert not _counts_are_clear(
        {"active_leases": 0, "reservations": 1, "queued": 0}, [0, 0]
    )


def test_trial_rejects_stale_capacity_allocation():
    assert not _counts_are_clear(
        {
            "active_leases": 0,
            "reservations": 0,
            "queued": 0,
            "capacity_pool_allocated": 1,
            "capacity_tenant_allocated": 1,
            "capacity_queued": 0,
        },
        [0, 0],
    )


def test_trial_rejects_nonzero_gateway_active_gauge():
    assert not _counts_are_clear(
        {"active_leases": 0, "reservations": 0, "queued": 0}, [0, 1]
    )
