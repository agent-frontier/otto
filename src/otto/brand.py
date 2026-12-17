"""Otto's bus and a plain-text welcome for narrow terminals."""
from __future__ import annotations

from itertools import groupby

from rich.style import Style
from rich.text import Text

# The logo's school bus from the side: three windows, a raked windshield over the hood, a lightning stripe, a
# headlamp and two wheels set halfway into the body.
MARK = ["  __________________",
        " /  ___   ___   ___  \\",
        "|  |   | |   | |   |  \\",
        "|  |___| |___| |___|   \\______",
        "|=========/=================[]|",
        "|___/ o \\______________/ o \\__|",
        "    \\___/              \\___/"]
# The colour of each cell, as in the logo: an amber body (blank), an orange stripe (s) and dark glass, wheels and
# headlamp (g) in the text colour. The hubs stay amber.
INK = ["",
       "    ggg   ggg   ggg",
       "   ggggg ggggg ggggg",
       "   ggggg ggggg ggggg",
       " sssssssssssssssssssssssssssgg",
       "    g   g              g   g",
       "    ggggg              ggggg"]
WIDTH = max(len(row) for row in MARK)
NAME = "Otto"
SLOGAN = "A goal, not a script."


def mark(p: dict[str, str]) -> list[Text]:
    paint = {"s": p["s2"], "g": p["text"]}
    rows = []
    for line, inks in zip(MARK, INK):
        row, start = Text(line.ljust(WIDTH), style=Style(color=p["s1"], bold=True)), 0
        for ink, run in groupby(inks):
            end = start + len(list(run))
            if ink in paint:
                row.stylize(Style(color=paint[ink]), start, end)
            start = end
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
    beside = [Text(), head, slogan(p), Text(), *lines]
    if not drawn:
        return [Text("  ") + row for row in beside[1:]]
    drawing = mark(p) + [Text(" " * WIDTH)] * max(0, len(beside) - len(MARK))
    rows = []
    for i, row in enumerate(drawing):
        text = beside[i] if i < len(beside) else Text()
        rows.append((Text("  ") + row + Text("   ") + text) if text.plain else Text("  ") + row)
    return rows
