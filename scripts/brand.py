"""Generate the Otto lockups and favicon. `make brand` then renders the desktop icons from the favicon."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "src/otto/web"
BUS = (ROOT / "docs/assets/bus.svg").read_text(encoding="utf-8")
MARK = BUS[BUS.index('  <g class="mark">'):BUS.index("</svg>")]
WORD = """  <g class="word">
    <path fill="{ink}" fill-rule="evenodd" d="
      M152 12H168L179 23V57L168 68H152L141 57V23Z
      M158 24H162L167 29V51L162 56H158L153 51V29Z
      M184 12H218L215 24H207V62L201 68L195 62V24H187Z
      M221 12H255L252 24H244V62L238 68L232 62V24H224Z
      M271 12H287L298 23V57L287 68H271L260 57V23Z
      M277 24H281L286 29V51L281 56H277L272 51V29Z"/>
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
               '  <g transform="translate(4 27)">\n' + MARK + '  </g>\n')
    (WEB / "favicon.svg").write_bytes(tile.encode())


if __name__ == "__main__":
    generate()
