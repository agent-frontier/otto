"""The same short, offline start path should work from every language and guide."""
from pathlib import Path
import os
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from otto import __version__

ROOT = Path(__file__).resolve().parents[1]


def test_every_readme_uses_the_same_offline_check_before_login(tmp_path):
    commands = set()
    for page in ROOT.glob("README*.md"):
        text = page.read_text(encoding="utf-8")
        block = re.search(r"```sh\n(.*?)\n```", text, re.S)
        assert block and "https://github.com/agent-frontier/otto.git" in block[1], page
        assert "docs/copilot.md" in text and "docs/security.md" in text, page
        assert "https://agent-frontier.github.io/otto/wiki/" in text and "docs/glossary.md" in text, page
        commands.add(block[1].splitlines()[-1])
    assert commands == {"uv run --no-sync otto --version"}
    # only for the child: a watcher thread left by an earlier test would create this home in our own process
    env = {**os.environ, "OTTO_HOME": str(tmp_path / "unused")}
    result = subprocess.run([sys.executable, "-m", "otto", "--version"], capture_output=True, text=True, check=True,
                            env=env)
    assert result.stdout.strip() == f"otto {__version__}"
    assert not (tmp_path / "unused").exists()


def test_wiki_covers_active_guides_and_local_links_resolve():
    docs = ROOT / "docs"
    summary = (docs / "SUMMARY.md").read_text(encoding="utf-8")
    pages = set(docs.glob("*.md")) - {docs / "SUMMARY.md"}
    assert {docs / name for name in re.findall(r"\]\(([^)]+\.md)\)", summary)} == pages
    for page in pages | set(ROOT.glob("README*.md")) | {ROOT / "desktop/README.md"}:
        text = re.sub(r"```.*?```|`[^`\n]+`", "", page.read_text(encoding="utf-8"), flags=re.S)
        for href in re.findall(r"\]\(([^ \n)]+)\)", text):
            url = urlsplit(href)
            if not url.scheme and url.path:
                assert (page.parent / unquote(url.path)).exists(), (page.name, href)


def test_chat_examples_include_the_model_required_by_the_cli(tmp_path, monkeypatch):
    usage = (ROOT / "docs/usage.md").read_text(encoding="utf-8")
    examples = [line for line in usage.splitlines() if "--provider openai-chat" in line]
    assert examples and all("--api-base" in line and "--model" in line for line in examples)
    monkeypatch.setenv("OTTO_HOME", str(tmp_path / "isolated"))
    args = [sys.executable, "-m", "otto", "--provider", "openai-chat", "--api-base", "https://example.invalid"]
    result = subprocess.run(args, capture_output=True, text=True, timeout=10)
    assert result.returncode == 2
    assert "needs --api-base and --model" in result.stderr
