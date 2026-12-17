"""Sessions exported as janus-datalog facts (`otto sessions export --edn`)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from otto import cli, datalog, session

DATOM = re.compile(r'^\[(#identity "[^"]{25}") (:[a-z]+/[a-z]+) (.*) 1\]$')


def facts(text):
    """{(entity, attribute): [values]} from an export; every line must be one datom."""
    found = {}
    for line in text.splitlines():
        m = DATOM.match(line)
        assert m, line
        found.setdefault((m[1], m[2]), []).append(m[3])
    return found


def saved(cwd, entries):
    d = session.create(cwd, interactive=True)
    (d / "log").mkdir(exist_ok=True)
    (d / ".state").mkdir(exist_ok=True)
    (d / ".state" / "meta.json").write_text(json.dumps({"turn": 1}))
    (d / "log" / "journal.jsonl").write_text("\n".join(json.dumps(e) for e in entries))
    return d


def test_identities_are_the_ones_janus_gives_the_same_seeds():
    # Written by janus-datalog v0.16.3 for `.add` lines with these seeds as entities, then read back with -export.
    assert datalog.identity("alice") == '#identity "@Hh0463I-4!Gw>uZAV+h:4}f]"'
    assert datalog.identity("otto/session/s1") == '#identity "><Ql>WskG13k>DkoJ64OS!w(z"'


def test_a_session_becomes_linked_turn_and_command_facts(tmp_path):
    output = tmp_path / "output.txt"
    output.write_text("$ make test\n" + "x" * 5000 + "\nFAILED 2 tests\n")
    d = saved(tmp_path, [
        {"kind": "user", "text": 'fix "login"\n\tplease', "ts": 1797500000.5},
        {"kind": "assistant", "text": "Looking."},
        {"kind": "tool_call", "tool": "bash", "args": json.dumps({"command": "make test"})},
        {"kind": "tool_result", "tool": "bash", "exit_code": 2, "killed": False, "duration_s": 1.5,
         "output": str(output)},
        {"kind": "changes", "files": [{"path": "src/login.py", "status": "M"}, {"path": "src/login.py"}]},
        {"kind": "assistant", "text": "Fixed the login check."},
        {"kind": "turn_end", "status": "replied"},
        {"kind": "user", "text": "undo that"},
        {"kind": "rewind", "users": 1},
    ])
    found = facts(datalog.export_edn([d]))
    s, t, c = (datalog.identity(f"otto/{seed}")
               for seed in (f"session/{d.name}", f"turn/{d.name}/1", f"command/{d.name}/1/1"))
    assert found[s, ":session/id"] == [f'"{d.name}"'] and found[s, ":session/cwd"] == [f'"{tmp_path}"']
    assert found[t, ":turn/session"] == [s] and found[t, ":turn/n"] == ["1"]
    assert found[t, ":turn/prompt"] == ['"fix \\"login\\"\\n\\tplease"']
    assert found[t, ":turn/at"] == ['#inst "2026-12-17T09:33:20.500Z"']
    assert found[t, ":turn/reply"] == ['"Fixed the login check."']           # the answer, not the progress note
    assert found[t, ":turn/file"] == ['"src/login.py"'] and found[t, ":turn/status"] == ['"replied"']
    assert found[c, ":command/turn"] == [t] and found[c, ":command/text"] == ['"make test"']
    assert found[c, ":command/exit"] == ["2"] and found[c, ":command/killed"] == ["false"]
    assert found[c, ":command/seconds"] == ["1.5"]
    tail = found[c, ":command/output"][0]                                     # the end, where the failure is
    assert tail.startswith('"…x') and tail.endswith('\\nFAILED 2 tests\\n"') and len(tail) < datalog.OUTPUT + 10
    assert (datalog.identity(f"otto/turn/{d.name}/2"), ":turn/n") not in found  # taken back by the rewind


def test_the_command_line_exports_this_folder_everywhere_or_one_session(tmp_path, monkeypatch, capsys):
    here, there = tmp_path / "here", tmp_path / "there"
    here.mkdir()
    there.mkdir()
    a, b = saved(here, [{"kind": "user", "text": "a"}]), saved(there, [{"kind": "user", "text": "b"}])
    monkeypatch.chdir(here)

    def exported(*args):
        assert cli.main(["sessions", "export", "--edn", *args]) == 0
        return {v.strip('"') for (_, attr), values in facts(capsys.readouterr().out).items()
                if attr == ":session/id" for v in values}
    assert exported() == {a.name} and exported("--all") == {a.name, b.name} and exported(b.name) == {b.name}
    dump = tmp_path / "sessions.edn"
    assert cli.main(["sessions", "export", "--edn", "--all", "-o", str(dump)]) == 0
    assert "Exported 2 sessions" in capsys.readouterr().out and facts(dump.read_text())


@pytest.mark.skipif(not shutil.which("datalog"), reason="janus-datalog's datalog command is not installed")
def test_janus_queries_the_export_directly(tmp_path):
    d = saved(tmp_path, [{"kind": "user", "text": 'say "hi"'},
                         {"kind": "tool_call", "tool": "bash", "args": json.dumps({"command": "false"})},
                         {"kind": "tool_result", "tool": "bash", "exit_code": 1}])
    dump = tmp_path / "session.edn"
    dump.write_text(datalog.export_edn([d]))
    query = "[:find ?prompt ?exit :where [?t :turn/prompt ?prompt] [?c :command/turn ?t] [?c :command/exit ?exit]]"
    ran = subprocess.run(["datalog", "-db", str(dump), "-query", query], capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0 and re.search(r'\| say "hi" \| 1 +\|', ran.stdout), ran.stdout + ran.stderr
