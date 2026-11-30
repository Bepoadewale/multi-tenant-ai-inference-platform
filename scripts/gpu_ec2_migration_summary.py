"""Reject GPU AZ migrations outside the small reviewed replacement scope."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.gpu_ec2_plan_summary import (  # noqa: E402
    EXPECTED_ADDRESSES,
    _nested,
    _references,
    _resource_expressions,
)

PROJECT = "multi-tenant-ai-inference-platform"
REPLACEMENTS = {
    "aws_instance.gpu",
    "aws_subnet.gpu",
    "aws_route_table_association.gpu",
}
UPDATES = {"aws_iam_role_policy.expiry", "aws_scheduler_schedule.expiry"}


def validate(
    plan: dict[str, Any],
    *,
    expected_ami: str,
    source_az: str,
    target_az: str,
    expiry: str,
    source_instance_id: str,
) -> list[dict[str, Any]]:
    if not re.fullmatch(r"us-east-1[a-z]", source_az) or not re.fullmatch(
        r"us-east-1[a-z]", target_az
    ) or source_az == target_az:
        raise ValueError("migration must move between two different us-east-1 zones")
    if not re.fullmatch(r"i-[0-9a-f]{8,17}", source_instance_id):
        raise ValueError("migration source instance ID is invalid")
    if not isinstance(plan, dict):
        raise ValueError("Terraform JSON must be an object")
    raw = plan.get("resource_changes")
    if not isinstance(raw, list):
        raise ValueError("Terraform JSON must contain resource_changes")
    managed = [item for item in raw if isinstance(item, dict) and item.get("mode", "managed") == "managed"]
    addresses = {item.get("address") for item in managed}
    if addresses != EXPECTED_ADDRESSES or len(managed) != len(EXPECTED_ADDRESSES):
        raise ValueError("migration plan must contain exactly the 14 project GPU resources")

    changed: list[dict[str, Any]] = []
    by_address: dict[str, dict[str, Any]] = {}
    for item in managed:
        change = item.get("change")
        if not isinstance(change, dict):
            raise ValueError("migration plan resource change is malformed")
        actions = change.get("actions")
        if actions == ["no-op"]:
            continue
        address = item.get("address")
        if address not in REPLACEMENTS | UPDATES:
            raise ValueError(f"migration plan changes an unexpected resource: {address}")
        by_address[address] = item
        changed.append(item)

    if set(by_address) != REPLACEMENTS | UPDATES or len(changed) != len(REPLACEMENTS | UPDATES):
        raise ValueError("migration must replace only instance, subnet, route association and update its expiry target")
    for address in REPLACEMENTS:
        actions = by_address[address]["change"].get("actions")
        if actions not in (["delete", "create"], ["create", "delete"]):
            raise ValueError(f"{address} must be replaced exactly once")
    for address in UPDATES:
        if by_address[address]["change"].get("actions") != ["update"]:
            raise ValueError(f"{address} may only be updated in place")

    instance_change = by_address["aws_instance.gpu"]["change"]
    before = instance_change.get("before") or {}
    after = instance_change.get("after") or {}
    before_tags = before.get("tags") or {}
    if (
        before.get("id") != source_instance_id
        or before.get("availability_zone") != source_az
        or before.get("instance_type") != "g6.xlarge"
        or before_tags.get("project") != PROJECT
        or before_tags.get("environment") != "gpu-ec2"
        or before_tags.get("expires_at") != expiry
        or after.get("availability_zone") != target_az
        or after.get("instance_type") != "g6.xlarge"
        or after.get("ami") != expected_ami
        or after.get("instance_initiated_shutdown_behavior") != "terminate"
    ):
        raise ValueError("replacement instance must preserve the approved single-L4 settings and move only to the reviewed AZ")
    metadata = _nested(after, "metadata_options")
    root = _nested(after, "root_block_device")
    if (
        metadata.get("http_tokens") != "required"
        or metadata.get("http_endpoint") != "enabled"
        or metadata.get("http_put_response_hop_limit") != 1
        or root.get("encrypted") is not True
        or root.get("volume_type") != "gp3"
        or root.get("delete_on_termination") is not True
        or not 100 <= root.get("volume_size", 0) <= 120
    ):
        raise ValueError("replacement instance must preserve IMDSv2 and encrypted disposable gp3 storage")
    expected_timer = f"OnCalendar={expiry[:10]} {expiry[11:19]} UTC"
    if not isinstance(after.get("user_data"), str) or expected_timer not in after["user_data"]:
        raise ValueError("replacement guest timer must render the exact 24-hour UTC expiry")
    expected_tags = {
        "project": PROJECT,
        "environment": "gpu-ec2",
        "managed_by": "terraform",
        "owner": "bepoadewale",
        "cost_scope": "gpu-ec2",
        "expires_at": expiry,
        "data_class": "synthetic-only",
    }
    for key in ("tags", "volume_tags"):
        tags = after.get(key) or {}
        if any(tags.get(tag) != value for tag, value in expected_tags.items()):
            raise ValueError("replacement instance and disk must keep all reviewed project ownership and expiry tags")

    subnet_change = by_address["aws_subnet.gpu"]["change"]
    subnet_before = subnet_change.get("before") or {}
    subnet_after = subnet_change.get("after") or {}
    if (
        subnet_before.get("availability_zone") != source_az
        or subnet_after.get("availability_zone") != target_az
        or subnet_before.get("cidr_block") != "10.74.1.0/24"
        or subnet_after.get("cidr_block") != "10.74.1.0/24"
        or subnet_after.get("map_public_ip_on_launch") is not True
        or (subnet_after.get("tags") or {}).get("expires_at") != expiry
    ):
        raise ValueError("replacement subnet must preserve its private project CIDR, AZ-specific scope, and expiry tag")

    schedule = by_address["aws_scheduler_schedule.expiry"]["change"].get("after") or {}
    schedule_target = _nested(schedule, "target")
    flexible_window = _nested(schedule, "flexible_time_window")
    if (
        schedule.get("schedule_expression") != f"at({expiry[:19]})"
        or schedule.get("schedule_expression_timezone") != "UTC"
        or schedule.get("state") != "ENABLED"
        or flexible_window.get("mode") != "OFF"
        or schedule_target.get("arn") != "arn:aws:scheduler:::aws-sdk:ec2:terminateInstances"
    ):
        raise ValueError("migration must preserve the exact enabled UTC termination deadline")
    schedule_expressions = _resource_expressions(plan, "aws_scheduler_schedule.expiry")
    targets = schedule_expressions.get("target")
    if not isinstance(targets, list) or len(targets) != 1 or not isinstance(targets[0], dict):
        raise ValueError("migration expiry must have one termination target")
    configured_target = targets[0]
    if (
        _references(configured_target.get("input"))
        != {"aws_instance.gpu.id", "aws_instance.gpu"}
        or _references(configured_target.get("role_arn"))
        != {"aws_iam_role.expiry.arn", "aws_iam_role.expiry"}
    ):
        raise ValueError("migration expiry target must reference only the replacement instance and scoped role")
    policy_expressions = _resource_expressions(plan, "aws_iam_role_policy.expiry")
    if (
        _references(policy_expressions.get("role"))
        != {"aws_iam_role.expiry.id", "aws_iam_role.expiry"}
        or _references(policy_expressions.get("policy"))
        != {"aws_instance.gpu.arn", "aws_instance.gpu"}
    ):
        raise ValueError("migration expiry policy must allow termination of only the replacement instance")
    expected_references = (
        ("aws_subnet.gpu", "vpc_id", {"aws_vpc.gpu.id", "aws_vpc.gpu"}),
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
    for address, argument, references in expected_references:
        if _references(_resource_expressions(plan, address).get(argument)) != references:
            raise ValueError("migration must keep the replacement bound to the isolated project network")
    return changed


def main() -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ami", required=True)
    parser.add_argument("--source-az", required=True)
    parser.add_argument("--target-az", required=True)
    parser.add_argument("--expiry", required=True)
    parser.add_argument("--source-instance-id", required=True)
    args = parser.parse_args()
    try:
        plan = json.load(sys.stdin)
        validate(
            plan,
            expected_ami=args.ami,
            source_az=args.source_az,
            target_az=args.target_az,
            expiry=args.expiry,
            source_instance_id=args.source_instance_id,
        )
    except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        print(f"refusing: {error}", file=sys.stderr)
        return 2
    print("GPU AZ migration plan summary (private values omitted)")
    print("Actions: 3 replacements, 2 in-place expiry updates; no other resource changes")
    print(f"Instance: one g6.xlarge moves from {args.source_az} to {args.target_az}")
    print("Security: existing network and IAM boundary remains unchanged; IMDSv2 required")
    print(f"Expiry: exact enabled UTC termination remains {args.expiry}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
