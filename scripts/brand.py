"""Generate the Otto lockups and favicon. `make brand` then renders the desktop icons from the favicon."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src/otto/web"
BUS = (ROOT / "docs/assets/bus.svg").read_text(encoding="utf-8")
MARK = BUS[BUS.index('  <g class="mark">'):BUS.index("</svg>")]
WORD = """  <g class="word">
    <path fill="{ink}" fill-rule="evenodd" d="
      M157 11a28 29 0 1 0 0 58a28 29 0 1 0 0-58Z
      M157 23a15 17 0 1 0 0 34a15 17 0 1 0 0-34Z
      M195 14h12v11h10v11h-10v15q0 8 10 6v11q-22 3-22-16V36h-6V25h6Z
      M227 14h12v11h10v11h-10v15q0 8 10 6v11q-22 3-22-16V36h-6V25h6Z
      M276 24a22.5 22.5 0 1 0 0 45a22.5 22.5 0 1 0 0-45Z
      M276 35a10.5 11.5 0 1 0 0 23a10.5 11.5 0 1 0 0-23Z"/>
  </g>
"""


def svg(width, height, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Otto">\n'
            f'  <title>Otto</title>\n{content}</svg>\n')


def generate():
    for theme, ink in (("light", "rgb(11,11,12)"), ("dark", "rgb(245,245,242)")):
        logo = svg(302, 80, MARK + WORD.format(ink=ink))
        for target in (WEB / f"logo-on-{theme}.svg", ROOT / f"docs/assets/readme-header-{theme}.svg"):
            target.write_bytes(logo.encode())

    tile = svg(128, 128, '  <rect width="128" height="128" rx="28" fill="#fff3d6"/>\n'
               '  <g transform="translate(4 24)">\n' + MARK + '  </g>\n')
    (WEB / "favicon.svg").write_bytes(tile.encode())


if __name__ == "__main__":
    generate()
