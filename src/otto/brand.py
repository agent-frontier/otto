"""Otto's bus and a plain-text welcome for narrow terminals."""
from __future__ import annotations

from rich.style import Style
from rich.text import Text

MARK = ["  ___________",
        " /_ _ _ _ _  \\",
        " |[]|[]|[]|\\__\\",
        " |============|",
        " |__ __ ___ __|",
        "   (o)     (o)"]
WIDTH = max(len(row) for row in MARK)
NAME = "Otto"
SLOGAN = "A goal, not a script."


def mark(p: dict[str, str]) -> list[Text]:
    paint = ("s1", "s1", "s8", "s2", "s2", "text")
    return [Text(line.ljust(WIDTH), style=Style(color=p[ink], bold=True)) for line, ink in zip(MARK, paint)]


def slogan(p: dict[str, str]) -> Text:
    return Text(SLOGAN, style=Style(color=p["dim"], italic=True))


def banner(p: dict[str, str], version: str, lines: list[Text], drawn: bool = True) -> list[Text]:
    """The welcome, a Text per row: the mark with the name, the slogan and *lines* (what this session is) beside it.
    Without *drawn* the same text stands alone."""
    head = Text()
    head.append(NAME, style="bold")
    head.append(f"  v{version}", style="dim")
    beside = [Text(), head, slogan(p), Text(), *lines]
    if not drawn:
        return [Text("  ") + row for row in beside[1:]]
    drawing = mark(p) + [Text(" " * WIDTH)] * max(0, len(beside) - len(MARK))
    rows = []
    for i, row in enumerate(drawing):
        text = beside[i] if i < len(beside) else Text()
        rows.append((Text("  ") + row + Text("   ") + text) if text.plain else Text("  ") + row)
    return rows
