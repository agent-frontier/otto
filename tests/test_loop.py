"""otto loop and /loop: new sessions on one goal until a command, or a separate reviewer, says it is done."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time

import pytest

from fakes import FakeResponses, call, say
from otto import loop, session
from repl_driver import Driver, wait_until


def git(repo, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", *who, *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q")
    (work / "a.txt").write_text("one\n")
    git(work, "add", "a.txt")
    git(work, "commit", "-qm", "one")
    session.set_trust(work, True)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    return work


def serve(answer):
    srv = FakeResponses([answer] * 40)
    session.save_setting("api_base", srv.url)
    return srv


def ran(body) -> bool:
    return any(i.get("type") == "function_call_output" for i in body["input"])


def asked(body) -> str:
    return json.dumps(body["input"])


def run(repo, *args, **kw):
    return subprocess.run([sys.executable, "-m", "otto", "loop", *args], cwd=repo, capture_output=True, text=True,
                          timeout=60, stdin=subprocess.DEVNULL, **kw)


def worker(command):
    """Each session runs *command* once, then ends."""
    k = iter(range(1000))
    return lambda body: [say("My secret account of it")] if ran(body) else [call("bash", next(k), command=command)]


def first_requests(srv):
    return [asked(b) for b in srv.requests if not ran(b)]


def test_new_sessions_go_on_until_the_check_passes(repo):
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(repo, "--check", "echo only $(wc -l < count.txt) lines; test $(wc -l < count.txt) = 3", "three lines")
        assert got.returncode == 0, got.stdout + got.stderr
        assert "done after 3 attempts: the check passes" in got.stdout
        tries = first_requests(srv)
        assert len(tries) == 3 and all("three lines" in t and "notes.md" in t for t in tries)
        assert "only 2 lines" in tries[2] and "only 1 lines" not in tries[2]      # the last evidence, not all of it
        assert "My secret account" not in tries[2]                                # and no conversation
    finally:
        srv.close()


def test_a_model_that_says_done_does_not_end_the_loop(repo):
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(repo, "--check", "echo nope; false", "--max", "3", "a goal")
        assert got.returncode == 1 and "not done after 3 attempts" in got.stdout and "nope" in got.stdout
        assert len(first_requests(srv)) == 3
    finally:
        srv.close()


def test_attempts_that_change_nothing_stop_it_early(repo):
    srv = serve(worker("true"))
    try:
        got = run(repo, "--check", "false", "a goal")
        assert got.returncode == 1 and "2 attempts in a row changed no file" in got.stdout
        assert len(first_requests(srv)) == 2
    finally:
        srv.close()


def test_a_check_that_passes_already_costs_nothing(repo):
    srv = serve(worker("true"))
    try:
        got = run(repo, "--check", "true", "a goal")
        assert got.returncode == 0 and "passes already" in got.stdout and not srv.requests
    finally:
        srv.close()


@pytest.mark.parametrize("args", [["a goal"], ["--check", "true"], ["--check", "false", "--max", "0", "a goal"],
                                  ["--resume", "../../x"]])
def test_what_cannot_start_starts_nothing(repo, args, isolated_home):
    got = run(repo, *args)
    assert got.returncode == 2 and got.stderr.strip() and not loop.folder().exists()


def reviewed(verdicts, act="true"):
    k, left = iter(range(1000)), iter(verdicts)

    def answer(body):
        if "did not do the work" in asked(body):
            return [say(next(left))] if ran(body) else [call("bash", next(k), command=act)]
        return [say("done")] if ran(body) else [call("bash", next(k), command="echo x >> count.txt")]
    return answer


def test_a_reviewer_s_findings_reach_the_next_attempt(repo):
    srv = serve(reviewed(["count.txt:1 is wrong\n\nCHANGES-REQUESTED", "fine\n\n**PASS**"]))
    try:
        got = run(repo, "--review", "a goal")
        assert got.returncode == 0 and "after 2 attempts: a separate session accepted it" in got.stdout
        tries = [t for t in first_requests(srv) if "did not do the work" not in t]
        assert len(tries) == 2 and "count.txt:1 is wrong" in tries[1]
        assert git(repo, "rev-parse", "HEAD") in next(t for t in first_requests(srv) if "did not do the work" in t)
    finally:
        srv.close()


def test_the_pass_of_a_reviewer_that_changed_files_does_not_count(repo):
    srv = serve(reviewed(["PASS"] * 3, act="echo y >> a.txt"))
    try:
        got = run(repo, "--review", "--max", "1", "a goal")
        assert got.returncode == 1 and "its verdict does not count" in got.stdout
    finally:
        srv.close()


def test_a_loop_is_resumed_where_it_stopped(repo):
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(repo, "--check", "test $(wc -l < count.txt) = 2", "--max", "1", "--model", "picked-model", "a goal")
        assert got.returncode == 1
        name = got.stdout.split("otto loop --resume ")[1].split()[0]
        got = run(repo.parent, "--resume", name)                 # from elsewhere: it knows its folder
        assert got.returncode == 0 and "done after 2 attempts" in got.stdout
        assert '"model": "picked-model"' in json.dumps(srv.requests[-1])
        assert run(repo, "--resume", name, "another goal").returncode == 2
    finally:
        srv.close()


def test_sigterm_stops_the_attempt_and_the_command_it_runs(repo, tmp_path):
    srv = serve(worker(f"echo $$ > {tmp_path}/pid; sleep 60"))
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--check", "false", "a goal"], cwd=repo,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        wait_until(lambda: (tmp_path / "pid").exists() and (tmp_path / "pid").read_text().strip(), what="the command")
        time.sleep(0.3)
        proc.send_signal(signal.SIGTERM)
        out, _ = proc.communicate(timeout=20)
        assert proc.returncode == 130 and "stopped by you" in out and "otto loop --resume" in out
        assert len(first_requests(srv)) == 1
        with pytest.raises(ProcessLookupError):
            os.kill(int((tmp_path / "pid").read_text()), 0)
    finally:
        proc.kill()
        srv.close()


def test_the_slash_command_uses_this_session_and_tells_it_the_result(repo):
    srv = serve(worker("echo x >> count.txt"))
    drv = Driver(session.create(repo, interactive=True, overrides={"model": "picked-model"}), repo)
    try:
        drv.send("/loop --check 'test -s count.txt' fix what's \"broken\"\r")
        wait_until(lambda: "The model will see how it ended" in drv.out, what="the result")
        tries = first_requests(srv)
        assert len(tries) == 1 and "fix what's" in tries[0] and '"model": "picked-model"' in json.dumps(srv.requests[0])
        assert drv.app.turns_started == 0
        drv.turn("so?")
        assert "done after 1 attempt: the check passes" in asked(srv.requests[-1] if not ran(srv.requests[-1])
                                                                 else srv.requests[-2])
    finally:
        srv.close()


@pytest.mark.parametrize("line, options, goal", [
    ("--check 'make test' it's broken", ["--check=make test"], "it's broken"),
    ('--max 3 --check="a \'b\'" --review go', ["--max=3", "--check=a 'b'", "--review"], "go"),
    ("--reviewer goal", [], "--reviewer goal"),
    ("--review", ["--review"], ""),
    ("a goal --max 3", [], "a goal --max 3"),
])
def test_the_line_is_split_into_options_and_the_goal_as_typed(line, options, goal):
    assert loop.split_line(line) == (options, goal)
