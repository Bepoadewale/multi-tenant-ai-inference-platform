from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from scripts.gpu_ec2_migration_summary import REPLACEMENTS, UPDATES, validate
from scripts.gpu_ec2_plan_summary import EXPECTED_ADDRESSES

SOURCE_ID = "i-0123456789abcdef0"
EXPIRY = "2026-11-30T17:30:00Z"


def _migration_plan() -> dict[str, Any]:
    tags = {
        "project": "multi-tenant-ai-inference-platform",
        "environment": "gpu-ec2",
        "managed_by": "terraform",
        "owner": "bepoadewale",
        "cost_scope": "gpu-ec2",
        "expires_at": EXPIRY,
        "data_class": "synthetic-only",
    }
    instance_after = {
        "instance_type": "g6.xlarge",
        "ami": "ami-0123456789abcdef0",
        "availability_zone": "us-east-1a",
        "instance_initiated_shutdown_behavior": "terminate",
        "metadata_options": [{
            "http_endpoint": "enabled",
            "http_tokens": "required",
            "http_put_response_hop_limit": 1,
        }],
        "root_block_device": [{
            "volume_type": "gp3",
            "volume_size": 100,
            "encrypted": True,
            "delete_on_termination": True,
        }],
        "user_data": "#cloud-config\nOnCalendar=2026-11-30 17:30:00 UTC\n",
        "tags": tags,
        "volume_tags": tags,
    }
    schedule = {
        "schedule_expression": "at(2026-11-30T17:30:00)",
        "schedule_expression_timezone": "UTC",
        "state": "ENABLED",
        "flexible_time_window": [{"mode": "OFF"}],
        "target": [{"arn": "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"}],
    }
    resources = []
    for address in sorted(EXPECTED_ADDRESSES):
        actions = ["no-op"]
        before: dict[str, Any] = {}
        after: dict[str, Any] = {}
        if address in REPLACEMENTS:
            actions = ["delete", "create"]
        if address in UPDATES:
            actions = ["update"]
        if address == "aws_instance.gpu":
            before = {
                "id": SOURCE_ID,
                "availability_zone": "us-east-1c",
                "instance_type": "g6.xlarge",
                "tags": tags,
            }
            after = instance_after
        elif address == "aws_subnet.gpu":
            before = {"availability_zone": "us-east-1c", "cidr_block": "10.74.1.0/24"}
            after = {
                "availability_zone": "us-east-1a",
                "cidr_block": "10.74.1.0/24",
                "map_public_ip_on_launch": True,
                "tags": tags,
            }
        elif address == "aws_scheduler_schedule.expiry":
            after = schedule
        resources.append({
            "address": address,
            "mode": "managed",
            "change": {"actions": actions, "before": before, "after": after},
        })

    return {
        "resource_changes": resources,
        "configuration": {
            "root_module": {
                "resources": [
                    {
                        "address": "aws_subnet.gpu",
                        "mode": "managed",
                        "expressions": {"vpc_id": {"references": ["aws_vpc.gpu.id", "aws_vpc.gpu"]}},
                    },
                    {
                        "address": "aws_route_table_association.gpu",
                        "mode": "managed",
                        "expressions": {
                            "subnet_id": {"references": ["aws_subnet.gpu.id", "aws_subnet.gpu"]},
                            "route_table_id": {"references": ["aws_route_table.gpu.id", "aws_route_table.gpu"]},
                        },
                    },
                    {
                        "address": "aws_instance.gpu",
                        "mode": "managed",
                        "expressions": {
                            "subnet_id": {"references": ["aws_subnet.gpu.id", "aws_subnet.gpu"]},
                            "vpc_security_group_ids": {"references": ["aws_security_group.gpu.id", "aws_security_group.gpu"]},
                            "user_data": {"references": ["path.module", "local.expiry_systemd"]},
                        },
                    },
                    {
                        "address": "aws_scheduler_schedule.expiry",
                        "mode": "managed",
                        "expressions": {
                            "target": [{
                                "input": {"references": ["aws_instance.gpu.id", "aws_instance.gpu"]},
                                "role_arn": {"references": ["aws_iam_role.expiry.arn", "aws_iam_role.expiry"]},
                            }],
                        },
                    },
                    {
                        "address": "aws_iam_role_policy.expiry",
                        "mode": "managed",
                        "expressions": {
                            "role": {"references": ["aws_iam_role.expiry.id", "aws_iam_role.expiry"]},
                            "policy": {"references": ["aws_instance.gpu.arn", "aws_instance.gpu"]},
                        },
                    },
                ],
            },
        },
    }


def _validate(plan: dict[str, Any]) -> list[dict[str, Any]]:
    return validate(
        plan,
        expected_ami="ami-0123456789abcdef0",
        source_az="us-east-1c",
        target_az="us-east-1a",
        expiry=EXPIRY,
        source_instance_id=SOURCE_ID,
    )


def test_allows_only_the_expected_single_instance_az_migration() -> None:
    changed = _validate(_migration_plan())
    assert {item["address"] for item in changed} == REPLACEMENTS | UPDATES
    assert len(changed) == 5


@pytest.mark.parametrize(
    ("address", "actions"),
    [
        ("aws_security_group.gpu", ["update"]),
        ("aws_instance.gpu", ["delete"]),
        ("aws_iam_role_policy.expiry", ["delete", "create"]),
    ],
)
def test_rejects_unapproved_resource_actions(address: str, actions: list[str]) -> None:
    plan = _migration_plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == address)
    resource["change"]["actions"] = actions
    with pytest.raises(ValueError):
        _validate(plan)


def test_rejects_wrong_source_instance_or_source_zone() -> None:
    plan = _migration_plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == "aws_instance.gpu")
    resource["change"]["before"]["id"] = "i-0fedcba9876543210"
    with pytest.raises(ValueError, match="replacement instance"):
        _validate(plan)


def test_rejects_changed_expiry_or_unencrypted_disk() -> None:
    plan = _migration_plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == "aws_instance.gpu")
    resource["change"]["after"]["root_block_device"][0]["encrypted"] = False
    with pytest.raises(ValueError, match="IMDSv2"):
        _validate(plan)

    plan = _migration_plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == "aws_scheduler_schedule.expiry")
    resource["change"]["after"]["schedule_expression"] = "at(2026-11-30T18:30:00)"
    with pytest.raises(ValueError, match="exact enabled UTC"):
        _validate(plan)

    plan = _migration_plan()
    instance_configuration = next(
        item
        for item in plan["configuration"]["root_module"]["resources"]
        if item["address"] == "aws_instance.gpu"
    )
    instance_configuration["expressions"]["user_data"] = {"references": ["local.other"]}
    with pytest.raises(ValueError, match="reviewed expiry template"):
        _validate(plan)


def test_rejects_same_or_non_us_east_1_availability_zone() -> None:
    plan = _migration_plan()
    with pytest.raises(ValueError, match="different us-east-1"):
        validate(
            plan,
            expected_ami="ami-0123456789abcdef0",
            source_az="us-east-1a",
            target_az="us-east-1a",
            expiry=EXPIRY,
            source_instance_id=SOURCE_ID,
        )


def test_does_not_mutate_the_plan_fixture() -> None:
    plan = _migration_plan()
    original = deepcopy(plan)
    _validate(plan)
    assert plan == original
