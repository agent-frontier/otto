"""Keep the shipped icon, theme lockups and generated desktop artwork in sync, without image dependencies."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import struct
import xml.etree.ElementTree as ET

from otto import server

ROOT = Path(__file__).resolve().parents[1]
NS = "{http://www.w3.org/2000/svg}"


def svg(name):
    return ET.parse(ROOT / name).getroot()


def bus(root):
    mark = root.find(f".//{NS}g[@class='mark']")
    assert mark is not None
    return [(element.tag, element.attrib) for element in mark.iter()]


def test_bus_and_wordmark_match_the_master_in_both_themes_and_readme():
    original = bus(svg("docs/assets/bus.svg"))
    assert sum(tag == NS + "circle" for tag, _ in original) == 4  # two wheels and their hubs
    assert bus(svg("src/otto/web/favicon.svg")) == original
    paths = set()
    for theme, ink in (("light", "rgb(11,11,12)"), ("dark", "rgb(245,245,242)")):
        logo = svg(f"src/otto/web/logo-on-{theme}.svg")
        header = svg(f"docs/assets/readme-header-{theme}.svg")
        for mark in (logo, header):
            assert bus(mark) == original
            word = mark.find(f"{NS}g[@class='word']/{NS}path")
            assert word.get("fill") == ink
            paths.add((word.attrib["d"], mark.attrib["viewBox"]))
    assert len(paths) == 1


def test_desktop_rasters_are_current_and_have_the_expected_canvas():
    manifest = json.loads((ROOT / "desktop/build/icons.json").read_text())
    outputs = {"desktop/build/icon.png", "desktop/build/icon-mac.png"}
    assert set(manifest["sha256"]) == outputs | {"src/otto/web/favicon.svg"}
    assert manifest["size"] == 1024 and manifest["mac_tile"] == 824
    for name, digest in manifest["sha256"].items():
        data = (ROOT / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, f"Regenerate desktop icons: {name} has changed"
        if name in outputs:
            assert data[:8] == b"\x89PNG\r\n\x1a\n"
            assert data[12:16] == b"IHDR"
            assert struct.unpack(">IIBB", data[16:26]) == (1024, 1024, 8, 6)


def test_desktop_packages_use_the_current_icons():
    build = json.loads((ROOT / "desktop/package.json").read_text())["build"]
    assert build["mac"]["icon"] == "build/icon-mac.png"
    assert build["linux"]["icon"] == "build/icon.png"
    assert {"build/icon.png", "build/icon-mac.png"} <= set(build["files"])


def test_web_serves_the_same_brand_assets_that_ship_on_disk():
    for name in ("favicon.svg", "logo-on-light.svg", "logo-on-dark.svg"):
        data, content_type = server.STATIC["/" + name]
        assert content_type == "image/svg+xml"
        assert data == (ROOT / "src/otto/web" / name).read_bytes()


def test_readme_references_both_updated_headers_with_a_shared_cache_version():
    readme = (ROOT / "README.md").read_text()
    urls = re.findall(r'(?:srcset|src)="(docs/assets/readme-header-(?:light|dark)\.svg\?v=[^"]+)"', readme)
    assert len(urls) == 2
    assert {url.split("?")[0] for url in urls} == {
        "docs/assets/readme-header-light.svg", "docs/assets/readme-header-dark.svg",
    }
    assert len({url.split("?v=")[1] for url in urls}) == 1
    assert all((ROOT / url.split("?")[0]).is_file() for url in urls)


def test_social_card_fits_github_and_the_readme_hero_ships():
    card = (ROOT / "docs/assets/social-preview.png").read_bytes()
    assert card[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", card[16:24]) == (1280, 640)
    assert len(card) < 1_000_000                                       # GitHub refuses a larger social preview
    assert "docs/assets/social-preview.png" in (ROOT / "docs/index.html").read_text()
    assert 'src="docs/assets/hero.jpg"' in (ROOT / "README.md").read_text()
    assert (ROOT / "docs/assets/hero.jpg").read_bytes()[:3] == b"\xff\xd8\xff"


def test_readme_distinguishes_current_capabilities_from_the_roadmap():
    readme = (ROOT / "README.md").read_text()
    assert readme.index("\n# Otto\n") < readme.index("Available now") < readme.index("Planned")
    assert "readme-header-benchmarks.png" not in readme
    assert "pip install otto" not in readme
