"""Reject unsafe GPU plans and print a small, non-sensitive review summary."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from copy import deepcopy
from typing import Any

PROJECT = "multi-tenant-ai-inference-platform"
EXPECTED_ADDRESSES = {
    "aws_vpc.gpu",
    "aws_internet_gateway.gpu",
    "aws_subnet.gpu",
    "aws_route_table.gpu",
    "aws_route_table_association.gpu",
    "aws_security_group.gpu",
    "aws_iam_role.instance",
    "aws_iam_role_policy_attachment.ssm_core",
    "aws_iam_instance_profile.gpu",
    "aws_instance.gpu",
    "aws_scheduler_schedule_group.gpu",
    "aws_iam_role.expiry",
    "aws_iam_role_policy.expiry",
    "aws_scheduler_schedule.expiry",
}
TAGGED_ADDRESSES = {
    "aws_vpc.gpu",
    "aws_internet_gateway.gpu",
    "aws_subnet.gpu",
    "aws_route_table.gpu",
    "aws_security_group.gpu",
    "aws_iam_role.instance",
    "aws_iam_instance_profile.gpu",
    "aws_instance.gpu",
    "aws_scheduler_schedule_group.gpu",
    "aws_iam_role.expiry",
}


def _nested(after: dict[str, Any], key: str) -> dict[str, Any]:
    value = after.get(key)
    if isinstance(value, list) and value and isinstance(value[0], dict):
        return value[0]
    return value if isinstance(value, dict) else {}


def _resource_expressions(plan: dict[str, Any], address: str) -> dict[str, Any]:
    configuration = plan.get("configuration")
    root_module = configuration.get("root_module") if isinstance(configuration, dict) else None
    resources = root_module.get("resources") if isinstance(root_module, dict) else None
    if not isinstance(resources, list):
        raise ValueError("saved plan configuration expressions are missing")
    matches = [
        resource
        for resource in resources
        if isinstance(resource, dict)
        and resource.get("mode") == "managed"
        and resource.get("address") == address
    ]
    if len(matches) != 1 or not isinstance(matches[0].get("expressions"), dict):
        raise ValueError(f"saved plan configuration for {address} is missing or ambiguous")
    return matches[0]["expressions"]


def _references(expression: Any) -> set[str]:
    if not isinstance(expression, dict):
        return set()
    references = expression.get("references")
    if not isinstance(references, list) or any(not isinstance(item, str) for item in references):
        return set()
    return set(references)


def _only_expiry_tag_change(
    change: dict[str, Any], expected_expiry: str, current_expiry: str | None = None
) -> bool:
    before = change.get("before")
    after = change.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False

    before_copy = deepcopy(before)
    after_copy = deepcopy(after)
    changed = False
    for field in ("tags", "tags_all", "volume_tags"):
        old_tags = before_copy.get(field)
        new_tags = after_copy.get(field)
        if old_tags is None and new_tags is None:
            continue
        if not isinstance(old_tags, dict) or not isinstance(new_tags, dict):
            return False
        old_expiry = old_tags.pop("expires_at", None)
        new_expiry = new_tags.pop("expires_at", None)
        if (
            old_expiry in (None, expected_expiry)
            or (current_expiry is not None and old_expiry != current_expiry)
            or new_expiry != expected_expiry
        ):
            return False
        if old_tags != new_tags:
            return False
        changed = True

    for field in ("tags", "tags_all", "volume_tags"):
        before_copy.pop(field, None)
        after_copy.pop(field, None)
    return changed and before_copy == after_copy


def _only_schedule_expiry_change(
    change: dict[str, Any], expected_expiry: str, current_expiry: str
) -> bool:
    before = change.get("before")
    after = change.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    before_copy = deepcopy(before)
    after_copy = deepcopy(after)
    old_expiry = before_copy.pop("schedule_expression", None)
    new_expiry = after_copy.pop("schedule_expression", None)
    return (
        isinstance(old_expiry, str)
        and old_expiry == f"at({current_expiry[:19]})"
        and new_expiry == f"at({expected_expiry[:19]})"
        and before_copy == after_copy
    )


def _only_schedule_retarget(
    change: dict[str, Any], expected_expiry: str, current_expiry: str
) -> bool:
    """Allow the reviewed deadline and the replacement instance target, nothing else."""
    before = change.get("before")
    after = change.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if before.get("schedule_expression") != f"at({current_expiry[:19]})":
        return False
    if after.get("schedule_expression") != f"at({expected_expiry[:19]})":
        return False
    before_targets = before.get("target")
    after_targets = after.get("target")
    if not (isinstance(before_targets, list) and isinstance(after_targets, list)):
        return False
    if len(before_targets) != 1 or len(after_targets) != 1:
        return False
    before_target = deepcopy(before_targets[0])
    after_target = deepcopy(after_targets[0])
    before_input = before_target.pop("input", None)
    after_input = after_target.pop("input", None)
    if before_target != after_target:
        return False
    if isinstance(before_input, str):
        try:
            if json.loads(before_input).get("InstanceIds") is None:
                return False
        except (ValueError, AttributeError):
            return False
    if after_input is not None and not isinstance(after_input, str):
        return False
    before_copy = deepcopy(before)
    after_copy = deepcopy(after)
    for key in ("schedule_expression", "target"):
        before_copy.pop(key, None)
        after_copy.pop(key, None)
    return before_copy == after_copy


def _only_instance_policy_retarget(change: dict[str, Any]) -> bool:
    """The expiry policy must stay limited to terminating one instance; its ID is replaced."""
    before = change.get("before")
    after = change.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if before.get("role") != after.get("role") or before.get("name") != after.get("name"):
        return False
    try:
        policy = json.loads(before.get("policy") or "{}")
    except (ValueError, TypeError):
        return False
    statements = policy.get("Statement") if isinstance(policy, dict) else None
    if not isinstance(statements, list) or len(statements) != 1:
        return False
    statement = statements[0]
    return (
        statement.get("Action") == ["ec2:TerminateInstances"]
        and statement.get("Effect") == "Allow"
        and isinstance(statement.get("Resource"), str)
        and statement["Resource"].startswith("arn:aws:ec2:us-east-1:")
        and ":instance/i-" in statement["Resource"]
    )


def validate(
    plan: dict[str, Any],
    *,
    expected_ami: str,
    expected_az: str,
    expected_expiry: str,
    current_expiry: str | None = None,
    mode: str = "initial",
) -> list[dict[str, Any]]:
    if not isinstance(plan, dict):
        raise ValueError("Terraform JSON must be an object")
    if not re.fullmatch(r"us-east-1[a-z]", expected_az):
        raise ValueError("reviewed Availability Zone is outside us-east-1")
    raw_changes = plan.get("resource_changes")
    if not isinstance(raw_changes, list) or any(not isinstance(item, dict) for item in raw_changes):
        raise ValueError("Terraform JSON must contain a resource_changes list")

    changes = [item for item in raw_changes if item.get("mode", "managed") == "managed"]
    addresses = {item.get("address") for item in changes}
    if addresses != EXPECTED_ADDRESSES or len(changes) != len(EXPECTED_ADDRESSES):
        raise ValueError("saved plan does not contain exactly the 14 approved GPU-root resources")
    if mode == "initial":
        allowed_actions = {address: [["create"]] for address in EXPECTED_ADDRESSES}
    elif mode == "capacity-retry":
        allowed_actions = {address: [["no-op"]] for address in EXPECTED_ADDRESSES}
        for address in TAGGED_ADDRESSES - {"aws_instance.gpu", "aws_subnet.gpu"}:
            allowed_actions[address] = [["no-op"], ["update"]]
        allowed_actions.update(
            {
                "aws_instance.gpu": [["create"]],
                "aws_iam_role_policy.expiry": [["create"]],
                "aws_scheduler_schedule.expiry": [["create"]],
                "aws_subnet.gpu": [["delete", "create"]],
                "aws_route_table_association.gpu": [["delete", "create"]],
            }
        )
    elif mode == "expiry-renewal":
        if (
            not isinstance(current_expiry, str)
            or not re.fullmatch(
                r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", current_expiry
            )
            or expected_expiry <= current_expiry
        ):
            raise ValueError(
                "expiry-renewal requires a later exact deadline than the current expiry"
            )
        allowed_actions = {address: [["no-op"]] for address in EXPECTED_ADDRESSES}
        for address in TAGGED_ADDRESSES:
            allowed_actions[address] = [["no-op"], ["update"]]
        allowed_actions["aws_scheduler_schedule.expiry"] = [["no-op"], ["update"]]
    elif mode == "instance-recreate":
        if (
            not isinstance(current_expiry, str)
            or not re.fullmatch(
                r"20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", current_expiry
            )
            or expected_expiry <= current_expiry
        ):
            raise ValueError(
                "instance-recreate requires a later exact deadline than the current expiry"
            )
        allowed_actions = {address: [["no-op"]] for address in EXPECTED_ADDRESSES}
        for address in TAGGED_ADDRESSES - {"aws_instance.gpu"}:
            allowed_actions[address] = [["no-op"], ["update"]]
        allowed_actions.update(
            {
                "aws_instance.gpu": [["create"]],
                "aws_iam_role_policy.expiry": [["update"]],
                "aws_scheduler_schedule.expiry": [["update"]],
            }
        )
    else:
        raise ValueError(
            "plan mode must be initial, capacity-retry, expiry-renewal, or instance-recreate"
        )

    if any(
        not isinstance(item.get("change"), dict)
        or item["change"].get("actions") not in allowed_actions.get(item.get("address"), [])
        for item in changes
    ):
        if mode == "initial":
            raise ValueError("initial GPU plan must contain creates only")
        if mode == "expiry-renewal":
            raise ValueError(
                "expiry-renewal may only update project expiry tags and the exact termination time"
            )
        if mode == "instance-recreate":
            raise ValueError(
                "instance-recreate may only create the GPU instance, update expiry tags and the "
                "instance-scoped expiry controls, and leave all other resources unchanged"
            )
        raise ValueError(
            "capacity-retry plan may only create the GPU instance and expiry controls, "
            "update retained-resource expiry tags, replace the project subnet and route "
            "association, and leave all other resources unchanged"
        )

    if mode == "capacity-retry":
        for item in changes:
            address = item["address"]
            if item["change"]["actions"] == ["update"]:
                if not _only_expiry_tag_change(item["change"], expected_expiry):
                    raise ValueError(
                        f"capacity-retry may update only the reviewed expiry tags on {address}"
                    )

    if mode == "expiry-renewal":
        for item in changes:
            address = item["address"]
            before = item["change"].get("before")
            if address in TAGGED_ADDRESSES:
                if not isinstance(before, dict):
                    raise ValueError(f"expiry-renewal is missing the current values for {address}")
                for field in ("tags", "tags_all", "volume_tags"):
                    tags = before.get(field)
                    if tags is not None and (
                        not isinstance(tags, dict) or tags.get("expires_at") != current_expiry
                    ):
                        raise ValueError(
                            f"expiry-renewal found a stale or inconsistent current expiry on {address}"
                        )
            if address == "aws_scheduler_schedule.expiry":
                if (
                    not isinstance(before, dict)
                    or before.get("schedule_expression") != f"at({current_expiry[:19]})"
                ):
                    raise ValueError(
                        "expiry-renewal current Scheduler deadline does not match the reviewed expiry"
                    )
            if item["change"]["actions"] != ["update"]:
                continue
            change = item["change"]
            if address == "aws_scheduler_schedule.expiry":
                if not _only_schedule_expiry_change(change, expected_expiry, current_expiry):
                    raise ValueError(
                        "expiry-renewal may change only the reviewed Scheduler deadline"
                    )
            elif address in TAGGED_ADDRESSES:
                if not _only_expiry_tag_change(change, expected_expiry, current_expiry):
                    raise ValueError(f"expiry-renewal may update only expiry tags on {address}")
            else:
                raise ValueError(f"expiry-renewal cannot update {address}")

    if mode == "instance-recreate":
        for item in changes:
            address = item["address"]
            change = item["change"]
            if change["actions"] == ["update"] and address in TAGGED_ADDRESSES:
                if not _only_expiry_tag_change(change, expected_expiry, current_expiry):
                    raise ValueError(f"instance-recreate may update only expiry tags on {address}")
            elif change["actions"] == ["update"] and address == "aws_scheduler_schedule.expiry":
                if not _only_schedule_retarget(change, expected_expiry, current_expiry):
                    raise ValueError(
                        "instance-recreate may change only the Scheduler deadline and its instance target"
                    )
            elif change["actions"] == ["update"] and address == "aws_iam_role_policy.expiry":
                if not _only_instance_policy_retarget(change):
                    raise ValueError(
                        "instance-recreate may change only the instance-scoped expiry policy"
                    )

    after = {}
    for item in changes:
        resource_after = item["change"].get("after")
        if not isinstance(resource_after, dict):
            raise ValueError("Terraform JSON resource values are missing or invalid")
        after[item["address"]] = resource_after
    instance = after["aws_instance.gpu"]
    if (
        instance.get("instance_type") != "g6.xlarge"
        or instance.get("ami") != expected_ami
        or instance.get("availability_zone") != expected_az
        or instance.get("associate_public_ip_address") is not True
        or instance.get("instance_initiated_shutdown_behavior") != "terminate"
    ):
        raise ValueError("saved plan does not match the reviewed single-L4 instance settings")

    root = _nested(instance, "root_block_device")
    if not (
        100 <= root.get("volume_size", 0) <= 120
        and root.get("volume_type") == "gp3"
        and root.get("encrypted") is True
        and root.get("delete_on_termination") is True
    ):
        raise ValueError("saved plan root volume is outside the encrypted 100-120 GiB gp3 limit")

    vpc = after["aws_vpc.gpu"]
    if (
        vpc.get("cidr_block") != "10.74.0.0/16"
        or vpc.get("enable_dns_support") is not True
        or vpc.get("enable_dns_hostnames") is not True
    ):
        raise ValueError("saved plan VPC does not match the isolated GPU network")
    subnet = after["aws_subnet.gpu"]
    if (
        subnet.get("cidr_block") != "10.74.1.0/24"
        or subnet.get("availability_zone") != expected_az
        or subnet.get("map_public_ip_on_launch") is not True
    ):
        raise ValueError("saved plan subnet does not match the approved public GPU subnet")
    if mode == "capacity-retry":
        subnet_change = next(item for item in changes if item["address"] == "aws_subnet.gpu")[
            "change"
        ]
        old_subnet = subnet_change.get("before")
        if (
            not isinstance(old_subnet, dict)
            or not isinstance(old_subnet.get("availability_zone"), str)
            or not re.fullmatch(r"us-east-1[a-z]", old_subnet["availability_zone"])
            or old_subnet["availability_zone"] == expected_az
        ):
            raise ValueError(
                "capacity-retry must replace the existing subnet from a different us-east-1 zone"
            )
        association_change = next(
            item for item in changes if item["address"] == "aws_route_table_association.gpu"
        )["change"]
        old_association = association_change.get("before")
        if not isinstance(old_association, dict) or old_association.get(
            "subnet_id"
        ) != old_subnet.get("id"):
            raise ValueError(
                "capacity-retry route association must point to the replaced project subnet"
            )
    route_table = after["aws_route_table.gpu"]
    routes = route_table.get("route")
    if (
        not isinstance(routes, list)
        or len(routes) != 1
        or not isinstance(routes[0], dict)
        or routes[0].get("cidr_block") != "0.0.0.0/0"
    ):
        raise ValueError("saved plan route table must contain only the project internet route")
    metadata = _nested(instance, "metadata_options")
    if (
        metadata.get("http_endpoint") != "enabled"
        or metadata.get("http_tokens") != "required"
        or metadata.get("http_put_response_hop_limit") != 1
    ):
        raise ValueError("saved plan must require IMDSv2 and a one-hop metadata response limit")

    attachment = after["aws_iam_role_policy_attachment.ssm_core"]
    if attachment.get("policy_arn") != "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore":
        raise ValueError("saved plan must attach only the documented Systems Manager core policy")

    required_tags = {
        "project": PROJECT,
        "environment": "gpu-ec2",
        "managed_by": "terraform",
        "owner": "bepoadewale",
        "cost_scope": "gpu-ec2",
        "expires_at": expected_expiry,
        "data_class": "synthetic-only",
    }
    resource_tags = {**required_tags, "Name": f"{PROJECT}-gpu-ec2"}
    for address in TAGGED_ADDRESSES:
        if after[address].get("tags") != resource_tags:
            raise ValueError(
                f"saved plan resource {address} does not have the required project tags"
            )
        if (
            mode == "capacity-retry"
            and next(item for item in changes if item["address"] == address)["change"]["actions"]
            == ["update"]
            and after[address].get("tags_all") != resource_tags
        ):
            raise ValueError(
                f"capacity-retry {address}.tags_all must match the required project tags"
            )
    required_tags = resource_tags
    for key in ("tags", "volume_tags"):
        tags = instance.get(key) or {}
        if any(tags.get(name) != value for name, value in required_tags.items()):
            raise ValueError(f"saved plan instance {key} do not include the required project tags")

    security = after["aws_security_group.gpu"]
    if security.get("ingress") not in (None, []):
        raise ValueError("saved plan must not create inbound security-group rules")
    egress = security.get("egress") or []
    ports = {
        rule.get("from_port")
        for rule in egress
        if rule.get("protocol") == "tcp"
        and rule.get("from_port") == rule.get("to_port")
        and rule.get("cidr_blocks") == ["0.0.0.0/0"]
        and not rule.get("ipv6_cidr_blocks")
        and not rule.get("prefix_list_ids")
        and not rule.get("security_groups")
        and not rule.get("self", False)
    }
    if len(egress) != 2 or ports != {80, 443}:
        raise ValueError("saved plan egress must contain only TCP 80 and 443 to IPv4")

    vpc_id_references = {"aws_vpc.gpu.id", "aws_vpc.gpu"}
    network_bindings = (
        ("aws_internet_gateway.gpu", "vpc_id", vpc_id_references),
        ("aws_subnet.gpu", "vpc_id", vpc_id_references),
        ("aws_route_table.gpu", "vpc_id", vpc_id_references),
        ("aws_security_group.gpu", "vpc_id", vpc_id_references),
        (
            "aws_route_table_association.gpu",
            "subnet_id",
            {"aws_subnet.gpu.id", "aws_subnet.gpu"},
        ),
        (
            "aws_route_table_association.gpu",
            "route_table_id",
            {"aws_route_table.gpu.id", "aws_route_table.gpu"},
        ),
        ("aws_instance.gpu", "subnet_id", {"aws_subnet.gpu.id", "aws_subnet.gpu"}),
        (
            "aws_instance.gpu",
            "vpc_security_group_ids",
            {"aws_security_group.gpu.id", "aws_security_group.gpu"},
        ),
    )
    for address, argument, expected_references in network_bindings:
        expression = _resource_expressions(plan, address).get(argument)
        if _references(expression) != expected_references:
            raise ValueError(
                f"saved plan network {address}.{argument} is not bound to the project topology"
            )

    route_expressions = _resource_expressions(plan, "aws_route_table.gpu").get("route")
    if _references(route_expressions) != {
        "aws_internet_gateway.gpu.id",
        "aws_internet_gateway.gpu",
    }:
        raise ValueError("saved plan internet route must use the project internet gateway")

    schedule = after["aws_scheduler_schedule.expiry"]
    expected_schedule = f"at({expected_expiry[:19]})"
    target = _nested(schedule, "target")
    if (
        schedule.get("name") != f"{PROJECT}-gpu-ec2"
        or schedule.get("group_name") != f"{PROJECT}-gpu-ec2"
        or schedule.get("schedule_expression") != expected_schedule
        or schedule.get("schedule_expression_timezone") != "UTC"
        or schedule.get("state") != "ENABLED"
        or _nested(schedule, "flexible_time_window").get("mode") != "OFF"
        or target.get("arn") != "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"
    ):
        raise ValueError(
            "saved plan expiry must use the project schedule group and exact UTC deadline "
            "to invoke EC2 TerminateInstances"
        )

    # The EC2 ID and IAM role ARN are unknown until apply, so Terraform's planned
    # values cannot prove their relationship. Its machine-readable configuration
    # retains expression references; bind both schedule arguments to this exact
    # instance and the project's narrowly scoped expiry role.
    schedule_expressions = _resource_expressions(plan, "aws_scheduler_schedule.expiry")
    target_expressions = schedule_expressions.get("target")
    if not isinstance(target_expressions, list) or len(target_expressions) != 1:
        raise ValueError("saved plan expiry must contain one configured termination target")
    target_expression = target_expressions[0]
    if not isinstance(target_expression, dict):
        raise ValueError("saved plan expiry target configuration is invalid")
    expected_role_references = {"aws_iam_role.expiry.arn", "aws_iam_role.expiry"}
    expected_instance_references = {"aws_instance.gpu.id", "aws_instance.gpu"}
    target_arn_expression = target_expression.get("arn")
    if (
        not isinstance(target_arn_expression, dict)
        or target_arn_expression.get("constant_value")
        != "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"
    ):
        raise ValueError("saved plan expiry target configuration must call EC2 TerminateInstances")
    if _references(target_expression.get("role_arn")) != expected_role_references:
        raise ValueError("saved plan expiry target must use the project-only termination role")
    if _references(target_expression.get("input")) != expected_instance_references:
        raise ValueError("saved plan expiry target must reference only the project GPU instance")

    policy_expressions = _resource_expressions(plan, "aws_iam_role_policy.expiry")
    if _references(policy_expressions.get("role")) != {
        "aws_iam_role.expiry.id",
        "aws_iam_role.expiry",
    }:
        raise ValueError("saved plan expiry policy must attach to the project termination role")
    expected_instance_arn_references = {"aws_instance.gpu.arn", "aws_instance.gpu"}
    if _references(policy_expressions.get("policy")) != expected_instance_arn_references:
        raise ValueError("saved plan expiry policy must reference only the project GPU instance")

    return changes


def main() -> int:
    try:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument(
            "--mode",
            choices=("initial", "capacity-retry", "expiry-renewal", "instance-recreate"),
            default=os.environ.get("GPU_EC2_PLAN_MODE", "initial"),
        )
        args = parser.parse_args()
        expected_ami = os.environ["GPU_EC2_UBUNTU_AMI_ID"]
        expected_az = os.environ["GPU_EC2_AZ"]
        expected_expiry = os.environ["GPU_EC2_EXPIRES_AT"]
        current_expiry = os.environ.get("GPU_EC2_CURRENT_EXPIRY_AT")
        plan = json.load(sys.stdin)
        changes = validate(
            plan,
            expected_ami=expected_ami,
            expected_az=expected_az,
            expected_expiry=expected_expiry,
            current_expiry=current_expiry,
            mode=args.mode,
        )
    except (
        AttributeError,
        IndexError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
        ValueError,
    ) as error:
        print(f"refusing: {error}", file=sys.stderr)
        return 2

    print("GPU plan summary (private plan values omitted)")
    counts = {"create": 0, "update": 0, "delete": 0}
    for item in changes:
        for action in item["change"]["actions"]:
            if action in counts:
                counts[action] += 1
    print(
        f"Actions: {counts['create']} create, {counts['update']} update, {counts['delete']} delete"
    )
    if args.mode == "capacity-retry":
        print(
            "Recovery: only expiry tags on retained resources change; the project subnet "
            "and route association are replaced"
        )
    if args.mode == "instance-recreate":
        print(
            "Recreate: the terminated GPU instance is recreated in the same zone with the reviewed AMI and settings; "
            "retained resources change only expiry tags and the instance-scoped expiry controls; nothing is deleted"
        )
    if args.mode == "expiry-renewal":
        print(
            "Renewal: only project expiry tags and the exact enabled Scheduler termination time may change; no instance replacement"
        )
    print(f"Instance: one g6.xlarge in {expected_az}; Ubuntu AMI matches reviewed input")
    print("Root disk: encrypted gp3, 100-120 GiB, deleted with the instance")
    print("Network: one project subnet and gateway; no inbound rules; outbound TCP 80 and 443 only")
    print("Metadata: IMDSv2 required; expiry: exact UTC deadline invokes EC2 TerminateInstances")
    for address in sorted(EXPECTED_ADDRESSES):
        actions = next(item["change"]["actions"] for item in changes if item["address"] == address)
        if actions != ["no-op"]:
            print(f"- {', '.join(actions)} {address}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
