"""The product page is real HTML, usable under the project prefix even without client-side JavaScript."""
from functools import partial
from html import unescape
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import re
import threading

import pytest

import test_web_e2e as e2e

ROOT = Path(__file__).resolve().parents[1]
chrome_page = e2e.chrome_page


@pytest.fixture
def site():
    directory = Path(os.environ.get("OTTO_SITE_DIR", ROOT / "docs"))

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if not self.path.startswith("/otto/"):
                self.send_error(404)
                return
            self.path = self.path[len("/otto"):]
            super().do_GET()

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=directory))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_port}/otto/"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join()


def test_home_has_the_same_start_path_and_status_as_the_readme():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    commands = re.search(r"```sh\n(.+?)\n```", readme, re.S)[1]
    assert commands == unescape(re.search(r"<code\s+[^>]*>(.+?)</code>", page, re.S)[1])
    status = readme.split("<!-- otto:status -->")[1].split("<!-- /otto:status -->")[0]
    for row in status.strip().splitlines()[2:]:
        label, detail = [part.strip() for part in row.strip("|").split("|")]
        assert f"<span>{label}</span>" in page and f"<dd>{detail}</dd>" in page
    assert "<script" not in page and "{{" not in page


def test_product_home_is_legible_on_mobile_and_desktop(site, chrome_page):
    page = chrome_page
    page.call("Page.navigate", {"url": site})
    page.wait_for("document.readyState === 'complete' && Boolean(document.getElementById('headline'))")
    assert page.eval("document.querySelector('.ticket dd').textContent") == "$34"
    assert page.eval("document.querySelector('.ticket dl div:last-child dd').textContent") == "$40"
    assert page.eval("document.querySelector('.state dt').textContent") == "Available now"
    assert page.eval("document.body.innerText.split('Available now').length") == 2
    for width in (320, 390, 768, 1440):
        theme = "light" if width in (320, 768) else "dark"
        page.call("Emulation.setEmulatedMedia", {"features": [
            {"name": "prefers-reduced-motion", "value": "reduce"},
            {"name": "prefers-color-scheme", "value": theme}]})
        page.set_viewport(width, 880)
        page.wait_for(f"document.querySelector('header img').currentSrc.endsWith('-{theme}.svg')")
        assert page.eval("document.documentElement.scrollWidth <= innerWidth")
        assert page.eval("document.querySelector('header img').naturalWidth > 0")
        assert page.eval("document.querySelector('.intro a').pathname") == "/otto/wiki/start.html"
        assert page.eval("document.querySelector('.intro a.secondary').pathname") == "/otto/wiki/"
        assert page.eval("document.querySelector('figure .bus').getAnimations().length") == 0
        assert page.eval("getComputedStyle(document.querySelector('h1')).fontSize") != "0px"
    page.call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Tab", "windowsVirtualKeyCode": 9})
    assert page.eval("document.activeElement.hash") == "#main"
    assert not page.exceptions
