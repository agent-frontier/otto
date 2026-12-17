"""Sessions as Datalog facts for janus-datalog (https://github.com/wbrown/janus-datalog).

Each line is one datom in janus's dump format, so `datalog -db sessions.edn -query '[:find ...]'` reads the file
directly. An entity is the SHA-1 of a readable seed such as `otto/session/ID`, written in janus's L85 alphabet, so
janus's own `.add` lines name the same entities.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

from otto import export, session

L85 = "!$%&()+,-./0123456789:;<=>@ABCDEFGHIJKLMNOPQRSTUVWXYZ[]_`abcdefghijklmnopqrstuvwxyz{}"
# janus reads a dump one line at a time, at most 1 MiB each. Long text is cut well below that; a command keeps the
# end of its output, where the result and the error usually are.
TEXT, COMMAND, OUTPUT = 8000, 4000, 2000


def identity(seed: str) -> str:
    """janus's identity for *seed*: its SHA-1 as base-85 digits, most significant first."""
    digest, digits = hashlib.sha1(seed.encode("utf-8")).digest(), []
    for i in range(0, len(digest), 4):
        value, group = int.from_bytes(digest[i:i + 4], "big"), []
        for _ in range(5):
            value, digit = divmod(value, 85)
            group.append(L85[digit])
        digits += reversed(group)
    return '#identity "' + "".join(digits) + '"'


def text(value: str, limit: int = TEXT, *, end: bool = False) -> str:
    value = value.replace("\x00", "")
    if len(value) > limit:
        value = "…" + value[-limit:] if end else value[:limit] + "…"
    # janus's EDN strings know only these escapes; every other character is written as it is.
    for raw, escaped in (("\\", "\\\\"), ('"', '\\"'), ("\n", "\\n"), ("\r", "\\r"), ("\t", "\\t")):
        value = value.replace(raw, escaped)
    return f'"{value}"'


def instant(moment: datetime) -> str:
    return '#inst "' + moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + 'Z"'


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def facts(d: Path) -> Iterator[tuple[str, str, str]]:
    """(seed, attribute, value) for one session: the session, each turn and each command it ran. Turns taken back
    by a rewind are left out, as in the replay."""
    sid, info = d.name, session.info(d)
    s = f"otto/session/{sid}"
    yield s, ":session/id", text(sid)
    for key in ("cwd", "project", "title"):
        if isinstance(info.get(key), str) and info[key]:
            yield s, f":session/{key}", text(info[key])
    try:
        yield s, ":session/created", instant(datetime.strptime(str(info.get("created")), "%Y-%m-%dT%H:%M:%S%z"))
    except ValueError:
        pass
    try:
        config = json.loads((d / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        config = {}
    for key in ("model", "provider"):
        if isinstance(config, dict) and isinstance(config.get(key), str) and config[key]:
            yield s, f":session/{key}", text(config[key])

    turn, reply, files, n, k = None, None, set(), 0, 0
    for entry in export.timeline(d):
        kind = entry["kind"]
        if kind == "user":
            if turn and reply:
                yield turn, ":turn/reply", text(reply)
            n, k, reply, files = n + 1, 0, None, set()
            turn = f"otto/turn/{sid}/{n}"
            yield turn, ":turn/session", identity(s)
            yield turn, ":turn/n", str(n)
            yield turn, ":turn/prompt", text(entry["text"])
            if _number(entry.get("ts")):
                yield turn, ":turn/at", instant(datetime.fromtimestamp(entry["ts"], timezone.utc))
        elif turn is None:
            continue
        elif kind in ("assistant", "finish"):
            reply = entry.get("text") or entry.get("summary") or reply
        elif kind == "bash":
            k += 1
            c, result = f"otto/command/{sid}/{n}/{k}", entry.get("result") or {}
            yield c, ":command/turn", identity(turn)
            if isinstance(entry["args"].get("command"), str):
                yield c, ":command/text", text(entry["args"]["command"], COMMAND)
            if isinstance(result.get("exit_code"), int) and not isinstance(result["exit_code"], bool):
                yield c, ":command/exit", str(result["exit_code"])
            if isinstance(result.get("killed"), bool):
                yield c, ":command/killed", "true" if result["killed"] else "false"
            if _number(result.get("duration_s")):
                yield c, ":command/seconds", repr(float(result["duration_s"]))
            if _number(result.get("ts")):
                yield c, ":command/at", instant(datetime.fromtimestamp(result["ts"], timezone.utc))
            output = export.bash_output(entry) if result else ""
            if output:
                yield c, ":command/output", text(output, OUTPUT, end=True)
        elif kind == "changes":
            for changed in entry.get("files") or []:
                path = changed.get("path") if isinstance(changed, dict) else None
                if isinstance(path, str) and path not in files:
                    files.add(path)
                    yield turn, ":turn/file", text(path)
        elif kind == "turn_end" and isinstance(entry.get("status"), str):
            yield turn, ":turn/status", text(entry["status"])
    if turn and reply:
        yield turn, ":turn/reply", text(reply)


def export_edn(dirs: Iterable[Path]) -> str:
    """A janus dump of *dirs*, one datom per line, all in one transaction."""
    lines = [f"[{identity(seed)} {attribute} {value} 1]" for d in dirs for seed, attribute, value in facts(d)]
    return "".join(line + "\n" for line in lines)
