"""Install and release paths must point at this fork, even without a local source override."""
import json
import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def test_installer_rejects_unrelated_remote_before_running_uv(tmp_path):
    uv = tmp_path / "uv"
    invoked = tmp_path / "called"
    uv.write_text(f'#!/bin/sh\ntouch "{invoked}"\n')
    uv.chmod(0o755)
    env = dict(os.environ, PATH=f"{tmp_path}:/usr/bin:/bin", OTTO_INSTALL_SPEC="https://example.invalid/other")
    result = subprocess.run(["sh", str(ROOT / "install.sh")], env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "local checkout" in result.stderr
    assert not invoked.exists()


def test_release_routes_are_fork_only_and_opt_in():
    package = json.loads((ROOT / "desktop/package.json").read_text())
    feed, = package["build"]["publish"]
    assert (feed["owner"], feed["repo"]) == ("agent-frontier", "otto")
    assert package["ottoUpdatesEnabled"] is False
    assert "if (!metadata.ottoUpdatesEnabled)" in (ROOT / "desktop/main.js").read_text()
    workflow = (ROOT / ".github/workflows/release.yml").read_text()
    assert "uv publish" not in workflow and "id-token: write" not in workflow
    desktop = (ROOT / ".github/workflows/desktop-release.yml").read_text()
    assert "if: inputs.publish && github.repository == 'agent-frontier/otto'" in desktop
    assert "vars.OTTO_DESKTOP_RELEASES == 'enabled'" in desktop


def test_new_home_does_not_discover_an_old_installation(tmp_path, monkeypatch):
    from otto.runtime import auth

    previous = tmp_path / ".freehand"
    previous.mkdir()
    (previous / "marker").write_text("unchanged")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("FREEHAND_HOME", str(previous))
    monkeypatch.delenv("OTTO_HOME", raising=False)
    assert auth.home() == tmp_path / ".otto"
    assert list(previous.iterdir()) == [previous / "marker"]
    monkeypatch.setenv("OTTO_HOME", str(tmp_path / "selected"))
    assert auth.home() == tmp_path / "selected"
