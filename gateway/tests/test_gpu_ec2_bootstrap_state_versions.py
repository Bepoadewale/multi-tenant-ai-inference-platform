"""Tests for exact, version-aware cleanup of the project's Terraform state keys."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from scripts.gpu_ec2_bootstrap_state_versions import inventory

ALLOWED = {
    "bootstrap/us-east-1/terraform.tfstate",
    "gpu-ec2/us-east-1/terraform.tfstate",
    "bootstrap/us-east-1/terraform.tfstate.tflock",
    "gpu-ec2/us-east-1/terraform.tfstate.tflock",
}
HELPER = Path(__file__).resolve().parents[2] / "scripts/gpu_ec2_bootstrap_state_versions.py"


def test_inventory_includes_versions_and_delete_markers_for_allowed_keys() -> None:
    payload = {
        "IsTruncated": False,
        "Versions": [
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "one"},
            {"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "two"},
        ],
        "DeleteMarkers": [
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "three"}
        ],
    }

    assert inventory(payload, ALLOWED) == [
        {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "one"},
        {"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "two"},
        {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "three"},
    ]


@pytest.mark.parametrize(
    "payload",
    [
        {
            "Versions": [{"Key": "unrelated/state.tfstate", "VersionId": "one"}],
            "DeleteMarkers": [],
        },
        {
            "Versions": [{"Key": "gpu-ec2/us-east-1/unrelated.tflock", "VersionId": "one"}],
            "DeleteMarkers": [],
        },
    ],
)
def test_inventory_refuses_unexpected_keys(payload: dict[str, object]) -> None:
    with pytest.raises(ValueError, match="unexpected object key"):
        inventory(payload, ALLOWED)


def test_inventory_refuses_truncated_or_oversized_results() -> None:
    with pytest.raises(ValueError, match="truncated"):
        inventory({"IsTruncated": True}, ALLOWED)

    versions = [
        {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": str(index)}
        for index in range(1001)
    ]
    with pytest.raises(ValueError, match="more than 1000"):
        inventory({"Versions": versions, "DeleteMarkers": []}, ALLOWED)


def test_inventory_refuses_missing_version_ids_and_duplicates() -> None:
    with pytest.raises(ValueError, match="missing its version ID"):
        inventory(
            {"Versions": [{"Key": "bootstrap/us-east-1/terraform.tfstate"}]}, ALLOWED
        )

    duplicate = {
        "Versions": [
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "one"},
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "one"},
        ]
    }
    with pytest.raises(ValueError, match="duplicate"):
        inventory(duplicate, ALLOWED)


def test_delete_payload_contains_only_version_specific_deletes() -> None:
    payload = {
        "Versions": [
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "v1"}
        ],
        "DeleteMarkers": [
            {"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "m1"},
            {
                "Key": "gpu-ec2/us-east-1/terraform.tfstate.tflock",
                "VersionId": "lock-marker",
            },
        ],
    }
    result = subprocess.run(
        [
            sys.executable,
            str(HELPER),
            "--allowed-key",
            "bootstrap/us-east-1/terraform.tfstate",
            "--allowed-key",
            "gpu-ec2/us-east-1/terraform.tfstate",
            "--allowed-key",
            "bootstrap/us-east-1/terraform.tfstate.tflock",
            "--allowed-key",
            "gpu-ec2/us-east-1/terraform.tfstate.tflock",
            "--delete-payload",
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "Objects": [
            {"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "v1"},
            {"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "m1"},
            {
                "Key": "gpu-ec2/us-east-1/terraform.tfstate.tflock",
                "VersionId": "lock-marker",
            },
        ],
        "Quiet": False,
    }


def test_delete_result_refuses_partial_s3_errors() -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(HELPER),
            "--allowed-key",
            "bootstrap/us-east-1/terraform.tfstate",
            "--verify-delete-result",
        ],
        input=json.dumps({"Errors": [{"Code": "AccessDenied"}]}),
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 2
    assert "deletion errors" in result.stderr


def _run_helper(payload: dict[str, object], *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(HELPER),
            "--allowed-key",
            "bootstrap/us-east-1/terraform.tfstate",
            "--allowed-key",
            "gpu-ec2/us-east-1/terraform.tfstate",
            "--allowed-key",
            "bootstrap/us-east-1/terraform.tfstate.tflock",
            "--allowed-key",
            "gpu-ec2/us-east-1/terraform.tfstate.tflock",
            *arguments,
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )


def test_active_lock_file_is_rejected_but_historical_versions_are_allowed() -> None:
    key = "gpu-ec2/us-east-1/terraform.tfstate.tflock"
    active = _run_helper(
        {"Versions": [{"Key": key, "VersionId": "v1", "IsLatest": True}]},
        "--assert-no-active-lock-files",
    )
    assert active.returncode == 2
    assert "active Terraform S3 lock" in active.stderr

    inactive = _run_helper(
        {
            "Versions": [{"Key": key, "VersionId": "v1", "IsLatest": False}],
            "DeleteMarkers": [{"Key": key, "VersionId": "m1", "IsLatest": True}],
        },
        "--assert-no-active-lock-files",
    )
    assert inactive.returncode == 0, inactive.stderr


def test_current_gpu_state_may_have_history_but_must_be_empty() -> None:
    key = "gpu-ec2/us-east-1/terraform.tfstate"
    current = _run_helper(
        {"Versions": [{"Key": key, "VersionId": "v1", "IsLatest": True}]},
        "--current-state-key",
        key,
    )
    assert current.returncode == 0
    assert current.stdout.strip() == "version"

    deleted = _run_helper(
        {
            "Versions": [{"Key": key, "VersionId": "v1", "IsLatest": False}],
            "DeleteMarkers": [{"Key": key, "VersionId": "m1", "IsLatest": True}],
        },
        "--current-state-key",
        key,
    )
    assert deleted.returncode == 0
    assert deleted.stdout.strip() == "deleted"

    empty_state = _run_helper({"version": 4, "resources": []}, "--verify-empty-state")
    assert empty_state.returncode == 0
    tracked_state = _run_helper(
        {"version": 4, "resources": [{"mode": "managed", "type": "aws_instance"}]},
        "--verify-empty-state",
    )
    assert tracked_state.returncode == 2
    assert "still tracks" in tracked_state.stderr


def test_lock_table_allows_only_known_state_checksum_records() -> None:
    bucket = "multi-tenant-ai-inference-platform-tfstate-123456789012"
    checksum_key = f"{bucket}/bootstrap/us-east-1/terraform.tfstate-md5"
    result = _run_helper(
        {
            "Count": 1,
            "Items": [{"LockID": {"S": checksum_key}, "Digest": {"S": "a" * 32}}],
        },
        "--lock-table-bucket",
        bucket,
    )
    assert result.returncode == 0, result.stderr

    active_lock = _run_helper(
        {
            "Count": 1,
            "Items": [
                {
                    "LockID": {"S": f"{bucket}/bootstrap/us-east-1/terraform.tfstate"},
                    "Digest": {"S": "a" * 32},
                }
            ],
        },
        "--lock-table-bucket",
        bucket,
    )
    assert active_lock.returncode == 2
    assert "active or unexpected" in active_lock.stderr


def test_delete_result_must_confirm_every_requested_version(tmp_path: Path) -> None:
    requested = tmp_path / "requested.json"
    requested.write_text(
        json.dumps(
            {"Objects": [{"Key": "bootstrap/us-east-1/terraform.tfstate", "VersionId": "v1"}]}
        ),
        encoding="utf-8",
    )
    result = _run_helper(
        {"Errors": [], "Deleted": []},
        "--verify-delete-result",
        "--expected-delete-payload",
        str(requested),
    )

    assert result.returncode == 2
    assert "every requested version" in result.stderr
