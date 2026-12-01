"""Verify GPU device access is explicit for the pinned vLLM container image."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

from scripts.gpu_ec2_host_guard import verify_host

DEFAULT_ENV = Path(__file__).resolve().parents[1] / "deployments/single-gpu/.env"
NVIDIA_SMI = ("--query-gpu=name", "--format=csv,noheader")
EXPECTED_NO_DEVICE = (
    "no devices were found",
    "couldn't communicate with the nvidia driver",
    "could not select device driver",
    "no cuda-capable device is detected",
    "failed to initialize nvml",
)


def pinned_image(env_file: Path) -> str:
    values = []
    for line in env_file.read_text().splitlines():
        match = re.match(r"^\s*VLLM_IMAGE\s*=\s*(.*?)\s*$", line)
        if match:
            values.append(match.group(1).strip("\"'"))
    if len(values) != 1 or "@sha256:" not in values[0]:
        raise ValueError("VLLM_IMAGE must be set once and pinned by digest")
    return values[0]


def reports_no_device(stdout: str, stderr: str) -> bool:
    lowered = f"{stdout}\n{stderr}".lower()
    return any(marker in lowered for marker in EXPECTED_NO_DEVICE)


def gpu_output_is_one_l4(stdout: str) -> bool:
    devices = [line.strip() for line in stdout.splitlines() if line.strip()]
    return len(devices) == 1 and "l4" in devices[0].lower()


def _run_drill_container(command: list[str], name: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [*command[:2], "--name", name, *command[2:]],
            capture_output=True,
            text=True,
            timeout=20,
        )
    finally:
        _remove_drill_container(name)


def _remove_drill_container(name: str) -> None:
    inspected = subprocess.run(
        ["docker", "container", "inspect", name],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if inspected.returncode != 0:
        if _container_not_found(inspected.stderr):
            return
        raise RuntimeError("could not verify temporary container state")
    subprocess.run(
        ["docker", "container", "rm", "--force", name],
        capture_output=True,
        text=True,
        timeout=10,
    )
    verified = subprocess.run(
        ["docker", "container", "inspect", name],
        capture_output=True,
        text=True,
        timeout=10,
    )
    if verified.returncode == 0 or not _container_not_found(verified.stderr):
        raise RuntimeError("temporary container removal could not be verified")


def _container_not_found(stderr: str) -> bool:
    lowered = stderr.lower()
    return "no such container" in lowered or "no such object" in lowered


def run(args: argparse.Namespace) -> dict[str, object]:
    if os.geteuid() != 0:
        raise ValueError("run this bounded container drill as root on the GPU host")
    if os.getenv("GPU_EC2_GPU_VISIBILITY_CONFIRM") != "run":
        raise ValueError("set GPU_EC2_GPU_VISIBILITY_CONFIRM=run after reviewing the drill")

    identity = verify_host(require_l4=True)
    image = pinned_image(args.env_file)
    subprocess.run(
        ["docker", "image", "inspect", image],
        check=True,
        capture_output=True,
        text=True,
        timeout=15,
    )

    base = ["docker", "run", "--rm", "--pull=never", "--network", "none"]
    query = ["--entrypoint", "nvidia-smi", image, *NVIDIA_SMI]
    names = [f"mtai-gpu-visibility-{label}-{uuid4().hex}" for label in ("no-gpu", "with-gpu")]
    without_gpu = _run_drill_container(
        [
            *base[:2],
            "--runtime=nvidia",
            "--env",
            "NVIDIA_VISIBLE_DEVICES=none",
            "--env",
            "NVIDIA_DRIVER_CAPABILITIES=utility",
            *base[2:],
            *query,
        ],
        names[0],
    )
    if without_gpu.returncode == 0 or not reports_no_device(without_gpu.stdout, without_gpu.stderr):
        raise ValueError(
            "container without GPU access did not fail with a recognized no-device result"
        )

    with_gpu = _run_drill_container([*base[:2], "--gpus", "all", *base[2:], *query], names[1])
    if with_gpu.returncode != 0 or not gpu_output_is_one_l4(with_gpu.stdout):
        raise ValueError("container with explicit GPU access did not report exactly one L4")

    return {
        "passed": True,
        "region": identity["region"],
        "instance_type": identity["instance_type"],
        "gpu": identity["gpu"],
        "image_digest_pinned": True,
        "image_cached": True,
        "without_gpu_access": "no_devices_reported_with_nonzero_exit",
        "without_gpu_exit_code": without_gpu.returncode,
        "with_gpu_access": "one_l4_visible",
        "container_network": "none",
        "temporary_containers_removed": True,
        "inference_services_changed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV)
    args = parser.parse_args()
    try:
        print(json.dumps(run(args), sort_keys=True))
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        print(f"GPU visibility drill failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
