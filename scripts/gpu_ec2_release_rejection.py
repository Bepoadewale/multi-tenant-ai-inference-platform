#!/usr/bin/env python3
"""Ask the live release API to reject a distinct, failed GPU evaluation."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPOSITORY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY))

from evaluations.gpu_llm.release_control import (  # noqa: E402
    ReleaseManifest,
    digest_json,
    verify_manifest,
)
from scripts.gpu_ec2_host_guard import verify_host  # noqa: E402

DEFAULT_STATE_FILE = REPOSITORY / ".local/gpu-release/active-release.json"
DEFAULT_TOKEN_FILE = REPOSITORY / ".local/identity/tokens.json"
DEFAULT_MLFLOW_URL = "http://127.0.0.1:15011"
DEFAULT_API_URL = "http://127.0.0.1:8081/gpu-release/v1/plans"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, new_url):
        return None


OPENER = build_opener(NoRedirect())


def _items_by_key(items: list[dict]) -> dict[str, object]:
    return {str(item["key"]): item.get("value") for item in items}


def validate_failed_candidate(
    report: dict,
    active_record: dict,
    run: dict,
    *,
    run_id: str,
) -> tuple[dict, dict]:
    """Bind a real failed MLflow run to a distinct candidate and active champion."""
    try:
        champion = ReleaseManifest(**active_record["manifest"])
        verify_manifest(champion)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("active champion manifest is missing or invalid") from error
    if active_record.get("manifest_sha256") != champion.sha256:
        raise ValueError("active champion manifest digest is invalid")
    if champion.deployment_alias != "champion":
        raise ValueError("active release state is not a champion")

    if report.get("automatic_gate") != "fail" or report.get("failed_count", 0) < 1:
        raise ValueError("candidate report does not contain a deterministic failure")
    candidate_id = report.get("model_id")
    revision = report.get("model_revision")
    provenance = report.get("provenance", {})
    if not candidate_id or not revision or not isinstance(provenance, dict):
        raise ValueError("candidate report lacks model provenance")
    if (
        candidate_id == champion.model_id
        and revision == champion.model_revision
        and provenance.get("model_artifact_sha256") == champion.model_artifact_sha256
    ):
        raise ValueError("failed evaluation is not a distinct candidate")

    info = run.get("info", {})
    data = run.get("data", {})
    if info.get("run_id") != run_id or info.get("status") != "FINISHED":
        raise ValueError("MLflow run is not the requested finished run")
    params = _items_by_key(data.get("params", []))
    metrics = _items_by_key(data.get("metrics", []))
    tags = _items_by_key(data.get("tags", []))
    if tags.get("runtime") != "vllm":
        raise ValueError("MLflow run is not tagged as a vLLM evaluation")
    if tags.get("content_policy") != "prompt_and_completion_text_excluded":
        raise ValueError("MLflow run does not meet the sanitized-report policy")
    expected_params = {
        "model": report.get("model"),
        "model_id": candidate_id,
        "model_revision": revision,
        "suite_id": report.get("suite_id"),
        "suite_sha256": report.get("suite_sha256"),
        "source_commit": provenance.get("source_commit"),
        "model_artifact_sha256": provenance.get("model_artifact_sha256"),
        "vllm_image": provenance.get("vllm_image"),
        "runtime_config_sha256": provenance.get("runtime_config_sha256"),
    }
    for key, value in expected_params.items():
        if params.get(key) != value:
            raise ValueError(f"MLflow run parameter does not match the report: {key}")
    if digest_json(report.get("runtime_config")) != params.get("runtime_config_sha256"):
        raise ValueError("candidate runtime configuration does not match MLflow")
    if metrics.get("automatic_gate_pass") != 0.0 or metrics.get("failed_count", 0) < 1:
        raise ValueError("MLflow metrics do not record a failed deterministic gate")

    candidate = {
        "evaluation_run_id": run_id,
        "model_id": candidate_id,
        "model_revision": revision,
        "model_license": report.get("model_license", "Apache-2.0"),
        "model_artifact_sha256": provenance.get("model_artifact_sha256"),
        "vllm_image": provenance.get("vllm_image"),
        "runtime_config": report.get("runtime_config"),
        "source_commit": provenance.get("source_commit"),
    }
    payload = {
        "environment": "single-l4-lab",
        "champion": active_record["manifest"],
        "candidate": candidate,
    }
    return payload, {"candidate_id": candidate_id, "failed_count": int(metrics["failed_count"])}


def expected_quality_rejection(status: int, response: bytes) -> str:
    """Require the release endpoint to reject this candidate before creating a plan."""
    try:
        detail = json.loads(response).get("detail")
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        detail = None
    if status != 422 or detail != "candidate did not pass deterministic evaluation":
        raise ValueError(f"release API returned an unexpected response (HTTP {status})")
    return str(detail)


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"expected a JSON object in {path}")
    return value


def _read_admin_token(path: Path) -> str:
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode & 0o077:
        raise ValueError("identity token file must be owner-only (mode 0600)")
    token = _read_json(path).get("admin")
    if not isinstance(token, str) or not token:
        raise ValueError("identity token file is missing the platform admin identity")
    return token


def _get_mlflow_run(base_url: str, run_id: str) -> dict:
    request = Request(
        f"{base_url.rstrip('/')}/api/2.0/mlflow/runs/get?{urlencode({'run_id': run_id})}",
        headers={"Accept": "application/json"},
    )
    with OPENER.open(request, timeout=10) as response:
        payload = json.loads(response.read(1024 * 1024))
    run = payload.get("run")
    if not isinstance(run, dict):
        raise ValueError("MLflow response did not contain a run")
    return run


def reject_via_api(
    *,
    report: dict,
    active_record: dict,
    run: dict,
    run_id: str,
    token: str,
    api_url: str = DEFAULT_API_URL,
) -> dict:
    payload, summary = validate_failed_candidate(report, active_record, run, run_id=run_id)
    request = Request(
        api_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with OPENER.open(request, timeout=15) as response:
            status, body = response.status, response.read(16 * 1024)
    except HTTPError as error:
        status, body = error.code, error.read(16 * 1024)
    detail = expected_quality_rejection(status, body)
    return {
        "api_status": status,
        "result": "rejected_before_plan_creation",
        "rejection": detail,
        **summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation-run-id", required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--state-file", type=Path, default=DEFAULT_STATE_FILE)
    parser.add_argument("--token-file", type=Path, default=DEFAULT_TOKEN_FILE)
    parser.add_argument("--mlflow-url", default=DEFAULT_MLFLOW_URL)
    parser.add_argument("--api-url", default=DEFAULT_API_URL)
    args = parser.parse_args()
    if os.getenv("GPU_EC2_RELEASE_REJECTION_CONFIRM") != "run":
        parser.error("set GPU_EC2_RELEASE_REJECTION_CONFIRM=run after reviewing the runbook")
    try:
        verify_host(require_l4=True)
        report = _read_json(args.report)
        active_record = _read_json(args.state_file)
        run = _get_mlflow_run(args.mlflow_url, args.evaluation_run_id)
        token = _read_admin_token(args.token_file)
        result = reject_via_api(
            report=report,
            active_record=active_record,
            run=run,
            run_id=args.evaluation_run_id,
            token=token,
            api_url=args.api_url,
        )
    except (OSError, ValueError, URLError, json.JSONDecodeError) as error:
        print(f"release rejection drill failed: {type(error).__name__}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
