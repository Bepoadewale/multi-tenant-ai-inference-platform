"""Tests for the exact, sanitized GPU Terraform plan review."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from scripts.gpu_ec2_plan_summary import EXPECTED_ADDRESSES, TAGGED_ADDRESSES, validate

REPO_ROOT = Path(__file__).resolve().parents[2]
ACCOUNT = "123456789012"
AMI = "ami-0123456789abcdef0"
AZ = "us-east-1a"
EXPIRY = "2026-11-28T18:00:00Z"
RETRY_EXPIRY = "2026-11-28T19:00:00Z"
RENEWED_EXPIRY = "2026-11-28T20:00:00Z"
SECOND_RENEWED_EXPIRY = "2026-11-29T08:00:00Z"
TAGS = {
    "Name": "multi-tenant-ai-inference-platform-gpu-ec2",
    "project": "multi-tenant-ai-inference-platform",
    "environment": "gpu-ec2",
    "managed_by": "terraform",
    "owner": "bepoadewale",
    "cost_scope": "gpu-ec2",
    "expires_at": EXPIRY,
    "data_class": "synthetic-only",
}


def _plan() -> dict:
    after_by_address = {
        "aws_vpc.gpu": {
            "cidr_block": "10.74.0.0/16",
            "enable_dns_support": True,
            "enable_dns_hostnames": True,
        },
        "aws_internet_gateway.gpu": {},
        "aws_subnet.gpu": {
            "cidr_block": "10.74.1.0/24",
            "availability_zone": AZ,
            "map_public_ip_on_launch": True,
        },
        "aws_route_table.gpu": {"route": [{"cidr_block": "0.0.0.0/0"}]},
        "aws_route_table_association.gpu": {},
        "aws_security_group.gpu": {
            "ingress": [],
            "egress": [
                {
                    "protocol": "tcp",
                    "from_port": port,
                    "to_port": port,
                    "cidr_blocks": ["0.0.0.0/0"],
                    "ipv6_cidr_blocks": [],
                    "prefix_list_ids": [],
                    "security_groups": [],
                    "self": False,
                }
                for port in (80, 443)
            ],
        },
        "aws_instance.gpu": {
            "instance_type": "g6.xlarge",
            "ami": AMI,
            "availability_zone": AZ,
            "associate_public_ip_address": True,
            "instance_initiated_shutdown_behavior": "terminate",
            "root_block_device": [
                {
                    "volume_type": "gp3",
                    "volume_size": 100,
                    "encrypted": True,
                    "delete_on_termination": True,
                }
            ],
            "metadata_options": [
                {
                    "http_endpoint": "enabled",
                    "http_tokens": "required",
                    "http_put_response_hop_limit": 1,
                }
            ],
            "tags": TAGS,
            "volume_tags": TAGS,
            "subnet_id": None,
            "vpc_security_group_ids": [],
            "user_data": "SENTINEL_PRIVATE_USER_DATA",
        },
        "aws_scheduler_schedule.expiry": {
            "name": "multi-tenant-ai-inference-platform-gpu-ec2",
            "group_name": "multi-tenant-ai-inference-platform-gpu-ec2",
            "schedule_expression": "at(2026-11-28T18:00:00)",
            "schedule_expression_timezone": "UTC",
            "state": "ENABLED",
            "flexible_time_window": [{"mode": "OFF"}],
            "target": [{"arn": "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"}],
        },
        "aws_iam_role_policy_attachment.ssm_core": {
            "policy_arn": "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
        },
    }
    changes = []
    for address in sorted(EXPECTED_ADDRESSES):
        after = after_by_address.get(address, {})
        if address in TAGGED_ADDRESSES:
            after["tags"] = TAGS
        changes.append(
            {
                "address": address,
                "mode": "managed",
                "change": {"actions": ["create"], "after": deepcopy(after)},
            }
        )
    return {
        "resource_changes": changes,
        "configuration": {
            "root_module": {
                "resources": [
                    {
                        "address": "aws_internet_gateway.gpu",
                        "mode": "managed",
                        "expressions": {
                            "vpc_id": {"references": ["aws_vpc.gpu.id", "aws_vpc.gpu"]}
                        },
                    },
                    {
                        "address": "aws_subnet.gpu",
                        "mode": "managed",
                        "expressions": {
                            "vpc_id": {"references": ["aws_vpc.gpu.id", "aws_vpc.gpu"]}
                        },
                    },
                    {
                        "address": "aws_route_table.gpu",
                        "mode": "managed",
                        "expressions": {
                            "vpc_id": {"references": ["aws_vpc.gpu.id", "aws_vpc.gpu"]},
                            "route": {
                                "references": [
                                    "aws_internet_gateway.gpu.id",
                                    "aws_internet_gateway.gpu",
                                ]
                            },
                        },
                    },
                    {
                        "address": "aws_route_table_association.gpu",
                        "mode": "managed",
                        "expressions": {
                            "subnet_id": {"references": ["aws_subnet.gpu.id", "aws_subnet.gpu"]},
                            "route_table_id": {
                                "references": [
                                    "aws_route_table.gpu.id",
                                    "aws_route_table.gpu",
                                ]
                            },
                        },
                    },
                    {
                        "address": "aws_security_group.gpu",
                        "mode": "managed",
                        "expressions": {
                            "vpc_id": {"references": ["aws_vpc.gpu.id", "aws_vpc.gpu"]}
                        },
                    },
                    {
                        "address": "aws_instance.gpu",
                        "mode": "managed",
                        "expressions": {
                            "subnet_id": {"references": ["aws_subnet.gpu.id", "aws_subnet.gpu"]},
                            "vpc_security_group_ids": {
                                "references": [
                                    "aws_security_group.gpu.id",
                                    "aws_security_group.gpu",
                                ]
                            },
                        },
                    },
                    {
                        "address": "aws_scheduler_schedule.expiry",
                        "mode": "managed",
                        "expressions": {
                            "target": [
                                {
                                    "arn": {
                                        "constant_value": "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"
                                    },
                                    "role_arn": {
                                        "references": [
                                            "aws_iam_role.expiry.arn",
                                            "aws_iam_role.expiry",
                                        ]
                                    },
                                    "input": {
                                        "references": [
                                            "aws_instance.gpu.id",
                                            "aws_instance.gpu",
                                        ]
                                    },
                                }
                            ]
                        },
                    },
                    {
                        "address": "aws_iam_role_policy.expiry",
                        "mode": "managed",
                        "expressions": {
                            "role": {
                                "references": [
                                    "aws_iam_role.expiry.id",
                                    "aws_iam_role.expiry",
                                ]
                            },
                            "policy": {
                                "references": [
                                    "aws_instance.gpu.arn",
                                    "aws_instance.gpu",
                                ]
                            },
                        },
                    },
                ]
            }
        },
    }


def _validate(plan: dict) -> list[dict]:
    return validate(
        plan,
        expected_ami=AMI,
        expected_az=AZ,
        expected_expiry=EXPIRY,
    )


def _capacity_retry_plan(expiry: str = RETRY_EXPIRY) -> dict:
    plan = _plan()
    target_az = "us-east-1b"
    for item in plan["resource_changes"]:
        address = item["address"]
        change = item["change"]
        after = change["after"]
        if address in {
            "aws_instance.gpu",
            "aws_iam_role_policy.expiry",
            "aws_scheduler_schedule.expiry",
        }:
            change["actions"] = ["create"]
        elif address in {"aws_subnet.gpu", "aws_route_table_association.gpu"}:
            change["actions"] = ["delete", "create"]
        elif address in TAGGED_ADDRESSES - {"aws_instance.gpu", "aws_subnet.gpu"}:
            change["actions"] = ["update"] if expiry != EXPIRY else ["no-op"]
            after["tags"] = deepcopy(TAGS)
            after["tags_all"] = deepcopy(TAGS)
            after["tags"]["expires_at"] = expiry
            after["tags_all"]["expires_at"] = expiry
            change["before"] = deepcopy(after)
            change["before"]["tags"]["expires_at"] = EXPIRY
            change["before"]["tags_all"]["expires_at"] = EXPIRY
        else:
            change["actions"] = ["no-op"]
        if address == "aws_subnet.gpu":
            change["before"] = deepcopy(after)
            change["before"].update(id="subnet-old", availability_zone=AZ)
            change["after"]["availability_zone"] = target_az
            change["before"].setdefault("tags_all", deepcopy(TAGS))
            change["after"].setdefault("tags_all", deepcopy(TAGS))
            for field in ("tags", "tags_all"):
                change["before"][field] = deepcopy(TAGS)
                change["before"][field]["expires_at"] = EXPIRY
                change["after"][field] = deepcopy(TAGS)
                change["after"][field]["expires_at"] = expiry
        elif address == "aws_route_table_association.gpu":
            change["before"] = {"subnet_id": "subnet-old"}
        elif address == "aws_instance.gpu":
            change["after"]["availability_zone"] = target_az
            change["after"]["tags"] = {**TAGS, "expires_at": expiry}
            change["after"]["tags_all"] = {**TAGS, "expires_at": expiry}
            change["after"]["volume_tags"] = {**TAGS, "expires_at": expiry}
        elif address == "aws_scheduler_schedule.expiry":
            after["schedule_expression"] = f"at({expiry[:19]})"
    return plan


def _expiry_renewal_plan(current_expiry: str = EXPIRY, new_expiry: str = RENEWED_EXPIRY) -> dict:
    plan = _plan()
    for item in plan["resource_changes"]:
        address = item["address"]
        change = item["change"]
        after = change["after"]
        before = deepcopy(after)
        actions = ["no-op"]
        if address in TAGGED_ADDRESSES:
            for field in ("tags", "tags_all"):
                before[field] = {**TAGS, "expires_at": current_expiry}
                after[field] = {**TAGS, "expires_at": new_expiry}
            if address == "aws_instance.gpu":
                before["volume_tags"] = {**TAGS, "expires_at": current_expiry}
                after["volume_tags"] = {**TAGS, "expires_at": new_expiry}
            actions = ["update"]
        if address == "aws_scheduler_schedule.expiry":
            before["schedule_expression"] = f"at({current_expiry[:19]})"
            after["schedule_expression"] = f"at({new_expiry[:19]})"
            actions = ["update"]
        change["actions"] = actions
        change["before"] = before
        change["after"] = after
    return plan


def _change(plan: dict, address: str) -> dict:
    return next(
        item["change"]["after"] for item in plan["resource_changes"] if item["address"] == address
    )


def _expressions(plan: dict, address: str) -> dict:
    return next(
        item["expressions"]
        for item in plan["configuration"]["root_module"]["resources"]
        if item["address"] == address
    )


def test_accepts_exact_safe_single_l4_plan() -> None:
    changes = _validate(_plan())
    assert len(changes) == 14
    assert {item["address"] for item in changes} == EXPECTED_ADDRESSES


def test_accepts_capacity_retry_with_only_project_network_replacements() -> None:
    changes = validate(
        _capacity_retry_plan(),
        expected_ami=AMI,
        expected_az="us-east-1b",
        expected_expiry=RETRY_EXPIRY,
        mode="capacity-retry",
    )
    assert len(changes) == 14


def test_accepts_capacity_retry_without_changing_the_existing_expiry() -> None:
    changes = validate(
        _capacity_retry_plan(EXPIRY),
        expected_ami=AMI,
        expected_az="us-east-1b",
        expected_expiry=EXPIRY,
        mode="capacity-retry",
    )
    assert len(changes) == 14


def test_accepts_expiry_renewal_without_replacing_or_reconfiguring_the_instance() -> None:
    plan = _expiry_renewal_plan()
    changes = validate(
        plan,
        expected_ami=AMI,
        expected_az=AZ,
        expected_expiry=RENEWED_EXPIRY,
        current_expiry=EXPIRY,
        mode="expiry-renewal",
    )
    assert len(changes) == 14
    instance = next(item for item in changes if item["address"] == "aws_instance.gpu")
    assert instance["change"]["actions"] == ["update"]
    assert instance["change"]["before"]["user_data"] == instance["change"]["after"]["user_data"]


def test_accepts_repeated_renewal_while_preserving_original_cloud_init() -> None:
    plan = _expiry_renewal_plan(RENEWED_EXPIRY, SECOND_RENEWED_EXPIRY)
    changes = validate(
        plan,
        expected_ami=AMI,
        expected_az=AZ,
        expected_expiry=SECOND_RENEWED_EXPIRY,
        current_expiry=RENEWED_EXPIRY,
        mode="expiry-renewal",
    )
    instance = next(item for item in changes if item["address"] == "aws_instance.gpu")
    assert instance["change"]["actions"] == ["update"]
    assert instance["change"]["before"]["user_data"] == instance["change"]["after"]["user_data"]


@pytest.mark.parametrize(
    "mutation",
    [
        lambda plan: next(
            item for item in plan["resource_changes"] if item["address"] == "aws_instance.gpu"
        )["change"].update(actions=["delete", "create"]),
        lambda plan: next(
            item for item in plan["resource_changes"] if item["address"] == "aws_instance.gpu"
        )["change"]["after"].update(user_data="changed user data"),
        lambda plan: next(
            item for item in plan["resource_changes"] if item["address"] == "aws_security_group.gpu"
        )["change"]["after"]["tags"].update(owner="other"),
        lambda plan: next(
            item
            for item in plan["resource_changes"]
            if item["address"] == "aws_scheduler_schedule.expiry"
        )["change"]["after"].update(state="DISABLED"),
    ],
)
def test_rejects_unsafe_expiry_renewal_changes(mutation) -> None:
    plan = _expiry_renewal_plan()
    mutation(plan)
    with pytest.raises(ValueError, match="expiry-renewal"):
        validate(
            plan,
            expected_ami=AMI,
            expected_az=AZ,
            expected_expiry=RENEWED_EXPIRY,
            current_expiry=EXPIRY,
            mode="expiry-renewal",
        )


def test_capacity_retry_cli_reports_only_the_scoped_replacements() -> None:
    environment = os.environ.copy()
    environment.update(
        {
            "GPU_EC2_UBUNTU_AMI_ID": AMI,
            "GPU_EC2_AZ": "us-east-1b",
            "GPU_EC2_EXPIRES_AT": RETRY_EXPIRY,
        }
    )
    result = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts/gpu_ec2_plan_summary.py"),
            "--mode",
            "capacity-retry",
        ],
        input=json.dumps(_capacity_retry_plan()),
        text=True,
        capture_output=True,
        env=environment,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "5 create, 8 update, 2 delete" in result.stdout
    assert "only expiry tags on retained resources change" in result.stdout
    assert "SENTINEL_PRIVATE_USER_DATA" not in result.stdout + result.stderr


def test_rejects_capacity_retry_that_changes_an_unrelated_resource() -> None:
    plan = _capacity_retry_plan()
    next(item for item in plan["resource_changes"] if item["address"] == "aws_vpc.gpu")["change"][
        "actions"
    ] = ["delete", "create"]
    with pytest.raises(ValueError, match="capacity-retry plan may only"):
        validate(
            plan,
            expected_ami=AMI,
            expected_az="us-east-1b",
            expected_expiry=RETRY_EXPIRY,
            mode="capacity-retry",
        )


def test_rejects_capacity_retry_without_changing_zones() -> None:
    plan = _capacity_retry_plan()
    next(item for item in plan["resource_changes"] if item["address"] == "aws_subnet.gpu")[
        "change"
    ]["before"]["availability_zone"] = "us-east-1b"
    with pytest.raises(ValueError, match="different us-east-1 zone"):
        validate(
            plan,
            expected_ami=AMI,
            expected_az="us-east-1b",
            expected_expiry=RETRY_EXPIRY,
            mode="capacity-retry",
        )


@pytest.mark.parametrize(
    "mutation",
    [
        lambda plan: _change(plan, "aws_vpc.gpu").update(cidr_block="10.75.0.0/16"),
        lambda plan: _change(plan, "aws_vpc.gpu")["tags"].update(owner="someone-else"),
        lambda plan: _change(plan, "aws_vpc.gpu")["tags"].update(expires_at="2026-11-28T20:00:00Z"),
    ],
)
def test_rejects_capacity_retry_updates_beyond_the_reviewed_expiry(mutation) -> None:
    plan = _capacity_retry_plan()
    mutation(plan)
    with pytest.raises(ValueError, match="may update only the reviewed expiry tags"):
        validate(
            plan,
            expected_ami=AMI,
            expected_az="us-east-1b",
            expected_expiry=RETRY_EXPIRY,
            mode="capacity-retry",
        )


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda plan: plan["resource_changes"].pop(), "exactly the 14"),
        (
            lambda plan: plan["resource_changes"].append(
                {
                    "address": "aws_db_instance.unexpected",
                    "mode": "managed",
                    "change": {"actions": ["create"], "after": {}},
                }
            ),
            "exactly the 14",
        ),
        (
            lambda plan: plan["resource_changes"][0]["change"].update(actions=["delete", "create"]),
            "creates only",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu").update(ami="ami-unapproved"),
            "instance settings",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu").update(
                associate_public_ip_address=False
            ),
            "instance settings",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu")["root_block_device"][0].update(
                encrypted=False
            ),
            "encrypted 100-120 GiB",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu").update(instance_type="g6.2xlarge"),
            "instance settings",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu")["metadata_options"][0].update(
                http_put_response_hop_limit=2
            ),
            "one-hop metadata",
        ),
        (
            lambda plan: _change(plan, "aws_security_group.gpu").update(
                ingress=[
                    {"protocol": "-1", "from_port": 0, "to_port": 0, "cidr_blocks": ["0.0.0.0/0"]}
                ]
            ),
            "inbound",
        ),
        (
            lambda plan: _change(plan, "aws_security_group.gpu")["egress"].append(
                {
                    "protocol": "-1",
                    "from_port": 0,
                    "to_port": 0,
                    "cidr_blocks": ["0.0.0.0/0"],
                }
            ),
            "egress",
        ),
        (
            lambda plan: _change(plan, "aws_instance.gpu").update(
                tags={**TAGS, "owner": "someone-else"}
            ),
            "required project tags",
        ),
        (
            lambda plan: _change(plan, "aws_route_table.gpu").update(
                tags={**TAGS, "cost_scope": "other-project"}
            ),
            "required project tags",
        ),
        (
            lambda plan: _change(plan, "aws_scheduler_schedule.expiry").update(
                schedule_expression="at(2026-11-28T20:00:00)"
            ),
            "exact UTC deadline",
        ),
        (
            lambda plan: _change(plan, "aws_scheduler_schedule.expiry")["target"][0].update(
                arn="arn:aws:scheduler:::aws-sdk:lambda:invoke"
            ),
            "TerminateInstances",
        ),
        (
            lambda plan: _change(plan, "aws_scheduler_schedule.expiry").update(
                group_name="unrelated"
            ),
            "project schedule group",
        ),
    ],
)
def test_rejects_unsafe_plan_mutations(mutation, message: str) -> None:
    plan = deepcopy(_plan())
    mutation(plan)
    with pytest.raises(ValueError, match=message):
        _validate(plan)


@pytest.mark.parametrize(
    "address, expression, references, message",
    [
        (
            "aws_scheduler_schedule.expiry",
            "role_arn",
            ["aws_iam_role.instance.arn", "aws_iam_role.instance"],
            "project-only termination role",
        ),
        (
            "aws_scheduler_schedule.expiry",
            "input",
            ["aws_instance.other.id", "aws_instance.other"],
            "only the project GPU instance",
        ),
        (
            "aws_iam_role_policy.expiry",
            "policy",
            ["aws_instance.other.arn", "aws_instance.other"],
            "only the project GPU instance",
        ),
    ],
)
def test_rejects_expiry_bindings_to_other_resources(
    address: str, expression: str, references: list[str], message: str
) -> None:
    plan = _plan()
    resource = next(
        item
        for item in plan["configuration"]["root_module"]["resources"]
        if item["address"] == address
    )
    target_expression = resource["expressions"]
    if address == "aws_scheduler_schedule.expiry":
        target_expression["target"][0][expression] = {"references": references}
    else:
        target_expression[expression] = {"references": references}

    with pytest.raises(ValueError, match=message):
        _validate(plan)


def test_rejects_schedule_configuration_for_another_action() -> None:
    plan = _plan()
    schedule = next(
        item
        for item in plan["configuration"]["root_module"]["resources"]
        if item["address"] == "aws_scheduler_schedule.expiry"
    )
    schedule["expressions"]["target"][0]["arn"]["constant_value"] = (
        "arn:aws:scheduler:::aws-sdk:lambda:invoke"
    )

    with pytest.raises(ValueError, match="configuration must call EC2 TerminateInstances"):
        _validate(plan)


@pytest.mark.parametrize(
    "address, argument, references, message",
    [
        (
            "aws_subnet.gpu",
            "vpc_id",
            ["aws_vpc.other.id", "aws_vpc.other"],
            "network aws_subnet.gpu.vpc_id",
        ),
        (
            "aws_instance.gpu",
            "subnet_id",
            ["aws_subnet.other.id", "aws_subnet.other"],
            "network aws_instance.gpu.subnet_id",
        ),
        (
            "aws_route_table_association.gpu",
            "route_table_id",
            ["aws_route_table.other.id", "aws_route_table.other"],
            "network aws_route_table_association.gpu.route_table_id",
        ),
    ],
)
def test_rejects_network_bindings_to_other_resources(
    address: str, argument: str, references: list[str], message: str
) -> None:
    plan = _plan()
    _expressions(plan, address)[argument] = {"references": references}

    with pytest.raises(ValueError, match=message):
        _validate(plan)


def test_rejects_internet_route_bound_to_another_gateway() -> None:
    plan = _plan()
    _expressions(plan, "aws_route_table.gpu")["route"] = {
        "references": ["aws_internet_gateway.other.id", "aws_internet_gateway.other"]
    }

    with pytest.raises(ValueError, match="internet route must use the project internet gateway"):
        _validate(plan)


def test_rejects_subnet_outside_the_reviewed_project_range() -> None:
    plan = _plan()
    _change(plan, "aws_subnet.gpu").update(cidr_block="10.74.2.0/24")

    with pytest.raises(ValueError, match="approved public GPU subnet"):
        _validate(plan)


def test_cli_prints_safe_summary_without_user_data() -> None:
    environment = os.environ.copy()
    environment.update(
        {
            "GPU_EC2_UBUNTU_AMI_ID": AMI,
            "GPU_EC2_AZ": AZ,
            "GPU_EC2_EXPIRES_AT": EXPIRY,
        }
    )
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/gpu_ec2_plan_summary.py")],
        input=json.dumps(_plan()),
        text=True,
        capture_output=True,
        env=environment,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "14 create, 0 update, 0 delete" in result.stdout
    assert "SENTINEL_PRIVATE_USER_DATA" not in result.stdout + result.stderr


def test_rejects_plan_with_unreviewed_instance_inputs_before_summary() -> None:
    environment = os.environ.copy()
    environment.update(
        {
            "GPU_EC2_UBUNTU_AMI_ID": "ami-11111111111111111",
            "GPU_EC2_AZ": AZ,
            "GPU_EC2_EXPIRES_AT": EXPIRY,
        }
    )
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts/gpu_ec2_plan_summary.py")],
        input=json.dumps(_plan()),
        text=True,
        capture_output=True,
        env=environment,
        check=False,
    )
    assert result.returncode == 2
    assert "instance settings" in result.stderr
    assert "SENTINEL_PRIVATE_USER_DATA" not in result.stdout + result.stderr


def test_rejects_availability_zone_outside_exact_us_east_1_shape() -> None:
    with pytest.raises(ValueError, match="Availability Zone"):
        validate(_plan(), expected_ami=AMI, expected_az="us-east-10a", expected_expiry=EXPIRY)


@pytest.mark.parametrize("plan", [[], {"resource_changes": [None]}])
def test_rejects_malformed_plan_json_shapes(plan) -> None:
    with pytest.raises(ValueError, match="Terraform JSON"):
        validate(plan, expected_ami=AMI, expected_az=AZ, expected_expiry=EXPIRY)


CURRENT_TERMINATED_EXPIRY = "2026-12-02T01:58:00Z"
RECREATE_EXPIRY = "2026-12-02T11:00:00Z"
OLD_INSTANCE_ID = "i-0df031bf6ff53c4e7"


def _instance_recreate_plan(expiry: str = RECREATE_EXPIRY) -> dict:
    """Shape of the real plan after the EC2 instance was terminated by its expiry schedule."""
    plan = _plan()
    old_tags = {**TAGS, "expires_at": CURRENT_TERMINATED_EXPIRY}
    new_tags = {**TAGS, "expires_at": expiry}
    for item in plan["resource_changes"]:
        address = item["address"]
        change = item["change"]
        after = change["after"]
        if address == "aws_instance.gpu":
            change["actions"] = ["create"]
            after["tags"] = dict(new_tags)
            after["tags_all"] = dict(new_tags)
            after["volume_tags"] = dict(new_tags)
        elif address == "aws_iam_role_policy.expiry":
            change["actions"] = ["update"]
            change["before"] = {
                **deepcopy(after),
                "policy": json.dumps(
                    {
                        "Version": "2012-10-17",
                        "Statement": [
                            {
                                "Action": ["ec2:TerminateInstances"],
                                "Effect": "Allow",
                                "Resource": f"arn:aws:ec2:us-east-1:654654474502:instance/{OLD_INSTANCE_ID}",
                            }
                        ],
                    }
                ),
            }
            after["policy"] = None
        elif address == "aws_scheduler_schedule.expiry":
            change["actions"] = ["update"]
            target = {
                "arn": "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances",
                "role_arn": "arn:aws:iam::654654474502:role/scheduler",
                "dead_letter_config": [],
                "ecs_parameters": [],
                "eventbridge_parameters": [],
                "kinesis_parameters": [],
                "retry_policy": [
                    {"maximum_event_age_in_seconds": 86400, "maximum_retry_attempts": 185}
                ],
                "input": json.dumps({"InstanceIds": [OLD_INSTANCE_ID]}),
            }
            change["before"] = {
                **deepcopy(after),
                "schedule_expression": f"at({CURRENT_TERMINATED_EXPIRY[:19]})",
                "target": [dict(target)],
            }
            after["schedule_expression"] = f"at({expiry[:19]})"
            after["target"] = [{**target, "input": None}]
        elif address in TAGGED_ADDRESSES:
            before = deepcopy(after)
            before["tags"] = dict(old_tags)
            before["tags_all"] = dict(old_tags)
            after["tags"] = dict(new_tags)
            after["tags_all"] = dict(new_tags)
            change["before"] = before
            change["actions"] = ["update"]
        else:
            change["actions"] = ["no-op"]
    return plan


def _recreate_validate(plan: dict, expiry: str = RECREATE_EXPIRY) -> list[dict]:
    return validate(
        plan,
        expected_ami=AMI,
        expected_az=AZ,
        expected_expiry=expiry,
        current_expiry=CURRENT_TERMINATED_EXPIRY,
        mode="instance-recreate",
    )


def test_accepts_instance_recreate_after_termination() -> None:
    changes = _recreate_validate(_instance_recreate_plan())
    actions = {item["address"]: item["change"]["actions"] for item in changes}
    assert actions["aws_instance.gpu"] == ["create"]
    assert actions["aws_scheduler_schedule.expiry"] == ["update"]


def test_instance_recreate_refuses_a_non_advancing_expiry() -> None:
    with pytest.raises(ValueError, match="later exact deadline"):
        validate(
            _instance_recreate_plan(),
            expected_ami=AMI,
            expected_az=AZ,
            expected_expiry=CURRENT_TERMINATED_EXPIRY,
            current_expiry=CURRENT_TERMINATED_EXPIRY,
            mode="instance-recreate",
        )


def test_instance_recreate_refuses_any_deletion() -> None:
    plan = _instance_recreate_plan()
    _change_actions(plan, "aws_subnet.gpu", ["delete", "create"])
    with pytest.raises(ValueError, match="instance-recreate may only"):
        _recreate_validate(plan)


def test_instance_recreate_refuses_scheduler_retarget_to_another_resource() -> None:
    plan = _instance_recreate_plan()
    item = next(
        i for i in plan["resource_changes"] if i["address"] == "aws_scheduler_schedule.expiry"
    )
    item["change"]["after"]["target"][0]["arn"] = "arn:aws:scheduler:::aws-sdk:ec2:stopInstances"
    with pytest.raises(ValueError, match="Scheduler deadline and its instance target"):
        _recreate_validate(plan)


def test_instance_recreate_refuses_unscoped_expiry_policy() -> None:
    plan = _instance_recreate_plan()
    item = next(i for i in plan["resource_changes"] if i["address"] == "aws_iam_role_policy.expiry")
    item["change"]["before"]["policy"] = json.dumps(
        {
            "Version": "2012-10-17",
            "Statement": [{"Action": ["ec2:*"], "Effect": "Allow", "Resource": "*"}],
        }
    )
    with pytest.raises(ValueError, match="instance-scoped expiry policy"):
        _recreate_validate(plan)


def test_instance_recreate_refuses_a_changed_network_resource() -> None:
    plan = _instance_recreate_plan()
    item = next(i for i in plan["resource_changes"] if i["address"] == "aws_security_group.gpu")
    item["change"]["actions"] = ["update"]
    item["change"]["before"] = deepcopy(item["change"]["after"])
    item["change"]["before"]["ingress"] = [{"from_port": 22}]
    with pytest.raises(ValueError, match="may update only expiry tags"):
        _recreate_validate(plan)


def _change_actions(plan: dict, address: str, actions: list[str]) -> None:
    next(i for i in plan["resource_changes"] if i["address"] == address)["change"]["actions"] = (
        actions
    )
