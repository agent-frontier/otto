"""Guard the publishing boundary between contributor Markdown and the public wiki."""
import importlib.util
import os
from pathlib import Path
import shutil

import pytest

import test_otto_pages as home

ROOT = home.ROOT
chrome_page = home.chrome_page
site = home.site

spec = importlib.util.spec_from_file_location("pages", ROOT / "scripts/pages.py")
pages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pages)


def test_only_explicit_public_chapters_are_staged(tmp_path):
    pages.guides(ROOT, tmp_path)
    assert {p.suffix for p in (tmp_path / "docs").iterdir()} == {".md"}
    assert not (tmp_path / "docs/releases").exists()
    assert "https://github.com/agent-frontier/otto/blob/main/desktop/README.md" in (
        tmp_path / "docs/workbench.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("chapter", ["missing.md", "../README.md", "assets/bus.svg"])
def test_invalid_chapters_cannot_be_published(tmp_path, chapter):
    source = tmp_path / "source"
    (source / "docs").mkdir(parents=True)
    (source / "docs/SUMMARY.md").write_text(f"- [Broken]({chapter})")
    with pytest.raises(ValueError, match="Invalid or missing chapter|Missing or linked site input"):
        pages.guides(source, tmp_path)


def test_links_in_an_allowlisted_asset_directory_are_not_published(tmp_path):
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside/bus.svg").write_text("private data")
    (tmp_path / "assets").symlink_to(tmp_path / "outside", target_is_directory=True)
    with pytest.raises(ValueError, match="linked site input"):
        pages.public_input(tmp_path, "assets/bus.svg")


def test_markdown_edits_flow_into_the_compiled_site(tmp_path):
    if not os.environ.get("OTTO_SITE_DIR"):
        pytest.skip("Run make site-check to exercise the generated book")
    shutil.copytree(ROOT / "docs", tmp_path / "docs")
    shutil.copytree(ROOT / "site", tmp_path / "site")
    (tmp_path / "desktop/build").mkdir(parents=True)
    shutil.copyfile(ROOT / "desktop/build/icon.png", tmp_path / "desktop/build/icon.png")
    intro = (ROOT / "README.md").read_text(encoding="utf-8").replace("Most projects", "Test projects")
    (tmp_path / "README.md").write_text(intro, encoding="utf-8")
    with (tmp_path / "docs/learning.md").open("a", encoding="utf-8") as chapter:
        chapter.write("\n\nWiki change from the source.\n")
    output = tmp_path / "output"
    pages.build(output, root=tmp_path)
    assert "Test projects" in (output / "index.html").read_text(encoding="utf-8")
    assert "Wiki change from the source." in (output / "wiki/learning.html").read_text(encoding="utf-8")


def test_crawler_rejects_wrong_prefix_and_missing_anchor(tmp_path):
    for url in ("/wiki/", "absent.html", "index.html#absent"):
        (tmp_path / "index.html").write_text(f'<a href="{url}">bad</a>')
        with pytest.raises(ValueError, match="index.html"):
            pages.check_links(tmp_path)


def test_smoke_rejects_a_successful_but_stale_homepage(tmp_path):
    (tmp_path / "revision.json").write_text('{"commit":"old","files":{}}')
    with pytest.raises(ValueError, match="Expected new, got old"):
        pages.smoke(tmp_path.as_uri() + "/", "new")


def test_compiled_wiki_supports_search_deep_links_and_source_edits(site, chrome_page):
    if not os.environ.get("OTTO_SITE_DIR"):
        pytest.skip("Run make site-check to exercise the generated book")
    assert (Path(os.environ["OTTO_SITE_DIR"]) / "wiki/index.html").is_file()
    pages.smoke(site, os.environ.get("GITHUB_SHA", "local"))
    page = chrome_page
    page.call("Page.navigate", {"url": site + "wiki/learning.html#what-gets-shared"})
    page.wait_for("document.readyState === 'complete' && Boolean(document.querySelector('#what-gets-shared'))")
    edit = "https://github.com/agent-frontier/otto/edit/main/docs/learning.md"
    assert page.eval("document.querySelector('a[rel=edit]').href") == edit
    assert page.eval("document.querySelector('.menu-title a').href") == site
    page.call("Page.reload")
    page.wait_for("document.readyState === 'complete' && Boolean(document.querySelector('#mdbook-searchbar'))")

    def find(term, chapter):
        page.eval("document.querySelector('#mdbook-search-toggle').click()")
        page.wait_for("document.activeElement.id === 'mdbook-searchbar'")
        page.call("Input.insertText", {"text": term})
        page.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": term[-1]})
        result = f"document.querySelector('#mdbook-searchresults a[href*=\"{chapter}.html\"]')"
        page.wait_for(f"Boolean({result})")
        page.eval(f"{result}.click()")
        page.wait_for(f"location.pathname.endsWith('/{chapter}.html') && document.readyState === 'complete'")

    find("Wiggum", "wiggum")
    page.wait_for("Boolean(document.querySelector('main a[href^=\"https://docs.jj-vcs.dev/\"]'))")
    find("Jujutsu", "glossary")
    page.wait_for("Boolean(document.querySelector('#jujutsu-and-podman'))")
    assert page.eval("document.querySelector('main a[href*=\"working-copy\"]').hash") == "#workspaces"
    assert not page.exceptions
