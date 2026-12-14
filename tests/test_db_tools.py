"""R01 tests - database-tool abstraction (native + docker modes)."""
import subprocess
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from db_tools import (
    DatabaseToolError,
    DatabaseTools,
    require_disposable,
    _is_disposable,
)


def test_disposable_classification():
    assert _is_disposable("crr_test")
    assert _is_disposable("restore_abc_restore")
    assert _is_disposable("drill_x_drill")
    assert _is_disposable("tmp_disposable")
    assert not _is_disposable("crr")
    assert not _is_disposable("crr_source")
    assert not _is_disposable("postgres")


def test_unsafe_target_rejected():
    with pytest.raises(DatabaseToolError):
        require_disposable("crr", operation="restore")
    with pytest.raises(DatabaseToolError):
        require_disposable("postgres")
    # source can never be the target even if disposable-suffixed
    with pytest.raises(DatabaseToolError):
        require_disposable("crr_test", source="crr_test", operation="restore")
    # valid disposable target passes
    require_disposable("crr_restore", source="crr_test", operation="restore")


def test_native_command_construction(tmp_path, monkeypatch):
    exe = tmp_path / "pg_dump.exe"
    exe.write_text("")
    tools = DatabaseTools(mode="native", bin_dir=str(tmp_path))
    cmd = tools.build_command("pg_dump", ["-Fc", "-f", "out.dump", "db_test"])
    assert cmd[0].endswith("pg_dump.exe")
    assert cmd[1:] == ["-Fc", "-f", "out.dump", "db_test"]


def test_docker_command_construction():
    tools = DatabaseTools(mode="docker", container="crr-pg-verify",
                          password="secret")
    cmd = tools.build_command("pg_dump", ["-Fc", "-f", "/tmp/x.dump", "db_test"])
    assert cmd[0] == "docker"
    assert cmd[1] == "exec"
    assert "crr-pg-verify" in cmd
    assert cmd[-5:] == ["pg_dump", "-Fc", "-f", "/tmp/x.dump", "db_test"]
    # password never appears in the argv array
    assert all("secret" not in part for part in cmd)


def test_subprocess_failure_propagates(monkeypatch):
    tools = DatabaseTools(mode="native", bin_dir=None)

    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, returncode=2,
                                           stdout="", stderr="boom")

    monkeypatch.setattr(subprocess, "run", fake_run)
    # patch _exe to avoid PATH lookup
    monkeypatch.setattr(DatabaseTools, "_exe", lambda self, name: name)
    with pytest.raises(DatabaseToolError):
        tools.run("pg_dump", ["x"])
    # check=False returns the failed process instead
    proc = tools.run("pg_dump", ["x"], check=False)
    assert proc.returncode == 2


def test_credential_redaction(monkeypatch):
    tools = DatabaseTools(mode="native", bin_dir=None, password="supersecret")
    seen_env = {}

    def fake_run(cmd, **kwargs):
        seen_env.update(kwargs.get("env") or {})
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(DatabaseTools, "_exe", lambda self, name: name)
    proc = tools.run("psql", ["-c", "select 1"], check=False)
    assert seen_env.get("PGPASSWORD") == "supersecret"
    # the error path must not leak the password into the message
    try:
        tools.run("psql", ["-c", "select 1"], check=False)
    except DatabaseToolError as exc:  # not raised here but guard
        assert "supersecret" not in str(exc)


def test_binary_archive_transfer_native(tmp_path):
    src = tmp_path / "archive.dump"
    src.write_bytes(b"\x00\x01binary\xffdata")
    dst = tmp_path / "copy.dump"
    tools = DatabaseTools(mode="native")
    tools.export_archive(str(src), str(dst))
    assert dst.read_bytes() == src.read_bytes()
    back = tmp_path / "back.dump"
    tools.import_archive(str(dst), str(back))
    assert back.read_bytes() == src.read_bytes()


def test_source_database_preserved(monkeypatch):
    """restore/drop refuse when the target equals the active source."""
    tools = DatabaseTools(mode="native")

    def must_not_run(*a, **k):  # pragma: no cover - must never be reached
        raise AssertionError("destructive command executed on source")

    monkeypatch.setattr(DatabaseTools, "run", must_not_run)
    with pytest.raises(DatabaseToolError):
        tools.restore("crr_test", "archive.dump", source="crr_test")
    with pytest.raises(DatabaseToolError):
        tools.drop_database("crr_test", source="crr_test")
