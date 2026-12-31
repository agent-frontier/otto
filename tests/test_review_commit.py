"""/review-commit: a commit reviewed by a new session, in a process of its own."""
from __future__ import annotations

import json
import os
import subprocess
import time

import pytest

from fakes import FakeResponses, call, say
from otto import session
from pty_driver import Pty, environment
from repl_driver import Driver, wait_until


def git(repo, *args):
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
    return subprocess.run(["git", *who, *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q")
    for text in ("one", "two"):
        (work / "a.txt").write_text(text + "\n")
        git(work, "add", "a.txt")
        git(work, "commit", "-qm", text)
    session.set_trust(work, True)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    return work


def is_review(body) -> bool:
    return "who did not write it" in json.dumps(body["input"]) and "I had a separate" not in json.dumps(body["input"])


def start(repo, answer, **overrides):
    srv = FakeResponses([answer] * 12)
    session.save_setting("api_base", srv.url)
    return Driver(session.create(repo, interactive=True, overrides=overrides), repo), srv


def test_the_reviewer_is_new_and_its_report_is_shared(repo):
    def answer(body):
        return [say("a.txt:1 is wrong\n\nCHANGES-REQUESTED" if is_review(body) else "noted")]
    drv, srv = start(repo, answer, model="picked-model")
    try:
        drv.turn("my secret plan")
        drv.send("/review-commit HEAD~1 the locking\r")
        wait_until(lambda: "The model will see this output" in drv.out, what="the report")
        first = git(repo, "rev-parse", "HEAD~1")
        review = next(json.dumps(b) for b in srv.requests if is_review(b))
        assert first in review and "in particular: the locking" in review
        assert "my secret plan" not in review and '"model": "picked-model"' in review
        assert "a.txt:1 is wrong" in drv.out and "changed during the review" not in drv.out
        assert drv.app.turns_started == 1                       # shared, not sent: no turn nobody asked for
        drv.turn("fix those")
        told = json.dumps(srv.requests[-1])
        assert "CHANGES-REQUESTED" in told and "my secret plan" in told and first in told
    finally:
        drv.quit()
        srv.close()


def test_a_reviewer_that_edits_is_reported(repo):
    def answer(body):
        if is_review(body) and "function_call_output" not in json.dumps(body["input"]):
            return [call("bash", 1, command="echo hi > stray.txt", description="x")]
        return [say("PASS")]
    drv, srv = start(repo, answer)
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The model will see this output" in drv.out, what="the report")
        assert "changed during the review" in drv.out
    finally:
        drv.quit()
        srv.close()


@pytest.mark.parametrize("ref", ["nope", "--all", "HEAD:a.txt"])
def test_what_is_no_commit_starts_nothing(repo, ref):
    drv, srv = start(repo, lambda body: [say("x")])
    try:
        drv.send(f"/review-commit {ref}\r")
        wait_until(lambda: f"No commit {ref} here" in drv.out, what="the refusal")
        assert not srv.requests
    finally:
        drv.quit()
        srv.close()


def test_a_review_that_fails_shares_nothing(repo):
    drv, srv = start(repo, lambda body: [say("")])
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The review did not finish" in drv.out, 60, what="the failure")
        assert "The model will see" not in drv.out
    finally:
        drv.quit()
        srv.close()


def test_esc_stops_the_review_and_the_command_it_runs(repo, tmp_path, isolated_home):
    pid = tmp_path / "pid"
    command = f"echo $$ > {pid}; sleep 60; true"
    srv = FakeResponses([lambda body: [call("bash", 1, command=command, description="x")]] * 3)
    session.save_setting("api_base", srv.url)
    term = Pty([], repo, environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-test"))
    try:
        term.wait_for("Ask anything")
        term.send("/review-commit\r")
        wait_until(lambda: pid.exists() and pid.read_text().strip(), what="the reviewer's command")
        term.send("\x1b")
        term.wait_for("Review stopped")

        def gone():
            try:
                os.kill(int(pid.read_text()), 0)
            except ProcessLookupError:
                return True
            return False
        wait_until(gone, 10, what="the command to end")
        time.sleep(0.2)
        assert "The model will see" not in term.raw
    finally:
        term.close()
        srv.close()
