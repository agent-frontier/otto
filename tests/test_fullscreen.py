"""The interactive session as a person runs it: its own process on a full screen in a pseudo-terminal."""
from __future__ import annotations

import json
import re
import time

import pytest

from fakes import FakeResponses, say
from otto import session
from pty_driver import Pty, environment


@pytest.fixture
def started(tmp_path, isolated_home):
    work = tmp_path / "work"
    work.mkdir()
    srv = FakeResponses([[say("hello " * 60)]])
    session.save_setting("api_base", srv.url)
    session.set_trust(work, True)
    term = Pty([], work, environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-test"))
    try:
        yield term
    finally:
        term.close()
        srv.close()


def test_quitting_gives_the_terminal_back_as_it_was(started):
    # Left as the full screen sets them, the shell afterwards cuts every long line at the edge (no wrapping) or
    # prints mouse movements as text.
    started.wait_for("Ask anything")
    started.send("hi\r")
    started.wait_for("Worked for")                         # Ctrl-D quits only once the turn is over
    started.send("\x04")
    assert started.wait_exit() == 0
    assert started.mode(1049) is False                      # the alternate screen is left
    assert started.mode(7) is True                          # lines wrap again
    assert started.mode(25) is not False                    # the cursor shows
    for mouse in (1000, 1003, 1006):
        assert started.mode(mouse) is not True
    assert started.mode(2004) is not True                   # bracketed paste is off
    assert "Session saved" in started.text and "--resume " in started.text
    # what was said stays in the scrollback, written out once the alternate screen is gone
    after = re.sub(r"\x1b\[[0-9;?]*[@-~]", "", started.raw.rsplit("\x1b[?1049l", 1)[-1])
    assert "› hi" in after and "hello hello" in after and after.index("hello") < after.index("Session saved")


def updating(tmp_path, isolated_home, step: str) -> tuple[Pty, FakeResponses]:
    """A session whose installer is *step*, and whose installed build is what the file `build` says."""
    work, site = tmp_path / "work", tmp_path / "site"
    work.mkdir()
    site.mkdir()
    build = tmp_path / "build"
    build.write_text("1")
    (site / "sitecustomize.py").write_text(
        "from pathlib import Path\nfrom otto import cli\n"
        f"cli.update_steps = lambda *a: [['sh', '-c', {step.format(build=build)!r}]]\n"
        f"cli.installed_build = lambda: ('9.' + Path({str(build)!r}).read_text().strip(), '')\n")
    def answer(body):                                      # by content: a request for a title comes in between
        return [say("second answer" if "again" in json.dumps(body["input"][-1]) else "first answer")]

    srv = FakeResponses([answer] * 6)
    session.save_setting("api_base", srv.url)
    session.set_trust(work, True)
    env = environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-test")
    env["PYTHONPATH"] = f"{site}:{env['PYTHONPATH']}"
    return Pty([], work, env), srv


def test_update_restarts_in_the_same_session(tmp_path, isolated_home):
    term, srv = updating(tmp_path, isolated_home, "echo 2 > {build}")
    try:
        term.wait_for("Ask anything")
        term.send("hi\r")
        term.wait_for("Worked for")
        term.send("/update\r")
        term.wait_for("Updated Otto 9.1 to 9.2")
        term.wait_for("Session saved")
        before = len(term.raw)
        end = time.time() + 20
        while "first answer" not in term.raw[before:] and time.time() < end:    # the new process draws the session
            time.sleep(0.05)
        time.sleep(0.5)
        term.send("again\r")
        term.wait_for("second answer")
        assert "first answer" in json.dumps(srv.requests[-1])                    # the conversation went on
        assert len([d for d in session.sessions_dir().iterdir() if d.is_dir()]) == 1
        term.send("\x04")
        assert term.wait_exit() == 0
        assert term.mode(1049) is False and term.mode(7) is True
    finally:
        term.close()
        srv.close()


@pytest.mark.parametrize("step, words", [("true", "already the newest"), ("echo no network; exit 1", "update failed")])
def test_an_update_that_changes_nothing_leaves_the_session_running(tmp_path, isolated_home, step, words):
    term, srv = updating(tmp_path, isolated_home, step)
    try:
        term.wait_for("Ask anything")
        term.send("/update\r")
        term.wait_for(words)
        assert "Session saved" not in term.text
        term.send("hi\r")
        term.wait_for("first answer")
    finally:
        term.close()
        srv.close()


def test_shortcuts_can_be_paged_in_a_small_terminal(tmp_path, isolated_home):
    session.set_trust(tmp_path, True)
    session.save_setting("auth", "none")
    session.save_setting("api_base", "http://127.0.0.1:1")
    session.save_setting("theme", "dark")
    term = Pty([], tmp_path, environment(tmp_path, isolated_home), cols=40, rows=12)
    try:
        term.wait_for("Ask anything")
        # A full redraw makes text contiguous in the PTY stream instead of cursor-positioned patches.
        term.send("?\x0c")
        term.wait_for("1/3 · ↑↓ more · esc close")
        term.send("\x1b[6~\x0c")
        term.wait_for("2/3")
        term.send("\x1b[B\x0c")
        term.wait_for("3/3")
        term.wait_for("ctrl+d")
        term.send("\x1b")
        term.send("\x04")
        assert term.wait_exit() == 0
        assert term.mode(1049) is False and term.mode(7) is True
    finally:
        term.close()


def test_small_terminal_setup_reaches_every_choice_and_shows_how_to_cancel(tmp_path, isolated_home):
    session.set_trust(tmp_path, True)
    session.save_setting("theme", "dark")
    term = Pty([], tmp_path, environment(tmp_path, isolated_home), cols=40, rows=12)
    try:
        term.wait_for("Set up Otto")
        term.wait_for("esc cancel")
        term.send("\x1b[B" * 3)
        term.wait_for("❯ Another service")
        term.send("\x1b")
        term.wait_for("Ask anything")
        term.send("\x04")
        assert term.wait_exit() == 0 and "Traceback" not in term.text
    finally:
        term.close()


def test_a_task_after_otto_is_the_first_message(tmp_path, isolated_home):
    # `otto "fix the test"`, as `claude "..."` starts: the session opens and the message is sent at once.
    work = tmp_path / "work"
    work.mkdir()
    srv = FakeResponses([[say("on it")]])
    session.save_setting("api_base", srv.url)
    session.set_trust(work, True)
    term = Pty(["--effort", "low", "fix the failing test"], work,
               environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-test"))
    try:
        term.wait_for("on it")
        term.wait_for("Worked for")
        term.wait_for("Ask anything")
        term.send("\x04")
        assert term.wait_exit() == 0
    finally:
        term.close()
        srv.close()
    sent = srv.requests[0]["input"][0]["content"][0]["text"]
    assert sent.endswith("fix the failing test") and srv.requests[0]["reasoning"]["effort"] == "low"


@pytest.mark.parametrize("argv, rest, first", [
    (["fix it"], [], "fix it"),
    (["--model", "m", "fix it"], ["--model", "m"], "fix it"),
    (["-c", "go on"], ["-c"], "go on"),
    (["sessions", "--all"], ["sessions", "--all"], None),
    (["--resume", "2026"], ["--resume", "2026"], None),
    (["-p", "task"], ["-p", "task"], None),
])
def test_the_first_word_that_is_no_command_is_the_message(argv, rest, first):
    from otto import cli
    assert cli.first_message(argv, {"sessions", "login", "web"}) == (rest, first)
