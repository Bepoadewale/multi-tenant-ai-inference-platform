"""Tests for the private, saved-plan Terraform bootstrap workflow."""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from scripts.gpu_ec2_bootstrap_plan_summary import validate, validate_destroy

REPO_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_ACCOUNT = "123456789012"
RECIPIENT = "billing@example.com"
ADDRESSES = [
    "aws_budgets_budget.monthly_pilot",
    "aws_dynamodb_table.terraform_locks",
    "aws_s3_bucket.terraform_state",
    "aws_s3_bucket_ownership_controls.terraform_state",
    "aws_s3_bucket_public_access_block.terraform_state",
    "aws_s3_bucket_server_side_encryption_configuration.terraform_state",
    "aws_s3_bucket_versioning.terraform_state",
]


def _resource(address: str, after: dict[str, object]) -> dict[str, object]:
    return {
        "address": address,
        "mode": "managed",
        "change": {"actions": ["create"], "after": after},
    }


def _plan(email: str = RECIPIENT) -> dict[str, object]:
    notifications = [
        {
            "notification_type": "ACTUAL",
            "comparison_operator": "GREATER_THAN",
            "threshold_type": "PERCENTAGE",
            "threshold": threshold,
            "subscriber_email_addresses": [email],
        }
        for threshold in (50, 80, 100)
    ]
    after = {
        "aws_budgets_budget.monthly_pilot": {
            "name": "multi-tenant-ai-inference-platform-pilot-monthly-cost",
            "budget_type": "COST",
            "limit_amount": "10",
            "limit_unit": "USD",
            "time_unit": "MONTHLY",
            "notification": notifications,
        },
        "aws_dynamodb_table.terraform_locks": {
            "name": "multi-tenant-ai-inference-platform-pilot-terraform-locks",
            "billing_mode": "PAY_PER_REQUEST",
            "hash_key": "LockID",
        },
        "aws_s3_bucket.terraform_state": {
            "bucket": f"multi-tenant-ai-inference-platform-tfstate-{EXPECTED_ACCOUNT}",
            "force_destroy": False,
            "tags": {"project": "multi-tenant-ai-inference-platform", "environment": "pilot"},
            "tags_all": {
                "project": "multi-tenant-ai-inference-platform",
                "environment": "pilot",
                "managed_by": "terraform",
                "owner": "platform",
                "cost_scope": "pilot",
            },
        },
        "aws_s3_bucket_ownership_controls.terraform_state": {
            "bucket": f"multi-tenant-ai-inference-platform-tfstate-{EXPECTED_ACCOUNT}",
            "rule": [{"object_ownership": "BucketOwnerEnforced"}]
        },
        "aws_s3_bucket_public_access_block.terraform_state": {
            "bucket": f"multi-tenant-ai-inference-platform-tfstate-{EXPECTED_ACCOUNT}",
            "block_public_acls": True,
            "block_public_policy": True,
            "ignore_public_acls": True,
            "restrict_public_buckets": True,
        },
        "aws_s3_bucket_server_side_encryption_configuration.terraform_state": {
            "bucket": f"multi-tenant-ai-inference-platform-tfstate-{EXPECTED_ACCOUNT}",
            "rule": [
                {"apply_server_side_encryption_by_default": [{"sse_algorithm": "AES256"}]}
            ]
        },
        "aws_s3_bucket_versioning.terraform_state": {
            "bucket": f"multi-tenant-ai-inference-platform-tfstate-{EXPECTED_ACCOUNT}",
            "versioning_configuration": [{"status": "Enabled"}]
        },
    }
    return {"resource_changes": [_resource(address, after[address]) for address in ADDRESSES]}


def _write_executable(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")
    path.chmod(0o755)


def _fake_tools(tmp_path: Path) -> tuple[Path, Path, Path]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    aws_log = tmp_path / "aws.log"
    terraform_log = tmp_path / "terraform.log"
    _write_executable(
        bin_dir / "aws",
        "#!/usr/bin/env python3\n"
        "import os, pathlib, sys\n"
        f"pathlib.Path({str(aws_log)!r}).open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "args=sys.argv[1:]\n"
        f"if args[:2] == ['sts','get-caller-identity']: print(os.getenv('FAKE_ACCOUNT',{EXPECTED_ACCOUNT!r}))\n"
        "elif args[:2] == ['s3api','list-buckets']: print(os.getenv('FAKE_BUCKET_COUNT','0'))\n"
        "elif args[:2] == ['s3api','get-bucket-encryption']: print('AES256' if os.getenv('FAKE_BACKEND_READY') == '1' else 'None')\n"
        "elif args[:2] == ['s3api','get-bucket-versioning']: print('Enabled' if os.getenv('FAKE_BACKEND_READY') == '1' else 'None')\n"
        "elif args[:2] == ['dynamodb','describe-table'] and os.getenv('FAKE_BACKEND_READY') == '1': print('ACTIVE')\n"
        "elif args[:2] == ['dynamodb','describe-table']: print('ResourceNotFoundException',file=sys.stderr); sys.exit(1)\n"
        "elif args[:2] == ['budgets','describe-budgets']: print('0')\n"
        "else: print('None')\n",
    )
    _write_executable(
        bin_dir / "terraform",
        "#!/usr/bin/env python3\n"
        "import json, os, pathlib, sys\n"
        f"pathlib.Path({str(terraform_log)!r}).open('a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "args=sys.argv[1:]\n"
        "if 'plan' in args:\n"
        "  out=next(v.split('=',1)[1] for v in args if v.startswith('-out='))\n"
        "  pathlib.Path(out).write_bytes(b'private fake plan')\n"
        "elif 'show' in args and '-json' in args: print(os.environ['FAKE_PLAN_JSON'])\n"
        "elif args[-2:] == ['state','list']:\n"
        f"  print('\\n'.join(['data.aws_caller_identity.current', *{ADDRESSES!r}]))\n"
        "elif 'apply' in args:\n"
        "  pathlib.Path(os.environ['FAKE_STATE_PATH']).write_text('fake state')\n",
    )
    return bin_dir, aws_log, terraform_log


def _env(tmp_path: Path, bin_dir: Path, email: str = RECIPIENT) -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{bin_dir}{os.pathsep}{env['PATH']}"
    env["EXPECTED_AWS_ACCOUNT_ID"] = EXPECTED_ACCOUNT
    env["GPU_EC2_BOOTSTRAP_BUDGET_EMAIL"] = email
    env["GPU_EC2_BOOTSTRAP_RUN_ID"] = "20261128T120000Z"
    env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"] = str(tmp_path / "private")
    env["FAKE_PLAN_JSON"] = json.dumps(_plan(email))
    env["FAKE_STATE_PATH"] = str(tmp_path / "private" / "gpu-ec2-bootstrap-20261128T120000Z" / "terraform.tfstate")
    return env


def test_bootstrap_plan_and_apply_keep_recipient_private(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)

    planned = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-plan.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert planned.returncode == 0, planned.stderr
    assert "7 create, 0 update, 0 delete" in planned.stdout
    assert "recipient hidden" in planned.stdout
    assert RECIPIENT not in planned.stdout + planned.stderr
    workspace = Path(env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"]) / "gpu-ec2-bootstrap-20261128T120000Z"
    local_backend = (workspace / "versions.tf").read_text(encoding="utf-8")
    assert 'backend "local" { path = "terraform.tfstate" }' in local_backend
    assert (workspace / "versions.tf.s3").read_text(encoding="utf-8").find('backend "s3" {}') >= 0
    assert "-backend=false" not in terraform_log.read_text(encoding="utf-8")
    digest = re.search(r"Plan SHA-256: ([0-9a-f]{64})", planned.stdout)
    assert digest

    env["GPU_EC2_BOOTSTRAP_CONFIRM"] = "apply"
    env["GPU_EC2_BOOTSTRAP_PLAN_SHA256"] = digest.group(1)
    applied = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-apply.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert applied.returncode == 0, applied.stderr
    assert "local state remains private" in applied.stdout
    assert RECIPIENT not in applied.stdout + applied.stderr
    assert "apply" in terraform_log.read_text(encoding="utf-8")
    assert "recipient" not in aws_log.read_text(encoding="utf-8").lower()


def test_bootstrap_plan_rejects_placeholder_before_aws_or_terraform(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir, "operator@example.invalid")

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-plan.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "usable email address" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_apply_requires_confirmation_before_aws_or_terraform(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-apply.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "refusing apply" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_apply_rejects_dry_run_argument_before_aws_or_terraform(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)
    env["GPU_EC2_BOOTSTRAP_CONFIRM"] = "apply"

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-apply.sh"), "--dry-run"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "accepts no positional arguments" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_apply_rejects_a_wrong_digest_before_aws(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)
    workspace = Path(env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"]) / "gpu-ec2-bootstrap-20261128T120000Z"
    workspace.mkdir(parents=True)
    plan_file = Path(env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"]) / "gpu-ec2-bootstrap-20261128T120000Z.tfplan"
    plan_file.parent.mkdir(parents=True, exist_ok=True)
    plan_file.write_bytes(b"a different plan")
    env["GPU_EC2_BOOTSTRAP_CONFIRM"] = "apply"
    env["GPU_EC2_BOOTSTRAP_PLAN_SHA256"] = "0" * 64

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-apply.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "SHA-256 does not match" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_plan_refuses_existing_bucket_before_terraform(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)
    env["FAKE_BUCKET_COUNT"] = "1"

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-plan.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "bucket already exists" in result.stderr
    assert not terraform_log.exists()
    assert "s3api list-buckets" in aws_log.read_text(encoding="utf-8")


def test_bootstrap_plan_summary_rejects_unexpected_actions_and_resources() -> None:
    extra = _plan()
    extra["resource_changes"].append(_resource("aws_instance.unexpected", {}))
    with pytest.raises(ValueError, match="exactly the seven"):
        validate(extra, EXPECTED_ACCOUNT)

    changed = _plan()
    changed["resource_changes"][0]["change"]["actions"] = ["update"]
    with pytest.raises(ValueError, match="creates only"):
        validate(changed, EXPECTED_ACCOUNT)


@pytest.mark.parametrize(
    ("resource_address", "field", "value", "message"),
    [
        ("aws_budgets_budget.monthly_pilot", "limit_amount", "50.01", "at most USD 50"),
        ("aws_budgets_budget.monthly_pilot", "limit_amount", "0", "greater than zero"),
        ("aws_dynamodb_table.terraform_locks", "billing_mode", "PROVISIONED", "lock table name or low-cost"),
        ("aws_s3_bucket_public_access_block.terraform_state", "block_public_policy", False, "block all public access"),
        ("aws_s3_bucket_ownership_controls.terraform_state", "rule", [{"object_ownership": "ObjectWriter"}], "bucket-owner ownership"),
        ("aws_s3_bucket_versioning.terraform_state", "versioning_configuration", [{"status": "Suspended"}], "versioning must be enabled"),
        (
            "aws_s3_bucket_server_side_encryption_configuration.terraform_state",
            "rule",
            [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms"}]}],
            "server-side encryption",
        ),
    ],
)
def test_bootstrap_plan_summary_rejects_unsafe_resource_settings(
    resource_address: str, field: str, value: object, message: str
) -> None:
    plan = _plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == resource_address)
    resource["change"]["after"][field] = value

    with pytest.raises(ValueError, match=message):
        validate(plan, EXPECTED_ACCOUNT)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda notification: notification.update(threshold=50.5), "exact 50, 80, and 100"),
        (lambda notification: notification.update(threshold="50"), "exact 50, 80, and 100"),
        (lambda notification: notification.update(threshold=True), "exact 50, 80, and 100"),
        (lambda notification: notification.update(notification_type="FORECASTED"), "actual-cost"),
        (lambda notification: notification.update(subscriber_email_addresses=[]), "exactly one email"),
        (lambda notification: notification.update(subscriber_email_addresses=["bad-address"]), "recipient is invalid"),
    ],
)
def test_bootstrap_plan_summary_rejects_unsafe_budget_alerts(change, message: str) -> None:
    plan = _plan()
    budget = next(
        item["change"]["after"]
        for item in plan["resource_changes"]
        if item["address"] == "aws_budgets_budget.monthly_pilot"
    )
    change(budget["notification"][0])

    with pytest.raises(ValueError, match=message):
        validate(plan, EXPECTED_ACCOUNT)


def _destroy_plan() -> dict[str, object]:
    plan = _plan()
    for item in plan["resource_changes"]:
        item["change"] = {
            "actions": ["delete"],
            "before": item["change"]["after"],
            "after": None,
        }
    return plan


def test_bootstrap_destroy_summary_accepts_exact_project_resources() -> None:
    assert len(validate_destroy(_destroy_plan(), EXPECTED_ACCOUNT)) == 7


def test_bootstrap_destroy_summary_rejects_create_or_replacement() -> None:
    plan = _destroy_plan()
    plan["resource_changes"][0]["change"]["actions"] = ["delete", "create"]

    with pytest.raises(ValueError, match="deletes only"):
        validate_destroy(plan, EXPECTED_ACCOUNT)


def test_bootstrap_destroy_summary_rejects_another_state_bucket() -> None:
    plan = _destroy_plan()
    bucket = next(
        item["change"]["before"]
        for item in plan["resource_changes"]
        if item["address"] == "aws_s3_bucket.terraform_state"
    )
    bucket["bucket"] = "shared-bucket"

    with pytest.raises(ValueError, match="state bucket identity"):
        validate_destroy(plan, EXPECTED_ACCOUNT)


@pytest.mark.parametrize(
    ("address", "field", "value", "message"),
    [
        ("aws_dynamodb_table.terraform_locks", "name", "shared-lock-table", "lock-table name"),
        ("aws_budgets_budget.monthly_pilot", "name", "shared-budget", "Budget name"),
        (
            "aws_s3_bucket_versioning.terraform_state",
            "bucket",
            "unrelated-bucket",
            "control for another bucket",
        ),
    ],
)
def test_bootstrap_destroy_summary_rejects_unrelated_resources(
    address: str, field: str, value: str, message: str
) -> None:
    plan = _destroy_plan()
    resource = next(item for item in plan["resource_changes"] if item["address"] == address)
    resource["change"]["before"][field] = value

    with pytest.raises(ValueError, match=message):
        validate_destroy(plan, EXPECTED_ACCOUNT)


def test_bootstrap_destroy_requires_confirmation_before_cloud_tools(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-destroy-apply.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "after reviewing the exact plan" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_destroy_rejects_wrong_digest_before_cloud_tools(tmp_path: Path) -> None:
    bin_dir, aws_log, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)
    workspace = Path(env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"]) / "gpu-ec2-bootstrap-20261128T120000Z"
    workspace.mkdir(parents=True)
    plan_file = workspace / "bootstrap-destroy.tfplan"
    plan_file.write_bytes(b"reviewed fake destroy plan")
    env["GPU_EC2_BOOTSTRAP_CONFIRM"] = "destroy"
    env["GPU_EC2_BOOTSTRAP_DESTROY_PLAN_SHA256"] = "0" * 64

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-destroy-apply.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert "SHA-256 does not match" in result.stderr
    assert not aws_log.exists()
    assert not terraform_log.exists()


def test_bootstrap_plan_summary_requires_provider_inherited_bucket_tags() -> None:
    plan = _plan()
    bucket = next(
        item["change"]["after"]
        for item in plan["resource_changes"]
        if item["address"] == "aws_s3_bucket.terraform_state"
    )
    bucket["tags_all"]["project"] = "wrong-project"

    with pytest.raises(ValueError, match="required project tags"):
        validate(plan, EXPECTED_ACCOUNT)


def test_bootstrap_migration_restores_s3_backend_configuration(tmp_path: Path) -> None:
    bin_dir, _, terraform_log = _fake_tools(tmp_path)
    env = _env(tmp_path, bin_dir)
    env["GPU_EC2_BOOTSTRAP_CONFIRM"] = "migrate"
    env["FAKE_BACKEND_READY"] = "1"
    workspace = Path(env["GPU_EC2_BOOTSTRAP_ARTIFACT_DIR"]) / "gpu-ec2-bootstrap-20261128T120000Z"
    workspace.mkdir(parents=True)
    (workspace / "versions.tf").write_text(
        'terraform { backend "local" { path = "terraform.tfstate" } }\n',
        encoding="utf-8",
    )
    (workspace / "versions.tf.s3").write_text(
        'terraform { backend "s3" {} }\n', encoding="utf-8"
    )

    result = subprocess.run(
        [str(REPO_ROOT / "scripts/gpu-ec2-bootstrap-migrate.sh")],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert 'backend "s3" {}' in (workspace / "versions.tf").read_text(encoding="utf-8")
    assert "init -migrate-state" in terraform_log.read_text(encoding="utf-8")
