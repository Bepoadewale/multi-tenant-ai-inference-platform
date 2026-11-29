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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--allowed-key", action="append", required=True)
    parser.add_argument("--delete-payload", action="store_true")
    parser.add_argument("--assert-key-empty")
    parser.add_argument("--verify-empty", action="store_true")
    parser.add_argument("--verify-delete-result", action="store_true")
    parser.add_argument("--expected-delete-payload")
    args = parser.parse_args()

    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            raise ValueError("S3 response is not a JSON object")
        objects = inventory(payload, set(args.allowed_key))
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
        elif args.assert_key_empty:
            if args.assert_key_empty not in args.allowed_key:
                raise ValueError("requested empty-key check is not in the allowlist")
            if any(item["Key"] == args.assert_key_empty for item in objects):
                raise ValueError("GPU Terraform state key still contains object versions")
            print("No versions or delete markers remain for the requested state key")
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
