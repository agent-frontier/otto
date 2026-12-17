"""Build only Otto's public homepage and the selected Markdown guides."""
from __future__ import annotations

import argparse
import hashlib
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build/pages/otto"
PUBLIC = "https://agent-frontier.github.io/otto/"
SOURCE = "https://github.com/agent-frontier/otto/blob/main/"
RENDERER = "mdbook v0.5.4"
PROBES = ("index.html", "home.css", "assets/bus.svg", "assets/hero-scene.jpg", "wiki/index.html", "wiki/start.html",
          "wiki/why.html")


class Page(HTMLParser):
    def __init__(self, path: Path):
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in ("href", "src", "srcset") and value:
                self.links.append(value)
            elif key == "id" and value:
                self.ids.add(value)


def check_links(output: Path) -> None:
    pages = {path: Page(path) for path in output.rglob("*.html")}
    for path, page in pages.items():
        base = urljoin(PUBLIC, path.relative_to(output).as_posix())
        for href in page.links:
            url = urlsplit(urljoin(base, href))
            if url.netloc != urlsplit(PUBLIC).netloc:
                continue
            if not url.path.startswith("/otto/"):
                raise ValueError(f"{path.name}: outside /otto/: {href}")
            target = output / unquote(url.path.removeprefix("/otto/"))
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file() or not target.resolve().is_relative_to(output.resolve()):
                raise ValueError(f"{path.name}: missing destination: {href}")
            if url.fragment and target in pages and unquote(url.fragment) not in pages[target].ids:
                raise ValueError(f"{path.name}: missing anchor: {href}")


def public_input(root: Path, name: str) -> Path:
    path = root / name
    if not path.is_file() or path.resolve() != root.resolve() / name:
        raise ValueError(f"Missing or linked site input: {name}")
    return path


def homepage(root: Path, revision: str) -> str:
    if not re.fullmatch(r"local|[a-f0-9]{40}", revision):
        raise ValueError("Expected a full commit SHA")
    page = public_input(root, "docs/index.html").read_text(encoding="utf-8")
    readme = public_input(root, "README.md").read_text(encoding="utf-8")

    def block(name):
        parts = re.findall(rf"<!-- otto:{name} -->(.+?)<!-- /otto:{name} -->", readme, re.S)
        if len(parts) != 1:
            raise ValueError(f"Expected one README block: {name}")
        return parts[0].strip()

    why, intro = block("why").split("\n\n")
    commands = re.search(r"```sh\n(.+?)\n```", block("start"), re.S)
    if not commands:
        raise ValueError("Missing README start commands")
    rows = []
    for row in block("status").splitlines()[2:]:
        state, detail = (escape(cell.strip()) for cell in row.strip("|").split("|"))
        rows.append(f"<div><dt><span>{state}</span></dt><dd>{detail}</dd></div>")
    if not rows:
        raise ValueError("Missing README status rows")
    # The checked-in HTML also works as a standalone page; update only the marked copy for publication.
    for key, value in {"why": escape(why), "intro": escape(intro), "start": escape(commands[1]),
                       "status": "\n".join(rows)}.items():
        pattern = rf'(<(\w+)\b[^>]*data-readme="{key}">).*?(</\2>)'
        page, count = re.subn(pattern, lambda m: m[1] + value + m[3], page, flags=re.S)
        if count != 1:
            raise ValueError(f"Expected one homepage slot: {key}")
    return page.replace('name="otto-revision" content="source"', f'name="otto-revision" content="{revision}"')


def guides(root: Path, staging: Path) -> None:
    # mdBook copies non-Markdown files too. Never pass the checkout or the full docs tree as its source.
    chapters = staging / "docs"
    chapters.mkdir()
    summary_file = public_input(root, "docs/SUMMARY.md")
    summary = summary_file.read_text(encoding="utf-8")
    names = re.findall(r"\]\(([^)]+)\)", summary)
    if not names or len(names) != len(set(names)):
        raise ValueError("The wiki needs a nonempty, unique list of chapters")
    for name in ["SUMMARY.md", *names]:
        if not re.fullmatch(r"[\w-]+\.md", name):
            raise ValueError(f"Invalid or missing chapter: {name}")
        source = public_input(root, f"docs/{name}")
        text = source.read_text(encoding="utf-8")
        if "{{#" in text:
            raise ValueError(f"Book directives are not allowed in {name}")
        # Out-of-book links should open their real source rather than a nonexistent path on Pages.
        text = text.replace("](../", f"]({SOURCE}")
        (chapters / name).write_text(text, encoding="utf-8")
    for name in ("book.toml", "otto.css"):
        shutil.copyfile(public_input(root, f"site/{name}"), staging / name)
    theme = staging / "theme"
    theme.mkdir()
    shutil.copyfile(public_input(root, "docs/assets/bus.svg"), theme / "favicon.svg")
    shutil.copyfile(public_input(root, "desktop/build/icon.png"), theme / "favicon.png")


def build(output: Path = OUTPUT, *, root: Path = ROOT, revision: str = "local") -> None:
    exe = os.environ.get("MDBOOK", "mdbook")
    if not shutil.which(exe) or subprocess.check_output([exe, "--version"], text=True).strip() != RENDERER:
        raise RuntimeError(f"Install {RENDERER} or set MDBOOK to the matching executable")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".otto-") as scratch:
        staging = Path(scratch)
        guides(root, staging)
        public = staging / "public"
        assets = public / "assets"
        assets.mkdir(parents=True)
        for name in ("attempts.jpg", "bus.svg", "hero-scene.jpg", "readme-header-dark.svg", "readme-header-light.svg"):
            shutil.copyfile(public_input(root, f"docs/assets/{name}"), assets / name)
        for name in ("home.css", "404.html"):
            shutil.copyfile(public_input(root, f"docs/{name}"), public / name)
        (public / "index.html").write_text(homepage(root, revision), encoding="utf-8")
        wiki = public / "wiki"
        subprocess.run([exe, "build", str(staging), "--dest-dir", str(wiki)], check=True)
        home = '<a href="../"><img src="../assets/bus.svg" alt="">Otto home</a>'
        for page in wiki.glob("*.html"):
            html = page.read_text(encoding="utf-8").replace('class="menu-title">Otto wiki',
                                                            f'class="menu-title">{home}')
            page.write_text(html, encoding="utf-8")
        check_links(public)
        manifest = {name: hashlib.sha256((public / name).read_bytes()).hexdigest() for name in PROBES}
        (public / "revision.json").write_text(json.dumps({"commit": revision, "files": manifest}), encoding="utf-8")
        previous = staging / "previous"
        if output.exists():
            if output.is_symlink() or not (output / "revision.json").is_file():
                raise ValueError(f"Refusing to replace an unrecognized output: {output}")
            output.rename(previous)
        try:
            public.rename(output)
        finally:
            if previous.exists() and not output.exists():
                previous.rename(output)


def smoke(url: str, revision: str) -> None:
    def fetch(name: str) -> bytes:
        with urlopen(urljoin(url, name), timeout=20) as response:
            return response.read()

    marker = json.loads(fetch("revision.json"))
    if marker["commit"] != revision:
        raise ValueError(f"Expected {revision}, got {marker['commit']}")
    for name in PROBES:
        if hashlib.sha256(fetch(name)).hexdigest() != marker["files"][name]:
            raise ValueError(f"Stale site file: {name}")
    print(f"Verified {url} at {revision}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    verify = commands.add_parser("smoke")
    verify.add_argument("--url", default=PUBLIC)
    verify.add_argument("--expect-head", action="store_true", required=True)
    args = parser.parse_args()
    if args.command == "build":
        build(revision=os.environ.get("GITHUB_SHA", "local"))
        print(OUTPUT)
    else:
        smoke(args.url, subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip())
