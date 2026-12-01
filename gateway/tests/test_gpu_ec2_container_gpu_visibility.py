import subprocess
from pathlib import Path

import pytest

import scripts.gpu_ec2_container_gpu_visibility as visibility
from scripts.gpu_ec2_container_gpu_visibility import (
    _run_drill_container,
    gpu_output_is_one_l4,
    pinned_image,
    reports_no_device,
    run,
)


def test_reads_a_digest_pinned_vllm_image_without_exposing_other_env_values(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "API_TOKEN=must-not-be-returned\n"
        "VLLM_IMAGE=vllm/vllm-openai:v0.34.0@sha256:" + "a" * 64 + "\n"
    )

    assert pinned_image(env_file) == "vllm/vllm-openai:v0.34.0@sha256:" + "a" * 64


def test_rejects_missing_or_ambiguous_unpinned_image(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text("VLLM_IMAGE=vllm/vllm-openai:latest\n")

    with pytest.raises(ValueError, match="pinned by digest"):
        pinned_image(env_file)

    env_file.write_text("VLLM_IMAGE=a@sha256:" + "b" * 64 + "\nVLLM_IMAGE=c@sha256:" + "d" * 64)
    with pytest.raises(ValueError, match="set once"):
        pinned_image(env_file)


@pytest.mark.parametrize(
    ("stdout", "stderr"),
    [
        ("No devices were found", ""),
        ("", "Failed to initialize NVML: Unknown Error"),
        (
            "",
            "NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver",
        ),
    ],
)
def test_classifies_expected_container_without_gpu(stdout: str, stderr: str):
    assert reports_no_device(stdout, stderr)


def test_does_not_accept_unrelated_container_failure_as_no_gpu():
    assert not reports_no_device("exec: nvidia-smi: not found", "")
    assert not reports_no_device("", "permission denied")


def test_requires_exactly_one_l4_when_gpu_access_is_granted():
    assert gpu_output_is_one_l4("NVIDIA L4\n")
    assert not gpu_output_is_one_l4("NVIDIA L4\nNVIDIA L4\n")
    assert not gpu_output_is_one_l4("NVIDIA T4\n")


def test_timed_out_docker_client_still_removes_its_named_container(monkeypatch):
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        if command[:2] == ["docker", "run"]:
            raise subprocess.TimeoutExpired(command, timeout=20)
        if command[:3] == ["docker", "container", "inspect"]:
            if sum(call[:3] == ["docker", "container", "inspect"] for call in calls) == 1:
                return subprocess.CompletedProcess(command, 0, "[]", "")
            return subprocess.CompletedProcess(command, 1, "", "Error: No such container")
        if command[:4] == ["docker", "container", "rm", "--force"]:
            return subprocess.CompletedProcess(command, 0, "removed", "")
        raise AssertionError("unexpected Docker command")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(subprocess.TimeoutExpired):
        _run_drill_container(["docker", "run", "--rm", "image"], "mtai-test-container")

    assert calls[0][:4] == ["docker", "run", "--name", "mtai-test-container"]
    assert calls[1] == ["docker", "container", "inspect", "mtai-test-container"]
    assert calls[2] == ["docker", "container", "rm", "--force", "mtai-test-container"]
    assert calls[3] == ["docker", "container", "inspect", "mtai-test-container"]


def test_run_uses_no_gpu_then_explicit_l4_and_removes_both_containers(monkeypatch, tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("VLLM_IMAGE=vllm/openai@sha256:" + "a" * 64)
    monkeypatch.setattr(visibility.os, "geteuid", lambda: 0)
    monkeypatch.setenv("GPU_EC2_GPU_VISIBILITY_CONFIRM", "run")
    monkeypatch.setattr(
        visibility,
        "verify_host",
        lambda **_: {"region": "us-east-1", "instance_type": "g6.xlarge", "gpu": "NVIDIA L4"},
    )
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        if command[:3] == ["docker", "image", "inspect"]:
            return subprocess.CompletedProcess(command, 0, "[]", "")
        if command[:2] == ["docker", "run"] and "--gpus" not in command:
            return subprocess.CompletedProcess(command, 1, "No devices were found", "")
        if command[:2] == ["docker", "run"] and "--gpus" in command:
            return subprocess.CompletedProcess(command, 0, "NVIDIA L4\n", "")
        if command[:3] == ["docker", "container", "inspect"]:
            return subprocess.CompletedProcess(command, 1, "", "Error: No such container")
        raise AssertionError("unexpected Docker command")

    monkeypatch.setattr(visibility.subprocess, "run", fake_run)
    result = run(visibility.argparse.Namespace(env_file=env_file))

    run_commands = [command for command in calls if command[:2] == ["docker", "run"]]
    assert len(run_commands) == 2
    assert "--runtime=nvidia" in run_commands[0]
    assert "NVIDIA_VISIBLE_DEVICES=none" in run_commands[0]
    assert "NVIDIA_DRIVER_CAPABILITIES=utility" in run_commands[0]
    assert "--gpus" not in run_commands[0]
    assert "--gpus" in run_commands[1] and "all" in run_commands[1]
    assert all("--network" in command and "none" in command for command in run_commands)
    assert result["passed"] is True
    assert result["without_gpu_exit_code"] == 1
    assert result["temporary_containers_removed"] is True
