import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts import gpu_ec2_deploy_preflight as preflight  # noqa: E402
from scripts import gpu_ec2_smoke  # noqa: E402


def _identity(root: Path, *, modes=None) -> Path:
    modes = modes or {}
    root.mkdir(parents=True, exist_ok=True)
    for name, mode in preflight.IDENTITY_FILES.items():
        path = root / name
        path.write_text("x", encoding="utf-8")
        path.chmod(modes.get(name, mode))
    return root


def test_identity_check_accepts_the_generated_layout(tmp_path):
    preflight.validate_identity(_identity(tmp_path / "identity"))


def test_identity_check_names_the_missing_directory(tmp_path):
    with pytest.raises(ValueError, match="generate_local_identity.py"):
        preflight.validate_identity(tmp_path / "absent")


def test_identity_check_names_a_missing_file(tmp_path):
    root = _identity(tmp_path / "identity")
    (root / "tokens.json").unlink()
    with pytest.raises(ValueError, match="tokens.json is missing"):
        preflight.validate_identity(root)


def test_identity_check_refuses_a_group_readable_token_file(tmp_path):
    root = _identity(tmp_path / "identity", modes={"tokens.json": 0o644})
    with pytest.raises(ValueError, match="tokens.json must have mode 600"):
        preflight.validate_identity(root)


def test_smoke_names_missing_pins_instead_of_a_bare_error(monkeypatch, capsys):
    monkeypatch.setenv("GPU_EC2_SMOKE_CONFIRM", "run")
    monkeypatch.delenv("EXPECTED_AWS_ACCOUNT_ID", raising=False)
    monkeypatch.delenv("GPU_EC2_INSTANCE_ID", raising=False)
    monkeypatch.setattr(sys, "argv", ["gpu_ec2_smoke.py"])
    with pytest.raises(SystemExit) as exit_info:
        gpu_ec2_smoke.main()
    assert exit_info.value.code == 2
    assert "EXPECTED_AWS_ACCOUNT_ID and GPU_EC2_INSTANCE_ID" in capsys.readouterr().err


def test_smoke_names_only_the_pin_that_is_missing(monkeypatch, capsys):
    monkeypatch.setenv("GPU_EC2_SMOKE_CONFIRM", "run")
    monkeypatch.setenv("EXPECTED_AWS_ACCOUNT_ID", "111122223333")
    monkeypatch.delenv("GPU_EC2_INSTANCE_ID", raising=False)
    monkeypatch.setattr(sys, "argv", ["gpu_ec2_smoke.py"])
    with pytest.raises(SystemExit):
        gpu_ec2_smoke.main()
    err = capsys.readouterr().err
    assert "GPU_EC2_INSTANCE_ID" in err and "EXPECTED_AWS_ACCOUNT_ID and" not in err
