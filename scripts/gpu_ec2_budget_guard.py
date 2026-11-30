"""Verify the live project Budget without printing its email subscribers."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation
from typing import Any


def validate_budget(
    budgets_response: dict[str, Any],
    notifications_response: dict[str, Any],
    subscribers_responses: list[dict[str, Any]],
    *,
    expected_name: str,
    max_usd: Decimal = Decimal("25"),
) -> None:
    """Check the budget, its three actual-cost alerts, and one private email per alert."""
    budgets = [
        item
        for item in budgets_response.get("Budgets", [])
        if item.get("BudgetName") == expected_name
    ]
    if len(budgets) != 1:
        raise ValueError("expected exactly one project cost Budget")
    budget = budgets[0]
    if budget.get("BudgetType") != "COST" or budget.get("TimeUnit") != "MONTHLY":
        raise ValueError("project Budget must track monthly cost")
    if (
        budget.get("CostFilters")
        or budget.get("FilterExpression")
        or budget.get("FilterParameters")
        or budget.get("BillingViewArn")
    ):
        raise ValueError("project Budget must not filter out EC2 or other project charges")
    limit = budget.get("BudgetLimit") or {}
    if limit.get("Unit") != "USD":
        raise ValueError("project Budget must use USD")
    try:
        amount = Decimal(str(limit["Amount"]))
    except (KeyError, InvalidOperation, TypeError) as exc:
        raise ValueError("project Budget amount is missing or invalid") from exc
    if not amount.is_finite() or amount <= 0 or amount > max_usd:
        raise ValueError("project Budget amount must be greater than zero and at most USD 25")

    notifications = notifications_response.get("Notifications", [])
    if len(notifications) != 3 or len(subscribers_responses) != 3:
        raise ValueError("project Budget must have three alerts and three subscriber responses")
    thresholds: set[int] = set()
    for notification in notifications:
        threshold = notification.get("Threshold")
        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or threshold not in (50, 80, 100)
            or notification.get("NotificationType") != "ACTUAL"
            or notification.get("ComparisonOperator") != "GREATER_THAN"
            # The AWS DescribeNotificationsForBudget response omits ThresholdType
            # for the existing notification even though Terraform state confirms
            # PERCENTAGE. The AWS API model describes Notification.Threshold as
            # always a percentage; accept an omitted type for this legacy response
            # while still rejecting an explicit ABSOLUTE_VALUE setting.
            or notification.get("ThresholdType") not in (None, "PERCENTAGE")
        ):
            raise ValueError("project Budget alerts must be actual-cost percentage alerts at 50, 80, and 100")
        thresholds.add(int(threshold))
    if thresholds != {50, 80, 100}:
        raise ValueError("project Budget alerts must contain exactly 50, 80, and 100 percent thresholds")

    for response in subscribers_responses:
        subscribers = response.get("Subscribers", [])
        if len(subscribers) != 1:
            raise ValueError("each project Budget alert must have exactly one subscriber")
        subscriber = subscribers[0]
        address = subscriber.get("Address")
        if (
            subscriber.get("SubscriptionType") != "EMAIL"
            or not isinstance(address, str)
            or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", address)
            or address.lower().endswith(".invalid")
        ):
            raise ValueError("each project Budget alert must have a valid email subscriber")


def _aws_json(arguments: list[str]) -> dict[str, Any]:
    try:
        result = subprocess.run(
            ["aws", *arguments], check=True, capture_output=True, text=True
        )
        payload = json.loads(result.stdout)
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as exc:
        # AWS errors can echo service data. Keep the preflight message generic and private.
        raise ValueError("could not read the live project Budget guardrails") from exc
    if not isinstance(payload, dict):
        raise ValueError("AWS returned an invalid project Budget response")
    return payload


def verify_live_budget(account_id: str, region: str, budget_name: str) -> None:
    common = ["--account-id", account_id, "--region", region]
    budgets = _aws_json(["budgets", "describe-budgets", *common, "--output", "json"])
    notifications = _aws_json(
        [
            "budgets",
            "describe-notifications-for-budget",
            *common,
            "--budget-name",
            budget_name,
            "--output",
            "json",
        ]
    )
    notification_items = notifications.get("Notifications", [])
    subscribers = []
    for notification in notification_items:
        # Notification fields contain no subscriber address, so they are safe CLI args.
        request = {
            key: notification[key]
            for key in ("NotificationType", "ComparisonOperator", "Threshold", "ThresholdType")
            if key in notification
        }
        subscribers.append(
            _aws_json(
                [
                    "budgets",
                    "describe-subscribers-for-notification",
                    *common,
                    "--budget-name",
                    budget_name,
                    "--notification",
                    json.dumps(request, separators=(",", ":")),
                    "--output",
                    "json",
                ]
            )
        )
    validate_budget(
        budgets,
        notifications,
        subscribers,
        expected_name=budget_name,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--budget-name", required=True)
    args = parser.parse_args()
    try:
        verify_live_budget(args.account_id, args.region, args.budget_name)
    except ValueError as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return 1
    print("Verified monthly USD project Budget and three actual-cost email alerts; addresses hidden.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
