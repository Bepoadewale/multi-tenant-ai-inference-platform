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
            "Versions": [{"Key": "gpu-ec2/us-east-1/terraform.tfstate.tflock", "VersionId": "one"}],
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
            {"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "m1"}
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
            *arguments,
        ],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("field", ["Versions", "DeleteMarkers"])
def test_gpu_state_key_must_have_no_versions_or_markers(field: str) -> None:
    result = _run_helper(
        {field: [{"Key": "gpu-ec2/us-east-1/terraform.tfstate", "VersionId": "v1"}]},
        "--assert-key-empty",
        "gpu-ec2/us-east-1/terraform.tfstate",
    )

    assert result.returncode == 2
    assert "GPU Terraform state key" in result.stderr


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
