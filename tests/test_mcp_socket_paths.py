"""Unix socket path limits apply to encoded bytes, not Unicode characters."""
from __future__ import annotations

import os
from pathlib import Path

from otto import mcp


def test_unicode_home_uses_the_short_socket_fallback(monkeypatch):
    monkeypatch.setattr(mcp.auth, "home", lambda: Path("/home/" + "用" * 30))
    monkeypatch.setattr(Path, "mkdir", lambda *args, **kwargs: None)
    monkeypatch.setattr(mcp.tempfile, "gettempdir", lambda: "/tmp")
    path = mcp._socket_path("server", {"command": "fake"})
    assert path.parent == Path("/tmp")
    assert path.name.startswith("otto-mcp-")
    assert len(os.fsencode(path)) <= 96
    assert mcp._socket_path("other", {"command": "fake"}) != path
    spec = {"command": "fake"}
    assert mcp._socket_path("project-files-server-a", spec) != mcp._socket_path("project-files-server-b", spec)
    monkeypatch.setattr(mcp.auth, "home", lambda: Path("/home/" + "户" * 30))
    assert mcp._socket_path("server", {"command": "fake"}) != path


def test_short_ascii_home_keeps_its_private_socket_directory(monkeypatch):
    monkeypatch.setattr(mcp.auth, "home", lambda: Path("/home/test/.otto"))
    monkeypatch.setattr(Path, "mkdir", lambda *args, **kwargs: None)
    path = mcp._socket_path("server", {"command": "fake"})
    assert path.parent == Path("/home/test/.otto/mcp")
