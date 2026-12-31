"""/review-commit: a commit reviewed by a new session, in a process of its own."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

from fakes import FakeResponses, call, say
from otto import session, workbench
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
        wait_until(lambda: "The model will see the report" in drv.out, what="the report")
        first = git(repo, "rev-parse", "HEAD~1")
        review = next(json.dumps(b) for b in srv.requests if is_review(b))
        assert first in review and "in particular: the locking" in review
        assert "my secret plan" not in review and '"model": "picked-model"' in review
        assert "a.txt:1 is wrong" in drv.out and "written again during the review" not in drv.out
        assert drv.app.turns_started == 1                       # shared, not sent: no turn nobody asked for
        drv.turn("fix those")
        told = json.dumps(srv.requests[-1])
        assert "CHANGES-REQUESTED" in told and "my secret plan" in told and first in told
    finally:
        drv.quit()
        srv.close()


@pytest.mark.parametrize("act", ["echo hi > stray.txt", "echo lost > a.txt", "echo lost > notes.txt",
                                 "echo lost > nested/w.txt", "git add notes.txt", "git tag new", "git stash -q",
                                 "git branch -f other HEAD~1", "git checkout -q other"])
def test_a_reviewer_that_changes_something_is_reported(repo, act):
    git(repo, "branch", "other")
    (repo / "a.txt").write_text("my uncommitted work\n")
    (repo / "notes.txt").write_text("my untracked notes\n")
    (repo / "nested").mkdir()
    git(repo / "nested", "init", "-q")
    (repo / "nested" / "w.txt").write_text("work in a repository of its own\n")

    def answer(body):
        if "function_call_output" not in json.dumps(body["input"]):
            return [call("bash", 1, command=act, description="x")]
        return [say("PASS")]
    drv, srv = start(repo, answer)
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The model will see the report" in drv.out, what="the report")
        assert "written again during the review" in drv.out
    finally:
        drv.quit()
        srv.close()


@pytest.fixture
def nested(repo, tmp_path):
    """A repository with a submodule and an untracked repository inside, both with a commit."""
    for path in (tmp_path / "lib", repo / "own"):
        path.mkdir()
        git(path, "init", "-q")
        git(path, "config", "user.name", "t")
        git(path, "config", "user.email", "t@example.com")
        (path / "w.txt").write_text("w\n")
        (path / ".gitignore").write_text("*.pyc\n")
        git(path, "add", ".")
        git(path, "commit", "-qm", "one")
    git(repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(tmp_path / "lib"), "sub")
    git(repo, "commit", "-qm", "sub")
    for path in (repo / "sub", repo / "own"):
        (path / "notes.txt").write_text("untracked work\n")
    return repo


@pytest.mark.parametrize("inner", ["sub", "own"])
def test_a_snapshot_sees_into_repositories_inside(nested, inner):
    path, before = nested / inner, workbench.snapshot(nested)

    def changed():
        return set(workbench.changes(before, workbench.snapshot(nested)))
    (path / "x.pyc").write_text("ignored")
    assert not changed()
    git(path, "branch", "new")
    assert changed() == {f"branches or tags in {inner}/"}
    git(path, "branch", "-D", "new")
    (path / "notes.txt").write_text("lost\n")
    assert changed() == {f"{inner}/notes.txt"}
    before = workbench.snapshot(nested)
    git(path, "add", "notes.txt")
    assert f"the index in {inner}/" in changed()


def test_a_submodule_set_to_be_ignored_is_still_looked_into(nested):
    git(nested, "config", "submodule.sub.ignore", "all")
    before = workbench.snapshot(nested)
    (nested / "sub" / "w.txt").write_text("changed\n")
    assert workbench.changes(before, workbench.snapshot(nested)) == ["sub/w.txt"]


def test_a_clean_repository_inside_is_found_from_the_index(nested):
    (nested / "sub" / "notes.txt").unlink()
    (nested / "own" / "notes.txt").unlink()
    git(nested, "add", "own")                                    # a gitlink that .gitmodules does not name
    git(nested, "commit", "-qm", "own")
    before = workbench.snapshot(nested)
    for inner in ("sub", "own"):
        git(nested / inner, "branch", "new")
    assert workbench.changes(before, workbench.snapshot(nested)) == ["branches or tags in own/",
                                                                     "branches or tags in sub/"]


def test_a_snapshot_runs_no_filter_of_a_submodule(nested, tmp_path):
    ran, sub = tmp_path / "ran", nested / "sub"
    (sub / ".gitattributes").write_text("*.txt filter=own\n")
    git(sub, "config", "filter.own.clean", f"touch '{ran}'; cat")
    os.utime(sub / "w.txt", (1, 1))
    workbench.snapshot(nested)
    assert not ran.exists()


def test_a_snapshot_sees_what_status_does_not_tell(repo):
    for text in ("three\n", "four\n"):
        (repo / "a.txt").write_text(text)
        git(repo, "stash", "-q")
    (repo / "HEAD").write_text("a file, not the revision\n")
    (repo / "later.txt").write_text("x\n")
    before = workbench.snapshot(repo)
    git(repo, "stash", "drop", "-q", "stash@{1}")
    assert workbench.changes(before, workbench.snapshot(repo)) == ["stashes"]
    before = workbench.snapshot(repo)
    git(repo, "add", "-N", "later.txt")
    assert workbench.changes(before, workbench.snapshot(repo)) == ["the index"]
    git(repo, "update-index", "--skip-worktree", "a.txt")
    before = workbench.snapshot(repo)
    (repo / "a.txt").write_text("a local edit\n")
    for i in range(10):
        (repo / f"A{i}.txt").write_text("x")
    git(repo, "branch", "new")
    changed = workbench.changes(before, workbench.snapshot(repo))
    assert changed[0] == "branches or tags" and "a.txt" in changed


def test_a_snapshot_sees_a_deletion_that_looks_like_a_rename(repo):
    (repo / "b.txt").write_text((repo / "a.txt").read_text())
    git(repo, "add", "b.txt")
    before = workbench.snapshot(repo)
    (repo / "a.txt").unlink()
    assert workbench.changes(before, workbench.snapshot(repo)) == ["a.txt"]


def test_a_snapshot_sees_a_file_assumed_to_be_unchanged(repo):
    git(repo, "update-index", "--assume-unchanged", "a.txt")
    before = workbench.snapshot(repo)
    (repo / "a.txt").write_text("a local edit\n")
    assert workbench.changes(before, workbench.snapshot(repo)) == ["a.txt"]


def test_a_snapshot_sees_a_stash_without_a_reflog(repo):
    (repo / "a.txt").write_text("three\n")
    git(repo, "stash", "-q")
    git(repo, "reflog", "expire", "--expire=all", "--all")
    before = workbench.snapshot(repo)
    git(repo, "update-ref", "-d", "refs/stash")
    assert workbench.changes(before, workbench.snapshot(repo)) == ["stashes"]


def test_marking_a_file_as_unchanged_is_a_change_of_the_index(repo):
    before = workbench.snapshot(repo)
    git(repo, "update-index", "--assume-unchanged", "a.txt")
    assert "the index" in workbench.changes(before, workbench.snapshot(repo))


def test_a_clean_file_written_again_is_seen(repo):
    path = repo / "a.txt"
    os.utime(path, (1, 1))
    for text in ("TWO\n", "TWO\n"):                              # as long as before, then the same contents
        before = workbench.snapshot(repo)
        path.write_text(text)
        assert workbench.changes(before, workbench.snapshot(repo)) == ["a.txt"]
        os.utime(path, (1, 1))


@pytest.mark.skipif(sys.platform == "win32", reason="ctime is the time of creation there")
def test_a_file_changed_with_its_old_time_put_back_is_seen(repo):
    path = repo / "a.txt"
    st, before = path.stat(), workbench.snapshot(repo)
    path.write_text("TWO\n")
    os.utime(path, ns=(st.st_atime_ns, st.st_mtime_ns))
    assert workbench.changes(before, workbench.snapshot(repo)) == ["a.txt"]


def test_a_clean_file_replaced_by_a_directory_is_seen(repo):
    before = workbench.snapshot(repo)
    (repo / "a.txt").unlink()
    (repo / "a.txt").mkdir()
    assert workbench.changes(before, workbench.snapshot(repo)) == ["a.txt"]


def test_a_snapshot_runs_no_filter_and_a_refreshed_index_is_no_change(repo, tmp_path):
    ran = tmp_path / "ran"
    (repo / ".gitattributes").write_text("*.txt filter=a=b\n")
    git(repo, "config", "filter.a=b.clean", f"touch '{ran}'; cat")
    os.utime(repo / "a.txt", (1, 1))
    before = workbench.snapshot(repo)
    assert not ran.exists()
    git(repo, "status")
    assert workbench.changes(before, workbench.snapshot(repo)) == []


@pytest.mark.skipif(sys.platform == "win32", reason="needs symbolic links")
def test_a_link_that_cannot_be_followed_does_not_stop_the_snapshot(repo):
    (repo / "clean").symlink_to("x" * 300)
    git(repo, "add", "clean")
    git(repo, "commit", "-qm", "link")
    (repo / "new").symlink_to("y" * 300)
    before = workbench.snapshot(repo)
    (repo / "new").unlink()
    assert workbench.changes(before, workbench.snapshot(repo)) == ["new"]


def test_exact_output_is_neither_cut_nor_changed(tmp_path):
    code = "import sys; sys.stdout.buffer.write(b'a\\r' + b'x' * 1_000_001 + b'\\xe9')"
    out = workbench.run(tmp_path, [sys.executable, "-c", code], exact=True)
    assert out[:2] == "a\r" and len(out) == 1_000_004 and os.fsencode(out[-1]) == b"\xe9"


@pytest.mark.skipif(sys.platform != "linux", reason="the file system takes only Unicode names")
@pytest.mark.parametrize("name", [b"caf\xe9.txt", b"caf\r.txt"])
def test_a_snapshot_sees_a_file_with_an_unusual_name(repo, name):
    path = os.fsencode(repo) + b"/" + name
    with open(path, "wb") as f:
        f.write(b"work")
    before = workbench.snapshot(repo)
    with open(path, "wb"):
        pass
    assert workbench.changes(before, workbench.snapshot(repo)) == ["caf?.txt"]


def test_a_snapshot_of_a_repository_without_a_commit(tmp_path):
    git(tmp_path, "init", "-q")
    (tmp_path / "a.txt").write_text("a\n")
    git(tmp_path, "add", "a.txt")
    before = workbench.snapshot(tmp_path)
    (tmp_path / "a.txt").write_text("lost it\n")
    assert workbench.changes(before, workbench.snapshot(tmp_path)) == ["a.txt"]


def test_a_review_goes_on_without_the_check_when_the_state_cannot_be_read(repo, monkeypatch):
    def fail(root):
        raise workbench.WorkbenchError("no luck")
    monkeypatch.setattr(workbench, "snapshot", fail)
    drv, srv = start(repo, lambda body: [say("PASS")])
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The model will see the report" in drv.out, what="the report")
        assert "no luck" in drv.out and "written again during the review" not in drv.out
    finally:
        drv.quit()
        srv.close()


def test_uncommitted_work_left_alone_is_not_reported_and_a_missing_verdict_is(repo):
    (repo / "a.txt").write_text("my uncommitted work\n")
    drv, srv = start(repo, lambda body: [say("looks fine to me")])
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The model will see the report" in drv.out, what="the report")
        assert "written again during the review" not in drv.out and "does not end in a verdict" in drv.out
    finally:
        drv.quit()
        srv.close()


def test_a_review_cut_short_by_a_limit_is_not_a_report(repo, monkeypatch):
    drv, srv = start(repo, lambda body: [call("bash", len(srv.requests), command="git checkout -q -- a.txt",
                                                  description="x")])
    (repo / "a.txt").write_text("my uncommitted work\n")
    create = session.create
    monkeypatch.setattr(session, "create", lambda cwd, *, interactive, overrides=None, **more: create(
        cwd, interactive=interactive, overrides={**(overrides or {}), "max_turns": 1}, **more))
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The review did not finish" in drv.out, what="the refusal")
        assert "written again during the review: a.txt" in " ".join(drv.out.split())
        assert "stopped_max_turns" in drv.out and "The model will see" not in drv.out
    finally:
        drv.quit()
        srv.close()


def test_a_merge_is_shown_against_its_first_parent_and_a_focus_may_start_on_a_new_line(repo):
    git(repo, "checkout", "-qb", "side", "HEAD~1")
    (repo / "b.txt").write_text("b\n")
    git(repo, "add", "b.txt")
    git(repo, "commit", "-qm", "b")
    git(repo, "merge", "-q", "--no-edit", "-")
    drv, srv = start(repo, lambda body: [say("PASS")])
    try:
        drv.app.command("/review-commit\nHEAD\nthe locking")
        sent, sha = json.dumps(srv.requests[0]["input"]), git(repo, "rev-parse", "HEAD")
        assert f"git diff {sha}^1 {sha}" in sent and "in particular: the locking" in sent
    finally:
        drv.quit()
        srv.close()


def test_it_uses_this_session_s_connection_and_trust(repo):
    (repo / "AGENTS.md").write_text("RULE-OF-THE-PROJECT\n")
    session.set_trust(repo, False)
    srv = FakeResponses([lambda body: [say("PASS")]] * 3)
    d = session.create(repo, interactive=True, overrides={"api_base": srv.url, "api_key_env": "OPENAI_API_KEY"})
    session.save_setting("api_base", "http://127.0.0.1:9/v1")              # what a new session would use
    drv = Driver(d, repo)
    try:
        drv.send("/review-commit\r")
        wait_until(lambda: "The model will see the report" in drv.out, what="the report")
        assert "RULE-OF-THE-PROJECT" not in json.dumps(srv.requests)
    finally:
        drv.quit()
        srv.close()


def test_the_menu_offers_review_before_review_commit(repo):
    drv, srv = start(repo, lambda body: [say("ok")])
    try:
        for typed in ("/rev", "/review"):
            drv.turn(typed)
        assert "Review my uncommitted changes" in json.dumps(srv.requests[0]["input"])
        assert len(srv.requests) == 2 and "in a new session" not in drv.out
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
    command = f"echo lost > a.txt; echo $$ > {pid}; sleep 60; true"
    srv = FakeResponses([lambda body: [call("bash", 1, command=command, description="x")]] * 3)
    session.save_setting("api_base", srv.url)
    term = Pty([], repo, environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-test"))
    try:
        term.wait_for("Ask anything")
        term.send("/review-commit\r")
        wait_until(lambda: pid.exists() and pid.read_text().strip(), what="the reviewer's command")
        term.send("\x1b")
        term.wait_for("Review stopped")
        assert "written again during the review" in term.raw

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


def test_sigterm_ends_a_headless_run_and_its_command(repo, tmp_path, isolated_home):
    pid = tmp_path / "pid"
    srv = FakeResponses([[call("bash", 1, command=f"echo $$ > {pid}; sleep 60; true", description="x")]])
    session.save_setting("api_base", srv.url)
    proc = subprocess.Popen([sys.executable, "-m", "otto", "-p", "go"], cwd=repo, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, env=environment(tmp_path, isolated_home, OPENAI_API_KEY="sk-t"))
    try:
        wait_until(lambda: pid.exists() and pid.read_text().strip(), what="the command")
        proc.terminate()
        assert proc.wait(15) == 130
        with pytest.raises(ProcessLookupError):
            os.kill(int(pid.read_text()), 0)
    finally:
        proc.kill()
        srv.close()
