"""Otto's bus and a plain-text welcome for narrow terminals."""
from __future__ import annotations

from rich.style import Style
from rich.text import Text

MARK = [" .--------.",
        "| [] [] [] \\__",
        "|====/======o|",
        "'-(o)----(o)-'"]
WIDTH = max(len(row) for row in MARK)
NAME = "Otto"
SLOGAN = "A goal, not a script."


def mark(p: dict[str, str]) -> list[Text]:
    body = Style(color=p["s1"], bold=True)
    glass = Style(color=p["text"])
    stripe = Style(color=p["s2"])
    rows = []
    for line in MARK:
        row = Text(style=body)
        for ch in line.ljust(WIDTH):
            row.append(ch, glass if ch in "[]()" else stripe if ch in "=/" else None)
        rows.append(row)
    return rows


def slogan(p: dict[str, str]) -> Text:
    return Text(SLOGAN, style=Style(color=p["dim"], italic=True))


def banner(p: dict[str, str], version: str, lines: list[Text], drawn: bool = True) -> list[Text]:
    """The welcome, a Text per row: the mark with the name, the slogan and *lines* (what this session is) beside it.
    Without *drawn* the same text stands alone."""
    head = Text()
    head.append(NAME, style="bold")
    head.append(f"  v{version}", style="dim")
    beside = [head, slogan(p), *lines]
    if not drawn:
        return [Text("  ") + row for row in beside]
    drawing = mark(p) + [Text(" " * WIDTH)] * max(0, len(beside) - len(MARK))
    rows = []
    for i, row in enumerate(drawing):
        text = beside[i] if i < len(beside) else Text()
        rows.append((Text("  ") + row + Text("   ") + text) if text.plain else Text("  ") + row)
    return rows
