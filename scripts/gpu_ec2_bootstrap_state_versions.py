"""Validate and build a delete request for this project's Terraform state versions."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

MAX_VERSIONS = 1000


def inventory(payload: dict[str, Any], allowed_keys: set[str]) -> list[dict[str, str]]:
    if payload.get("IsTruncated") is True:
        raise ValueError("S3 version inventory is truncated")

    objects: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for field in ("Versions", "DeleteMarkers"):
        entries = payload.get(field, [])
        if not isinstance(entries, list):
            raise ValueError("S3 version inventory has an invalid entry list")
        for item in entries:
            if not isinstance(item, dict):
                raise ValueError("S3 version inventory contains an invalid entry")
            key = item.get("Key")
            version_id = item.get("VersionId")
            if not isinstance(key, str) or key not in allowed_keys:
                raise ValueError("state bucket contains an unexpected object key")
            if not isinstance(version_id, str) or not version_id:
                raise ValueError("state bucket version is missing its version ID")
            entry = (key, version_id)
            if entry in seen:
                raise ValueError("S3 version inventory contains a duplicate version")
            seen.add(entry)
            objects.append({"Key": key, "VersionId": version_id})

    if len(objects) > MAX_VERSIONS:
        raise ValueError("state bucket has more than 1000 versions; inspect manually")
    return objects


def assert_no_active_lock_files(payload: dict[str, Any], allowed_keys: set[str]) -> None:
    lock_keys = {key for key in allowed_keys if key.endswith(".tflock")}
    latest_by_key: dict[str, int] = {}
    for field in ("Versions", "DeleteMarkers"):
        for item in payload.get(field, []):
            if item.get("Key") not in lock_keys:
                continue
            is_latest = item.get("IsLatest")
            if not isinstance(is_latest, bool):
                raise ValueError("S3 lock-file inventory is missing IsLatest")
            if is_latest:
                latest_by_key[item["Key"]] = latest_by_key.get(item["Key"], 0) + 1
                if field == "Versions":
                    raise ValueError("an active Terraform S3 lock file remains")
    if any(count != 1 for count in latest_by_key.values()):
        raise ValueError("S3 lock-file inventory has an invalid latest-object state")


def current_state_object(
    payload: dict[str, Any], allowed_keys: set[str], state_key: str
) -> str:
    if state_key not in allowed_keys or state_key.endswith(".tflock"):
        raise ValueError("state-key check is outside the Terraform state allowlist")
    inventory(payload, allowed_keys)
    entries = [
        (field, item)
        for field in ("Versions", "DeleteMarkers")
        for item in payload.get(field, [])
        if item.get("Key") == state_key
    ]
    if any(not isinstance(item.get("IsLatest"), bool) for _, item in entries):
        raise ValueError("S3 state-key inventory is missing IsLatest")
    latest = [(field, item) for field, item in entries if item["IsLatest"]]
    if len(latest) > 1:
        raise ValueError("state-key inventory has more than one latest object")
    if not latest:
        return "absent"
    return "version" if latest[0][0] == "Versions" else "deleted"


def validate_empty_terraform_state(payload: dict[str, Any]) -> None:
    resources = payload.get("resources")
    if not isinstance(resources, list):
        raise ValueError("current Terraform state has no valid resources list")
    if any(not isinstance(item, dict) for item in resources):
        raise ValueError("current Terraform state contains a malformed resource record")
    if any(item.get("mode", "managed") == "managed" for item in resources):
        raise ValueError("GPU Terraform state still tracks managed resources")


def validate_lock_table(payload: dict[str, Any], bucket: str) -> None:
    if payload.get("LastEvaluatedKey"):
        raise ValueError("lock-table inventory is paginated; inspect it before teardown")
    items = payload.get("Items")
    if not isinstance(items, list) or payload.get("Count") != len(items):
        raise ValueError("lock-table inventory is incomplete or malformed")
    expected_ids = {
        f"{bucket}/bootstrap/us-east-1/terraform.tfstate-md5",
        f"{bucket}/gpu-ec2/us-east-1/terraform.tfstate-md5",
    }
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("lock-table inventory contains a malformed item")
        lock_value = item.get("LockID")
        digest_value = item.get("Digest")
        if not isinstance(lock_value, dict) or not isinstance(digest_value, dict):
            raise ValueError("lock-table item is missing its checksum fields")
        lock_id = lock_value.get("S")
        digest = digest_value.get("S")
        if lock_id not in expected_ids:
            raise ValueError("lock table contains an active or unexpected Terraform lock")
        if lock_id in seen:
            raise ValueError("lock table contains a duplicate state checksum")
        if not isinstance(digest, str) or len(digest) != 32 or any(
            character not in "0123456789abcdef" for character in digest
        ):
            raise ValueError("Terraform state checksum record is malformed")
        seen.add(lock_id)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allowed-key", action="append", required=True)
    parser.add_argument("--delete-payload", action="store_true")
    parser.add_argument("--assert-no-active-lock-files", action="store_true")
    parser.add_argument("--current-state-key")
    parser.add_argument("--verify-empty-state", action="store_true")
    parser.add_argument("--lock-table-bucket")
    parser.add_argument("--verify-empty", action="store_true")
    parser.add_argument("--verify-delete-result", action="store_true")
    parser.add_argument("--expected-delete-payload")
    args = parser.parse_args()

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("S3 response is not a JSON object")
        allowed_keys = set(args.allowed_key)
        objects = inventory(payload, allowed_keys)
        if args.verify_delete_result:
            errors = payload.get("Errors", [])
            if not isinstance(errors, list) or errors:
                raise ValueError("S3 reported one or more object-version deletion errors")
            if objects:
                raise ValueError("delete response unexpectedly contains object versions")
            if args.expected_delete_payload:
                expected_payload = json.loads(
                    open(args.expected_delete_payload, encoding="utf-8").read()
                )
                expected = {
                    (item["Key"], item["VersionId"])
                    for item in expected_payload.get("Objects", [])
                }
                deleted = payload.get("Deleted", [])
                if not isinstance(deleted, list):
                    raise ValueError("S3 delete response has an invalid Deleted list")
                actual = {
                    (item.get("Key"), item.get("VersionId"))
                    for item in deleted
                    if isinstance(item, dict)
                }
                if actual != expected or len(deleted) != len(expected):
                    raise ValueError("S3 did not confirm deletion of every requested version")
            print("S3 object-version deletion returned no errors")
        elif args.assert_no_active_lock_files:
            assert_no_active_lock_files(payload, allowed_keys)
            print("No active Terraform S3 lock files remain")
        elif args.current_state_key:
            print(current_state_object(payload, allowed_keys, args.current_state_key))
        elif args.verify_empty_state:
            validate_empty_terraform_state(payload)
            print("Current Terraform state contains no managed resources")
        elif args.lock_table_bucket:
            validate_lock_table(payload, args.lock_table_bucket)
            print("Only known Terraform state checksums remain; no active locks were found")
        elif args.verify_empty:
            if objects:
                raise ValueError("project state bucket still contains object versions")
            print("No versions or delete markers remain for the reviewed state keys")
        elif args.delete_payload:
            print(json.dumps({"Objects": objects, "Quiet": False}, separators=(",", ":")))
        else:
            print(len(objects))
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"refusing: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
