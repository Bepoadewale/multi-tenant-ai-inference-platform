from dataclasses import asdict
from io import BytesIO

import pytest

import scripts.gpu_ec2_release_rejection as rejection
from evaluations.gpu_llm.release_control import ReleaseManifest, digest_json
from scripts.gpu_ec2_release_rejection import (
    expected_quality_rejection,
    validate_failed_candidate,
)

RUNTIME_CONFIG = {
    "dtype": "bfloat16",
    "max_model_len": 8192,
    "max_num_seqs": 2,
    "max_num_batched_tokens": 8192,
    "gpu_memory_utilization": 0.85,
    "served_model_name": "gpu-default",
    "tensor_parallel_size": 1,
}
IMAGE = "vllm/vllm-openai@sha256:" + "c" * 64
SOURCE = "1" * 40
CHAMPION_REVISION = "a" * 40
CHAMPION_ARTIFACT = "b" * 64
CANDIDATE_REVISION = "d" * 40
CANDIDATE_ARTIFACT = "e" * 64


def _active_record():
    champion = ReleaseManifest(
        schema_version=1,
        model_id="Qwen/Qwen2.5-1.5B-Instruct",
        model_revision=CHAMPION_REVISION,
        model_license="Apache-2.0",
        model_artifact_sha256=CHAMPION_ARTIFACT,
        vllm_image=IMAGE,
        runtime_config=RUNTIME_CONFIG,
        deployment_alias="champion",
        runtime_config_sha256=digest_json(RUNTIME_CONFIG),
        suite_id="single-l4-qwen-smoke-v3",
        suite_sha256="f" * 64,
        evaluation_report_sha256="0" * 64,
        automatic_gate="pass",
        human_review_required=True,
        source_commit=SOURCE,
        created_at="2026-12-01T00:00:00+00:00",
    )
    return {"manifest": asdict(champion), "manifest_sha256": champion.sha256}


def _failed_report():
    return {
        "suite_id": "single-l4-qwen-smoke-v1",
        "suite_sha256": "f" * 64,
        "model": "gpu-default",
        "model_id": "Qwen/Qwen2.5-7B-Instruct-AWQ",
        "model_revision": CANDIDATE_REVISION,
        "automatic_gate": "fail",
        "failed_count": 1,
        "runtime_config": RUNTIME_CONFIG,
        "provenance": {
            "source_commit": SOURCE,
            "model_artifact_sha256": CANDIDATE_ARTIFACT,
            "vllm_image": IMAGE,
            "runtime_config_sha256": digest_json(RUNTIME_CONFIG),
        },
    }


def _failed_run(report):
    provenance = report["provenance"]
    params = {
        "model": report["model"],
        "model_id": report["model_id"],
        "model_revision": report["model_revision"],
        "suite_id": report["suite_id"],
        "suite_sha256": report["suite_sha256"],
        "source_commit": provenance["source_commit"],
        "model_artifact_sha256": provenance["model_artifact_sha256"],
        "vllm_image": provenance["vllm_image"],
        "runtime_config_sha256": provenance["runtime_config_sha256"],
    }
    return {
        "info": {"run_id": "run-123", "status": "FINISHED"},
        "data": {
            "params": [{"key": key, "value": value} for key, value in params.items()],
            "metrics": [
                {"key": "automatic_gate_pass", "value": 0.0},
                {"key": "failed_count", "value": 1.0},
            ],
            "tags": [
                {"key": "runtime", "value": "vllm"},
                {"key": "content_policy", "value": "prompt_and_completion_text_excluded"},
            ],
        },
    }


def test_failed_distinct_candidate_builds_live_rejection_payload():
    report = _failed_report()
    payload, summary = validate_failed_candidate(
        report, _active_record(), _failed_run(report), run_id="run-123"
    )

    assert payload["environment"] == "single-l4-lab"
    assert payload["candidate"]["evaluation_run_id"] == "run-123"
    assert payload["candidate"]["model_id"] != payload["champion"]["model_id"]
    assert summary == {
        "candidate_id": "Qwen/Qwen2.5-7B-Instruct-AWQ",
        "failed_count": 1,
    }


def test_same_active_artifact_is_not_a_distinct_candidate():
    report = _failed_report()
    report["model_id"] = "Qwen/Qwen2.5-1.5B-Instruct"
    report["model_revision"] = CHAMPION_REVISION
    report["provenance"]["model_artifact_sha256"] = CHAMPION_ARTIFACT
    run = _failed_run(report)

    with pytest.raises(ValueError, match="not a distinct candidate"):
        validate_failed_candidate(report, _active_record(), run, run_id="run-123")


def test_passing_report_cannot_be_used_for_rejection_drill():
    report = _failed_report()
    report["automatic_gate"] = "pass"
    run = _failed_run(report)

    with pytest.raises(ValueError, match="does not contain a deterministic failure"):
        validate_failed_candidate(report, _active_record(), run, run_id="run-123")


def test_mlflow_metrics_must_record_failure_before_api_request():
    report = _failed_report()
    run = _failed_run(report)
    run["data"]["metrics"][0]["value"] = 1.0

    with pytest.raises(ValueError, match="do not record a failed deterministic gate"):
        validate_failed_candidate(report, _active_record(), run, run_id="run-123")


def test_rejection_response_requires_exact_quality_gate_status():
    assert (
        expected_quality_rejection(
            422, b'{"detail":"candidate did not pass deterministic evaluation"}'
        )
        == "candidate did not pass deterministic evaluation"
    )

    with pytest.raises(ValueError, match="unexpected response"):
        expected_quality_rejection(200, b'{"plan":{"status":"PENDING_APPROVAL"}}')


def test_live_request_returns_only_the_expected_rejection(monkeypatch):
    report = _failed_report()
    run = _failed_run(report)
    requests = []

    class Response(BytesIO):
        status = 422

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            self.close()

    class Opener:
        def open(self, request, timeout):
            requests.append((request, timeout))
            return Response(b'{"detail":"candidate did not pass deterministic evaluation"}')

    monkeypatch.setattr(rejection, "OPENER", Opener())
    result = rejection.reject_via_api(
        report=report,
        active_record=_active_record(),
        run=run,
        run_id="run-123",
        token="never-print-this-token",
    )

    assert len(requests) == 1
    request, timeout = requests[0]
    assert request.get_method() == "POST"
    assert timeout == 15
    assert request.get_header("Authorization") == "Bearer never-print-this-token"
    assert "never-print-this-token" not in str(result)
    assert result["result"] == "rejected_before_plan_creation"
