"""Validate the private provenance and credential fields needed for GPU Compose."""

from __future__ import annotations

import re
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def validate_environment(path: Path, *, expected_source_commit: str | None = None) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError("GPU Compose environment must be a regular, non-symlink file")
    if stat.S_IMODE(path.stat().st_mode) != 0o600:
        raise ValueError("deployments/single-gpu/.env must have mode 0600")

    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        if key in values:
            raise ValueError(f"duplicate environment key: {key}")
        values[key] = value

    required = (
        "GPU_MODEL_ARTIFACT_SHA256",
        "GPU_SOURCE_COMMIT",
        "GRAFANA_ADMIN_PASSWORD",
    )
    if any(not values.get(key) or values[key].startswith("replace-") for key in required):
        raise ValueError("GPU model provenance and Grafana password must be configured")
    if not re.fullmatch(r"[0-9a-fA-F]{64}", values["GPU_MODEL_ARTIFACT_SHA256"]):
        raise ValueError("GPU_MODEL_ARTIFACT_SHA256 must be a 64-character SHA-256 hex digest")
    if not re.fullmatch(r"[0-9a-fA-F]{40}", values["GPU_SOURCE_COMMIT"]):
        raise ValueError("GPU_SOURCE_COMMIT must be a 40-character Git commit ID")
    if (
        expected_source_commit is not None
        and values["GPU_SOURCE_COMMIT"].lower() != expected_source_commit.lower()
    ):
        raise ValueError("GPU_SOURCE_COMMIT must match the checked-out source commit")
    if len(values["GRAFANA_ADMIN_PASSWORD"]) < 32:
        raise ValueError("GRAFANA_ADMIN_PASSWORD must be at least 32 characters")


IDENTITY_FILES = {"private.pem": 0o600, "public.pem": 0o644, "tokens.json": 0o600}


def validate_identity(identity_dir: Path) -> None:
    """Refuse to deploy until the local identity files exist with the expected modes."""
    hint = "run scripts/generate_local_identity.py from the repository root first"
    if identity_dir.is_symlink() or not identity_dir.is_dir():
        raise ValueError(f"local identity directory is missing; {hint}")
    for name, mode in IDENTITY_FILES.items():
        path = identity_dir / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"local identity file {name} is missing; {hint}")
        if stat.S_IMODE(path.stat().st_mode) != mode:
            raise ValueError(f"local identity file {name} must have mode {mode:o}; {hint}")


def main() -> int:
    try:
        if len(sys.argv) != 2:
            raise ValueError("provide the private GPU Compose environment path")
        result = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
        validate_environment(Path(sys.argv[1]), expected_source_commit=result.stdout.strip())
        validate_identity(ROOT / ".local/identity")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"refusing GPU Compose deployment: {error}", file=sys.stderr)
        return 2
    print("private GPU Compose environment validated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
