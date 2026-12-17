"""Only the artifact exercised on main may reach the public Pages environment."""
from pathlib import Path

from test_release_workflows import job


def test_pages_deploys_the_checked_output_without_running_checkout_code_with_write_permissions():
    source = (Path(__file__).resolve().parents[1] / ".github/workflows/pages.yml").read_text()
    build, deploy, verify = (job(source, name) for name in ("build", "deploy", "verify"))
    assert build.index("make site-check") < build.index("actions/upload-pages-artifact@")
    assert "path: build/pages/otto\n" in build
    assert "persist-credentials: false" in build
    assert "write" not in build and "write" not in verify
    assert "needs: build" in deploy
    assert "github.repository == 'agent-frontier/otto'" in deploy
    assert "github.ref == 'refs/heads/main'" in deploy and "github.event_name != 'pull_request'" in deploy
    assert "name: github-pages" in deploy and "pages: write" in deploy and "id-token: write" in deploy
    assert "actions/deploy-pages@" in deploy and "checkout@" not in deploy and "run:" not in deploy
    assert "needs: deploy" in verify and "scripts/pages.py smoke --expect-head" in verify
