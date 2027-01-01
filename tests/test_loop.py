"""otto loop and /loop: new sessions on one goal until a command, or a separate reviewer, says it is done."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from fakes import FakeResponses, call, say
from otto import inputs, loop, session, ui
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
    ("--review", ["--review"], ""),
    ("a goal --max 3", [], "a goal --max 3"),
    (r"""--check "test \"$(cat a)\" = ok" go""", ['--check=test "$(cat a)" = ok'], "go"),
    (r"""--check "test -n \"\$(cat a)\" -a \`b\` '\x'" go""", ["--check=test -n \"$(cat a)\" -a `b` '\\x'"], "go"),
    (r"""--check 'echo it'\''s; false' go""", ["--check=echo it's; false"], "go"),
])
def test_the_line_is_split_into_options_and_the_goal_as_typed(line, options, goal):
    assert loop.split_line(line) == (options, goal)


@pytest.mark.parametrize("line", ["--reviewer goal", "--model x goal", "--check 'make test goal", "--check"])
def test_an_option_that_cannot_be_read_is_not_taken_for_the_goal(line):
    with pytest.raises(ValueError):
        loop.split_line(line)


def attempts(srv):
    return [t for t in first_requests(srv) if "did not do the work" not in t]


def reviews(srv):
    return [t for t in first_requests(srv) if "did not do the work" in t]


def test_a_check_that_leaves_something_running_fails_in_time(repo):
    srv = serve(worker("echo x >> count.txt"))
    try:
        t0 = time.time()
        got = run(repo, "--check", "echo started; sleep 50 & true", "--check-timeout", "0.01", "--max", "1", "a goal")
        assert got.returncode == 1 and "holds its output open" in got.stdout and time.time() - t0 < 30
        assert "started" in attempts(srv)[0]
    finally:
        srv.close()


def test_findings_outlive_a_passing_check_and_a_resume(repo):
    srv = serve(reviewed(["count.txt:1 is wrong\n\nCHANGES-REQUESTED", "PASS"]))
    try:
        got = run(repo, "--check", "test -s count.txt", "--review", "--max", "1", "--model", "picked-model", "a goal")
        assert got.returncode == 1 and "count.txt:1 is wrong" in got.stdout
        assert "test -s count.txt" in reviews(srv)[0]
        got = run(repo, "--resume", got.stdout.split("otto loop --resume ")[1].split()[0])
        assert got.returncode == 0 and "count.txt:1 is wrong" in attempts(srv)[1]
        assert {b["model"] for b in srv.requests} == {"picked-model"}
    finally:
        srv.close()


def test_a_loop_stopped_before_any_session_keeps_its_model(repo, tmp_path):
    srv = serve(worker("echo x >> count.txt"))
    args = [sys.executable, "-m", "otto", "loop", "--model", "picked-model", "--check",
            f"test -s count.txt && exit; echo $$ > {tmp_path}/pid; trap '' TERM; sleep 30; sleep 30", "a goal"]
    proc = subprocess.Popen(args, cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        wait_until(lambda: (tmp_path / "pid").exists() and (tmp_path / "pid").read_text().strip(), what="the check")
        proc.send_signal(signal.SIGTERM)
        out, _ = proc.communicate(timeout=20)
        assert proc.returncode == 130 and not srv.requests
        with pytest.raises(ProcessLookupError):
            os.kill(int((tmp_path / "pid").read_text()), 0)
        session.save_setting("model", "another-model")
        (repo / "count.txt").unlink(missing_ok=True)
        name = out.split("otto loop --resume ")[1].split()[0]
        state = json.loads((loop.folder() / name / "loop.json").read_text())
        state["check"] = "test -s count.txt"
        (loop.folder() / name / "loop.json").write_text(json.dumps(state))
        assert run(repo, "--resume", name).returncode == 0
        assert {b["model"] for b in srv.requests} == {"picked-model"}
        assert run(repo, "--provider", "anthropic", "--resume", name).returncode == 2
    finally:
        proc.kill()
        srv.close()


def test_the_reviewer_gets_the_goal_the_worker_got_and_what_was_there_before(repo, isolated_home):
    folder = session.auth.home() / "commands"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "port.md").write_text("Port the thing called $ARGUMENTS")
    (repo / "a.txt").write_text("my own edit\n")
    (repo / "new").mkdir()
    (repo / "new" / "mine.txt").write_text("mine\n")
    srv = serve(reviewed(["PASS"]))
    try:
        got = run(repo, "--review", "/port foo")
        assert got.returncode == 0 and "uncommitted work" in got.stderr
        assert "Port the thing called foo" in attempts(srv)[0] and "Port the thing called foo" in reviews(srv)[0]
        assert "a.txt, new/mine.txt" in reviews(srv)[0] and "since is part of it" in reviews(srv)[0]
        [diff] = loop.folder().glob("*/before.diff")
        assert str(diff) in reviews(srv)[0] and "+my own edit" in diff.read_text()
    finally:
        srv.close()


def test_a_review_cut_short_is_no_verdict(repo, monkeypatch, capsys):
    from otto import cli
    create = session.create
    monkeypatch.setattr(session, "create", lambda cwd, *, interactive, overrides=None, **more: create(
        cwd, interactive=interactive, overrides={**(overrides or {}), "max_turns": 1}, **more))
    monkeypatch.chdir(repo)
    monkeypatch.setattr(sys, "argv", ["otto", "loop", "--review", "a goal"])
    before = signal.getsignal(signal.SIGTERM)
    srv = serve(lambda body: [call("bash", len(srv.requests), command="echo x >> count.txt")])
    try:
        try:
            rc = cli.main()
        except SystemExit as exc:
            rc = exc.code
        got = capsys.readouterr()
        assert rc == 1 and "the review could not finish (stopped_max_turns)" in got.out
        assert "attempt 1 was cut short" in got.err and len(srv.requests) == 2
    finally:
        signal.signal(signal.SIGTERM, before)
        srv.close()


def test_outside_git_it_says_what_it_cannot_tell(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    work = tmp_path / "plain"
    work.mkdir()
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(work, "--check", "test -s count.txt", "a goal")
        assert got.returncode == 0 and "will go unnoticed" in got.stderr
    finally:
        srv.close()


def gone(pid_file):
    def check():
        try:
            os.kill(int(pid_file.read_text()), 0)
        except ProcessLookupError:
            return True
        return False
    return check


STUBBORN = "(trap '' TERM; echo $BASHPID > {pid}; exec >/dev/null 2>&1; while :; do sleep 0.2; done) & "


@pytest.mark.parametrize("rest", ["sleep 60", "wait"])
def test_a_check_out_of_time_takes_what_ignores_sigterm_with_it(tmp_path, rest):
    pid = tmp_path / "pid"
    with pytest.raises(subprocess.TimeoutExpired) as late:
        inputs.run_shell("echo said; " + STUBBORN.format(pid=pid) + rest, tmp_path, timeout=1.5)
    assert late.value.output == "said\n"
    wait_until(gone(pid), what="the end of the child")


def test_a_check_is_bounded_when_its_child_is_out_of_reach(tmp_path):
    child = f"{sys.executable} -c 'import os, time; os.setsid(); time.sleep(20)' & true"
    t0 = time.time()
    with pytest.raises(subprocess.TimeoutExpired):
        inputs.run_shell(child, tmp_path, timeout=1)
    assert time.time() - t0 < 10


def test_stopping_the_loop_takes_a_stubborn_child_of_its_check(repo, tmp_path):
    srv = serve(worker("true"))
    pid = tmp_path / "pid"
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--check", STUBBORN.format(pid=pid) + "sleep 60",
                             "a goal"], cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_until(lambda: pid.exists() and pid.read_text().strip(), what="the check")
        proc.send_signal(signal.SIGTERM)
        assert proc.wait(20) == 130
        wait_until(gone(pid), what="the end of the child")
    finally:
        proc.kill()
        srv.close()


def test_a_gateway_s_account_and_limits_reach_every_session(repo):
    srv = serve(worker("echo x >> count.txt"))
    session.save_setting("gateway", {"api_base": srv.url, "api_key_env": "OPENAI_API_KEY",
                                     "accounts": {"gw-": "team-a"}})
    session.save_setting("image_max_bytes", 12345)
    try:
        got = run(repo, "--check", "test -s count.txt", "--model", "gw-gpt", "a goal")
        assert got.returncode == 0, got.stdout + got.stderr
        [d] = [p for p in session.sessions_dir().iterdir() if (p / "config.json").is_file()]
        cfg = json.loads((d / "config.json").read_text())
        assert cfg["accounts"] == {"gw-": "team-a"} and cfg["image_max_bytes"] == 12345
    finally:
        srv.close()


def test_another_model_gets_its_own_route_and_options(repo):
    session.save_setting("gateway", {"api_base": "http://gw.test/v1", "api_key_env": "OPENAI_API_KEY"})
    session.save_setting("model_options", {"gpt-5": {"service_tier": "priority"}})
    cfg = session.new_config(repo, interactive=False, overrides={"model": "gpt-5"})
    assert cfg["service_tier"] == "priority"
    new = loop.another_model({k: cfg[k] for k in ui.CONNECTION_KEYS if k in cfg}, "claude-x")
    got = session.new_config(repo, interactive=False, overrides=new)
    assert (got["provider"], got["api_base"], got["model"]) == ("anthropic", "http://gw.test", "claude-x")
    assert not got["service_tier"]


def test_a_loop_saved_without_the_newer_fields_is_resumed(repo):
    d = loop.folder() / "old"
    d.mkdir(parents=True)
    (d / "loop.json").write_text(json.dumps({"goal": "a goal", "check": "test -s count.txt", "review": False,
                                             "cwd": str(repo), "attempts": 1, "sessions": []}))
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(repo, "--resume", "old")
        assert got.returncode == 0 and "done after 2 attempts" in got.stdout, got.stdout + got.stderr
    finally:
        srv.close()


@pytest.mark.parametrize("options", [{}, {"unrelated": {"service_tier": "priority"}}])
def test_another_model_keeps_the_effort_that_was_chosen(repo, options):
    session.save_setting("model_options", options)
    srv = serve(worker("echo x >> count.txt"))
    try:
        got = run(repo, "--check", "test $(wc -l < count.txt) = 3", "--max", "1", "--effort", "low", "a goal")
        name = got.stdout.split("otto loop --resume ")[1].split()[0]
        state = json.loads((loop.folder() / name / "loop.json").read_text())
        state["settings"]["model_defaults"]["reasoning_effort"] = "high"      # as when /effort came after the start
        (loop.folder() / name / "loop.json").write_text(json.dumps(state))
        run(repo, "--max", "1", "--resume", name, "--model", "gpt-5-mini")
        assert srv.requests[-1]["model"] == "gpt-5-mini"
        assert {b["reasoning"]["effort"] for b in srv.requests} == {"low"}
    finally:
        srv.close()


def test_the_diff_from_before_does_not_run_a_diff_program(repo, tmp_path):
    git(repo, "config", "diff.external", f"touch {tmp_path}/ran; true")
    (repo / "a.txt").write_text("my own edit\n")
    srv = serve(reviewed(["PASS"]))
    try:
        assert run(repo, "--review", "a goal").returncode == 0
        [diff] = loop.folder().glob("*/before.diff")
        assert "+my own edit" in diff.read_text() and not (tmp_path / "ran").exists()
    finally:
        srv.close()


def test_a_check_that_never_stops_writing_is_stopped_in_time(tmp_path):
    t0 = time.time()
    with pytest.raises(subprocess.TimeoutExpired):
        inputs.run_shell("for i in 1 2 3 4; do yes & done; wait", tmp_path, timeout=0.5)
    assert time.time() - t0 < 10


def test_a_second_ctrl_c_still_kills_what_ignores_the_first(tmp_path, monkeypatch):
    pid = tmp_path / "pid"
    proc = subprocess.Popen(["bash", "-c", STUBBORN.format(pid=pid) + "wait"], start_new_session=True)
    wait_until(lambda: pid.exists() and pid.read_text().strip(), what="the child")

    def interrupted(_):
        raise KeyboardInterrupt
    with monkeypatch.context() as m:
        m.setattr(inputs.time, "sleep", interrupted)
        with pytest.raises(KeyboardInterrupt):
            inputs.stop_shell(proc)
    proc.wait(10)
    wait_until(gone(pid), what="the end of the child")


def test_an_effort_set_for_the_old_model_only_does_not_follow_to_another(repo):
    session.save_setting("model_options", {"gpt-5": {"reasoning_effort": "high"}})
    session.save_setting("reasoning_effort", "low")
    cfg = session.new_config(repo, interactive=False, overrides={"model": "gpt-5"})
    assert cfg["reasoning_effort"] == "high"
    new = loop.another_model({k: cfg[k] for k in ui.CONNECTION_KEYS if k in cfg}, "gpt-5-mini")
    assert new["reasoning_effort"] == "low"


def test_its_own_log_in_the_folder_is_no_change(repo):
    def go(*args):
        with open(repo / "out.txt", "w") as out, open(repo / "err.txt", "w") as err:
            return subprocess.run([sys.executable, "-m", "otto", "loop", *args], cwd=repo, stdout=out, stderr=err,
                                  timeout=60, stdin=subprocess.DEVNULL).returncode
    srv = serve(reviewed(["PASS"]))
    try:
        assert go("--review", "a goal") == 0, (repo / "out.txt").read_text()
    finally:
        srv.close()
    srv = serve(worker("true"))
    try:
        assert go("--check", "false", "a goal") == 1
        assert "2 attempts in a row changed no file" in (repo / "out.txt").read_text()
    finally:
        srv.close()


@pytest.mark.parametrize("default, options, expected", [
    ("max", {"unrelated": {"service_tier": "priority"}}, "max"),
    ("low", {"small": {"reasoning_effort": "max"}}, "low"),
    ("max", {}, "max"),
])
def test_an_effort_the_first_model_could_not_take_is_not_lost(repo, monkeypatch, default, options, expected):
    takes = {"small": ["low", "medium", "high"], "big": ["low", "medium", "high", "xhigh", "max"]}
    monkeypatch.setattr(session, "model_efforts", lambda config, model=None: takes[model or config["model"]])
    session.save_setting("model_options", options)
    session.save_setting("reasoning_effort", default)

    def saved(overrides):
        cfg = session.new_config(repo, interactive=False, overrides=overrides)
        return {k: cfg[k] for k in ui.CONNECTION_KEYS if k in cfg}
    small = saved({"model": "small"})
    assert small["reasoning_effort"] == "high"
    big = saved(loop.another_model(small, "big"))
    assert big["reasoning_effort"] == expected
    again = saved(loop.another_model(saved(loop.another_model(big, "small")), "big"))
    assert again["reasoning_effort"] == expected


def started(repo, *args):
    """A --worktree loop that ran: (its result, its ID, its folder)."""
    got = run(repo, "--worktree", *args)
    name = got.stdout.split("Loop ", 1)[1].split()[0]
    return got, name, loop.load(name)[1]["worktree"]["folder"]


@pytest.mark.parametrize("bad", ["../sessions", "{home}/sessions", "missing"])
def test_a_resume_that_is_no_loop_removes_nothing(repo, isolated_home, bad):
    kept = isolated_home / "sessions" / "one" / "messages.json"
    kept.parent.mkdir(parents=True)
    kept.write_text("[]")
    bad = bad.format(home=isolated_home)
    for option in ("--resume", "--merge", "--discard"):
        got = run(repo, option, bad)
        assert got.returncode == 2 and "No loop" in got.stderr
        assert kept.read_text() == "[]"


def test_a_worktree_loop_leaves_the_folder_alone_until_it_is_merged(repo):
    srv = serve(worker("echo x >> count.txt; echo two > a.txt"))
    try:
        (repo / "mine.txt").write_text("not committed\n")
        head = git(repo, "rev-parse", "HEAD")
        got, name, folder = started(repo, "--check", "test $(wc -l < count.txt) = 2", "two lines")
        assert got.returncode == 0 and "done after 2 attempts" in got.stdout, got.stdout + got.stderr
        assert "Changed there: a.txt, count.txt" in got.stdout and f"--merge {name}" in got.stdout
        assert "uncommitted changes are not in it" in got.stderr
        assert git(repo, "rev-parse", "HEAD") == head and (repo / "a.txt").read_text() == "one\n"
        assert not (repo / "count.txt").exists() and not os.path.exists(f"{folder}/mine.txt")

        (repo / "a.txt").write_text("mine\n")                     # a refused merge commits nothing either
        refused = run(repo, "--merge", name)
        assert refused.returncode == 2 and "uncommitted changes" in refused.stderr
        assert git(folder, "rev-parse", "HEAD") == head
        git(repo, "checkout", "--", "a.txt")

        merged = run(repo, "--merge", name)
        assert merged.returncode == 0, merged.stderr
        assert (repo / "count.txt").read_text() == "x\nx\n" and (repo / "a.txt").read_text() == "two\n"
        assert (repo / "mine.txt").read_text() == "not committed\n"
        assert "Nothing to merge" in run(repo, "--merge", name).stdout
        assert run(repo, "--discard", name).returncode == 0
        assert not os.path.exists(folder) and not git(repo, "branch", "--list", f"loop-{name}")
        assert (repo / "count.txt").exists()
    finally:
        srv.close()


def test_a_conflicting_merge_is_undone_and_the_work_kept(repo):
    srv = serve(worker("echo theirs > a.txt"))
    try:
        got, name, folder = started(repo, "--check", "grep -q theirs a.txt", "a goal")
        assert got.returncode == 0, got.stderr
        (repo / "a.txt").write_text("mine\n")
        git(repo, "commit", "-qam", "mine")
        head = git(repo, "rev-parse", "HEAD")
        refused = run(repo, "--merge", name)
        assert refused.returncode == 2 and "conflicts" in refused.stderr
        assert git(repo, "rev-parse", "HEAD") == head and (repo / "a.txt").read_text() == "mine\n"
        assert not git(repo, "status", "--porcelain") and git(folder, "show", "HEAD:a.txt") == "theirs"
    finally:
        srv.close()


def test_a_merge_goes_only_to_the_branch_the_loop_started_from(repo):
    srv = serve(worker("echo x > new.txt"))
    try:
        _, name, _ = started(repo, "--check", "test -s new.txt", "a goal")
        git(repo, "switch", "-qc", "another")
        refused = run(repo, "--merge", name)
        assert refused.returncode == 2 and "another now" in refused.stderr and not (repo / "new.txt").exists()
    finally:
        srv.close()


def test_a_worktree_loop_resumes_in_its_folder_and_can_be_thrown_away(repo):
    srv = serve(worker("echo x >> count.txt"))
    try:
        got, name, folder = started(repo, "--max", "1", "--check", "test $(wc -l < count.txt) = 2", "a goal")
        assert got.returncode == 1 and f"--resume {name}" in got.stdout and "--merge" not in got.stdout
        assert run(repo, "--resume", name).returncode == 0
        assert open(f"{folder}/count.txt").read() == "x\nx\n" and not (repo / "count.txt").exists()
        assert run(repo, "--discard", name).returncode == 0
        assert not os.path.exists(folder) and not (repo / "count.txt").exists()
        assert "is gone" in run(repo, "--resume", name).stderr
    finally:
        srv.close()


def test_a_running_loop_is_neither_merged_nor_removed(repo, tmp_path):
    srv = serve(worker(f"echo x > new.txt; touch {tmp_path}/on; sleep 60"))
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--worktree", "--check", "false", "a goal"],
                            cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        wait_until(lambda: (tmp_path / "on").exists(), what="the command")
        name = next(loop.folder().iterdir()).name
        folder = loop.load(name)[1]["worktree"]["folder"]
        for option in ("--merge", "--discard", "--resume"):
            got = run(repo, option, name)
            assert got.returncode == 2 and "is running" in got.stderr
        assert os.path.exists(f"{folder}/new.txt")
        proc.send_signal(signal.SIGTERM)
        proc.communicate(timeout=20)
        assert run(repo, "--discard", name).returncode == 0
    finally:
        proc.kill()
        srv.close()


def test_your_commits_meanwhile_are_not_taken_for_the_loop_s_work(repo):
    git(repo, "branch", "side")
    srv = serve(worker(f"git -C {repo} -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m mine"))
    try:
        got, _, _ = started(repo, "--check", "false", "a goal")
        assert "2 attempts in a row changed no file" in got.stdout, got.stdout + got.stderr
    finally:
        srv.close()


def test_a_worktree_loop_with_nothing_to_do_leaves_no_folder(repo):
    got = run(repo, "--worktree", "--check", "true", "a goal")
    assert got.returncode == 0 and "had nothing to do" in got.stdout
    assert len(git(repo, "worktree", "list").splitlines()) == 1 and "loop-" not in git(repo, "branch")


def test_a_worktree_needs_a_commit_to_start_from(tmp_path, repo):
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "-q")
    got = run(empty, "--worktree", "--check", "false", "a goal")
    assert got.returncode == 2 and "last commit" in got.stderr and not loop.folder().exists()


def test_a_worktree_loop_works_in_the_same_subfolder_with_the_same_trust(repo):
    (repo / "sub").mkdir()
    (repo / "sub" / "AGENTS.md").write_text("The rule of this folder\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "sub")
    session.set_trust(repo / "sub", True)
    srv = serve(worker("pwd > where.txt"))
    try:
        got, _, folder = started(repo / "sub", "--check", "test -s where.txt", "a goal")
        assert got.returncode == 0, got.stderr
        assert open(f"{folder}/sub/where.txt").read().strip() == f"{folder}/sub"
        assert "The rule of this folder" in first_requests(srv)[0]
    finally:
        srv.close()


def test_the_slash_command_takes_a_worktree_loop_in(repo):
    srv = serve(worker("echo x > new.txt"))
    drv = Driver(session.create(repo, interactive=True), repo)
    try:
        drv.send("/loop --worktree --check 'test -s new.txt' a goal\r")
        wait_until(lambda: "The model will see how it ended" in drv.out, what="the result")
        assert not (repo / "new.txt").exists()
        drv.send(f"/loop --merge {next(loop.folder().iterdir()).name}\r")
        wait_until(lambda: "The model will see this" in drv.out, what="the merge")
        assert (repo / "new.txt").exists()
    finally:
        srv.close()


@pytest.fixture
def did(repo):
    """did(command): a finished --worktree loop whose one attempt ran *command*: (ID, folder)."""
    servers = []

    def go(command, *options):
        servers.append(serve(worker(f"{command}; touch done.txt")))
        got, name, folder = started(repo, *options, "--check", "test -e done.txt", "a goal")
        assert got.returncode == 0, got.stdout + got.stderr
        return name, folder
    git(repo, "config", "user.name", "t")
    git(repo, "config", "user.email", "t@example.com")
    yield go
    for srv in servers:
        srv.close()


def refused(repo, name, why):
    head = git(repo, "rev-parse", "HEAD")
    got = run(repo, "--merge", name)
    assert got.returncode == 2 and why in got.stderr, got.stdout + got.stderr
    assert git(repo, "rev-parse", "HEAD") == head


@pytest.mark.parametrize("theirs, mine", [(".env", ".env"), ("local/db", "local"), ("local", "local/db")])
def test_a_merge_does_not_write_over_an_ignored_file(repo, did, theirs, mine):
    (repo / ".gitignore").write_text(".env\nlocal\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "ignore")
    (repo / mine).parent.mkdir(exist_ok=True)
    (repo / mine).write_text("mine")
    name, _ = did(f"mkdir -p $(dirname {theirs}); echo theirs > {theirs}; git add -f {theirs}; git commit -qm it")
    refused(repo, name, "does not track")
    assert (repo / mine).read_text() == "mine"
    (repo / mine).rename(repo.parent / "away")
    if mine == "local/db":
        (repo / "local").rmdir()
    assert run(repo, "--merge", name).returncode == 0 and (repo / theirs).read_text() == "theirs\n"


def test_new_files_are_merged_whatever_status_shows(repo, did):
    git(repo, "config", "status.showUntrackedFiles", "no")
    name, _ = did("echo x > new.txt")
    assert "Merged" in run(repo, "--merge", name).stdout and (repo / "new.txt").exists()


def test_a_merge_does_not_leave_a_repository_inside_behind(repo, did):
    new = "git init -q app; echo x > app/main.py; git -C app add .; git -C app commit -qm it"
    who = "export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e; "
    name, folder = did(who + new)
    refused(repo, name, "app")
    git(folder, "add", "app")                                    # known to Git by then, but still only its commit
    git(folder, "commit", "-qm", "app")
    refused(repo, name, "app")


def test_conflicts_the_loop_left_are_not_committed(repo, did):
    git(repo, "switch", "-qc", "side")
    (repo / "a.txt").write_text("side\n")
    git(repo, "commit", "-qam", "side")
    git(repo, "switch", "-q", "-")
    (repo / "a.txt").write_text("main\n")
    git(repo, "commit", "-qam", "main")
    name, _ = did("git merge side")
    # and a merge of the person's own, resolved to their side, is left alone
    refused(repo, name, "left a merge with conflicts")
    name, _ = did("true")
    subprocess.run(["git", "merge", "side"], cwd=repo, capture_output=True)
    git(repo, "checkout", "--ours", "a.txt")
    git(repo, "add", "a.txt")
    refused(repo, name, "in progress")
    assert git(repo, "rev-parse", "MERGE_HEAD")


def test_a_merge_is_finished_or_says_why_not(repo, did):
    git(repo, "config", f"branch.{git(repo, 'branch', '--show-current')}.mergeOptions", "--no-commit")
    name, _ = did("true")
    hook = repo / ".git" / "hooks" / "pre-merge-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho not today >&2\nexit 1\n")
    hook.chmod(0o755)
    refused(repo, name, "git merge --abort")
    git(repo, "merge", "--abort")
    assert not git(repo, "status", "--porcelain")
    hook.unlink()
    assert "Merged" in run(repo, "--merge", name).stdout
    assert not git(repo, "status", "--porcelain")
    assert git(repo, "show", "--name-only", "--format=", "HEAD^2") == "done.txt"


def test_the_reviewer_is_not_told_of_changes_that_are_not_there(repo):
    (repo / "a.txt").write_text("mine\n")

    def answer(body):
        if ran(body):
            return [say("PASS")]
        return [call("bash", 1, command="ls" if "did not do the work" in asked(body) else "echo x > a.txt")]
    srv = serve(answer)
    try:
        got, _, _ = started(repo, "--review", "--check", "grep -q x a.txt", "a goal")
        assert got.returncode == 0, got.stdout + got.stderr
        assert "already had uncommitted changes" not in reviews(srv)[0]
    finally:
        srv.close()


def test_a_discard_names_what_was_committed_off_the_branch(repo, did):
    name, folder = did("git checkout -q --detach; echo x > new.txt; git add .; git commit -qm it")
    refused(repo, name, "no longer on")
    commit = git(folder, "rev-parse", "HEAD")
    assert commit[:12] in run(repo, "--discard", name).stdout


def test_a_discard_does_not_claim_what_it_did_not_do(repo, did):
    name, folder = did("true")
    repo.rename(repo.parent / "moved")
    repo.mkdir()
    git(repo, "init", "-q")
    for option in ("--discard", "--merge"):
        got = run(repo, option, name)
        assert got.returncode == 2 and got.stderr.strip() and os.path.exists(folder)


def test_a_loop_started_in_a_worktree_that_is_gone_can_be_discarded(repo, did, tmp_path):
    git(repo, "worktree", "add", "-q", "-b", "linked", str(tmp_path / "linked"))
    session.set_trust(tmp_path / "linked", True)
    srv = serve(worker("echo x > new.txt"))
    try:
        _, name, folder = started(tmp_path / "linked", "--check", "test -e new.txt", "a goal")
        git(repo, "worktree", "remove", str(tmp_path / "linked"))
        assert run(repo, "--discard", name).returncode == 0 and not os.path.exists(folder)
    finally:
        srv.close()


def test_what_cannot_be_merged_later_is_refused_at_the_start(repo):
    hook = repo / ".git" / "hooks" / "post-checkout"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    got = run(repo, "--worktree", "--check", "false", "a goal")
    assert got.returncode == 2 and "hook" in got.stderr
    hook.unlink()
    git(repo, "checkout", "-q", "--detach")
    got = run(repo, "--worktree", "--check", "false", "a goal")
    assert got.returncode == 2 and "needs a branch" in got.stderr
    assert len(git(repo, "worktree", "list").splitlines()) == 1 and "loop-" not in git(repo, "branch")


def test_a_content_filter_is_no_change(repo):
    git(repo, "config", "filter.up.clean", "tr a-z A-Z")
    git(repo, "config", "filter.up.smudge", "tr A-Z a-z")
    (repo / ".gitattributes").write_text("*.dat filter=up\n")
    (repo / "x.dat").write_text("abc\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "filtered")
    got = run(repo, "--worktree", "--check", "true", "a goal")
    assert "had nothing to do" in got.stdout and "Changed there" not in got.stdout
    assert len(git(repo, "worktree", "list").splitlines()) == 1


def hook(repo, name, script):
    path = repo / ".git" / "hooks" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"#!/bin/sh\n{script}\n")
    path.chmod(0o755)
    return path


def test_a_merge_out_of_time_says_what_really_happened(repo, did, monkeypatch):
    monkeypatch.setattr(loop.gitflow, "MERGE_SECONDS", 1)
    name, _ = did("echo two > a.txt")
    head = git(repo, "rev-parse", "HEAD")
    slow = hook(repo, "pre-merge-commit", "sleep 4")
    with pytest.raises(loop.WorkbenchError, match="git reset --merge"):
        loop.merge(name)
    git(repo, "reset", "--merge")
    assert git(repo, "rev-parse", "HEAD") == head and not git(repo, "status", "--porcelain")
    slow.unlink()
    hook(repo, "post-merge", "sleep 4")
    text = loop.merge(name)
    assert "The merge is made, but" in text and "Merged" in text
    assert git(repo, "rev-parse", "HEAD") != head and (repo / "a.txt").read_text() == "two\n"


@pytest.mark.parametrize("first", ["true", "echo n > n.txt; git add n.txt"])
def test_ctrl_c_in_a_hook_stops_the_merge(repo, did, tmp_path, first):
    name, _ = did("echo two > a.txt")
    head = git(repo, "rev-parse", "HEAD")
    hook(repo, "pre-merge-commit", f"{first}; touch {tmp_path}/on; sleep 20")
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--merge", name], cwd=repo, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        wait_until(lambda: (tmp_path / "on").exists(), what="the hook")
        os.killpg(proc.pid, signal.SIGINT)
        _, err = proc.communicate(timeout=20)
        assert proc.returncode and "git reset --merge" in err and "Traceback" not in err
        git(repo, "reset", "--merge")
        assert git(repo, "rev-parse", "HEAD") == head and not git(repo, "status", "--porcelain")
    finally:
        proc.kill()


@pytest.fixture
def submodule(repo, tmp_path):
    lib = tmp_path / "lib"
    lib.mkdir()
    git(lib, "init", "-q")
    git(lib, "commit", "-q", "--allow-empty", "-m", "lib")
    git(repo, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(lib), "sub")
    git(repo, "commit", "-qm", "sub")
    return repo / "sub"


def test_files_in_a_submodule_s_empty_folder_are_seen(repo, submodule, did):
    name, folder = did("echo x > sub/new.py")
    refused(repo, name, "sub")
    assert loop.changed(loop.load(name)[1]["worktree"]) == ["done.txt", "sub"]
    assert os.path.exists(f"{folder}/sub/new.py")


def test_a_folder_that_could_not_be_removed_is_named(repo, submodule):
    git(repo, "config", "protocol.file.allow", "always")
    setup = "git -c protocol.file.allow=always submodule update --init -q"
    got = run(repo, "--worktree", "--check", setup, "a goal")
    assert "had nothing to do" in got.stdout and "--discard" in got.stdout, got.stdout + got.stderr


@pytest.mark.parametrize("command", ["echo two > a.txt", "rm a.txt"])
def test_edits_git_was_told_not_to_check_are_kept(repo, did, command):
    name, _ = did(command)
    git(repo, "update-index", "--assume-unchanged", "a.txt")
    (repo / "a.txt").write_text("LOCAL\n")
    refused(repo, name, "told not to check: a.txt")
    assert (repo / "a.txt").read_text() == "LOCAL\n"


def test_a_merge_does_not_bring_back_a_commit_that_was_taken_out(repo, did):
    (repo / "secret.txt").write_text("s\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "secret")
    name, _ = did("true")
    git(repo, "reset", "-q", "--hard", "HEAD~1")
    refused(repo, name, "would bring it back")
    assert not (repo / "secret.txt").exists()


def test_a_folder_git_no_longer_lists_is_not_called_removed(repo, did, tmp_path):
    name, folder = did("true")
    os.rename(folder, tmp_path / "away")
    git(repo, "worktree", "prune")
    os.rename(tmp_path / "away", folder)
    got = run(repo, "--discard", name)
    assert got.returncode == 2 and "nothing was removed" in got.stderr
    assert git(repo, "branch", "--list", f"loop-{name}") and os.path.exists(f"{folder}/done.txt")


def test_a_failed_checkout_leaves_no_branch(repo):
    (repo / ".gitattributes").write_text("*.dat filter=f\n")
    (repo / "x.dat").write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "filtered")
    git(repo, "config", "filter.f.smudge", "false")
    git(repo, "config", "filter.f.required", "true")
    got = run(repo, "--worktree", "--check", "false", "a goal")
    assert got.returncode == 2 and "loop-" not in git(repo, "branch")


def test_the_hooks_of_the_folder_run_once_each(repo, did, tmp_path):
    git(repo, "config", "core.hooksPath", ".hooks")
    (repo / ".git" / "info" / "exclude").write_text(".hooks\n")
    (repo / ".hooks").mkdir()
    for name in ("pre-merge-commit", "commit-msg", "post-merge"):
        (repo / ".hooks" / name).write_text(f"#!/bin/sh\necho {name} $(pwd) >> {tmp_path}/ran\n")
        (repo / ".hooks" / name).chmod(0o755)
    name, _ = did("true")
    assert "Merged" in run(repo, "--merge", name).stdout
    lines = [line.split() for line in (tmp_path / "ran").read_text().splitlines()]
    assert [line[0] for line in lines if line[0] != "commit-msg"] == ["pre-merge-commit", "post-merge"]
    assert "commit-msg" in [line[0] for line in lines] and lines[-1] == ["post-merge", str(repo)]


def test_a_cherry_pick_in_progress_is_left_alone(repo, did):
    name, _ = did("true")
    main = git(repo, "branch", "--show-current")
    git(repo, "switch", "-qc", "side")
    (repo / "a.txt").write_text("side\n")
    git(repo, "commit", "-qam", "side")
    git(repo, "switch", "-q", main)
    (repo / "a.txt").write_text("mine\n")
    git(repo, "commit", "-qam", "mine")
    subprocess.run(["git", "cherry-pick", "side"], cwd=repo, capture_output=True)
    git(repo, "checkout", "--ours", "a.txt")
    git(repo, "add", "a.txt")
    refused(repo, name, "cherry-pick is in progress")
    assert git(repo, "rev-parse", "CHERRY_PICK_HEAD")


def test_what_is_staged_while_a_hook_runs_is_kept(repo, did):
    name, _ = did("echo two > a.txt")
    hook(repo, "pre-merge-commit", "echo n > n.txt; git add n.txt; exit 1")
    refused(repo, name, "is not finished")
    assert (repo / "n.txt").read_text() == "n\n" and "A  n.txt" in git(repo, "status", "--porcelain")
    assert git(repo, "rev-parse", "MERGE_HEAD")                                   # as it says: git commit finishes it
    assert len(git(repo, "worktree", "list").splitlines()) == 2                   # the temporary one is gone


@pytest.mark.parametrize("script, goes", [("test -x tools/lint", True), ("git symbolic-ref --short HEAD", True),
                                          ("test $(git branch --show-current) = other", False)])
def test_hooks_find_the_folder_and_branch_of_the_person(repo, did, script, goes):
    (repo / ".git" / "info" / "exclude").write_text("tools\n")
    (repo / "tools").mkdir()
    (repo / "tools" / "lint").write_text("#!/bin/sh\n")
    (repo / "tools" / "lint").chmod(0o755)
    name, _ = did("echo two > a.txt")
    hook(repo, "pre-merge-commit", script)
    if goes:
        assert "Merged" in run(repo, "--merge", name).stdout
    else:
        refused(repo, name, "is not finished")
        git(repo, "merge", "--abort")
    assert not git(repo, "status", "--porcelain")


def test_work_that_was_merged_and_reverted_is_not_called_merged(repo, did):
    name, folder = did("echo two > a.txt")
    assert "Merged" in run(repo, "--merge", name).stdout
    git(repo, "revert", "-m", "1", "--no-edit", "HEAD")
    refused(repo, name, "was reverted")
    git(repo, "revert", "--no-edit", "HEAD")
    assert (repo / "a.txt").read_text() == "two\n" and "Nothing to merge" in run(repo, "--merge", name).stdout
    (Path(folder) / "more.txt").write_text("more\n")
    assert "Merged" in run(repo, "--merge", name).stdout and (repo / "more.txt").exists()


def test_a_tag_named_like_the_branch_does_not_stand_in_for_it(repo, did):
    name, _ = did("true")
    git(repo, "tag", f"loop-{name}", f"loop-{name}")
    assert "Merged" in run(repo, "--merge", name).stdout and (repo / "done.txt").exists()


def test_a_merge_still_being_written_is_not_called_unchanged(repo, did, monkeypatch):
    slow_files(repo, f"if [ $PWD = {repo} ]; then sleep 4; fi")
    name, _ = did("echo y > new.dat")
    monkeypatch.setattr(loop.gitflow, "MERGE_SECONDS", 1)
    with pytest.raises(loop.WorkbenchError, match="still at work") as got:
        loop.merge(name)
    assert "nothing changed" not in str(got.value)
    wait_until((repo / "done.txt").exists, what="git to finish")


@pytest.mark.parametrize("mark", ["--assume-unchanged", "--skip-worktree"])
def test_edits_git_does_not_check_are_kept_in_a_renamed_file(repo, did, mark):
    (repo / "a.txt").write_text("".join(f"line {n}\n" for n in range(20)))
    git(repo, "commit", "-qam", "long")
    name, _ = did("echo more >> a.txt")
    git(repo, "mv", "a.txt", "b.txt")
    git(repo, "commit", "-qm", "rename")
    git(repo, "update-index", mark, "b.txt")
    (repo / "b.txt").write_text("LOCAL\n")
    got = run(repo, "--merge", name)
    assert got.returncode == 2 and "b.txt" in got.stderr, got.stdout + got.stderr
    assert (repo / "b.txt").read_text() == "LOCAL\n"


@pytest.mark.parametrize("mark", ["--assume-unchanged", "--skip-worktree"])
def test_edits_the_loop_hid_from_git_are_merged(repo, did, mark):
    name, folder = did(f"git update-index {mark} a.txt; echo WORK > a.txt")
    assert "a.txt" in loop.changed(loop.load(name)[1]["worktree"])
    assert "Merged" in run(repo, "--merge", name).stdout
    assert (repo / "a.txt").read_text() == "WORK\n"


def slow_files(repo, script):
    """Git runs *script* for each *.dat file it writes."""
    git(repo, "config", "filter.slow.smudge", f"sh -c '{script}; cat'")
    (repo / ".gitattributes").write_text("*.dat filter=slow\n")
    (repo / "old.dat").write_text("old\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "slow")


@pytest.mark.parametrize("which", [signal.SIGINT, signal.SIGTERM])
def test_git_is_not_stopped_while_it_writes_the_merge(repo, did, tmp_path, which):
    on = tmp_path / "on"
    slow_files(repo, f"if [ $PWD = {repo} ]; then touch {on}; sleep 2; fi")
    name, _ = did("echo x > new1.txt; echo y > new2.dat; echo two > a.txt")
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--merge", name], cwd=repo, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        wait_until(on.exists, what="the checkout")
        os.killpg(proc.pid, which)
        out, err = proc.communicate(timeout=20)
        assert proc.returncode == 0 and "Merged" in out and "not stopped halfway" in err, out + err
        assert not git(repo, "status", "--porcelain") and (repo / "new2.dat").read_text() == "y\n"
        assert not (repo / ".git" / "index.lock").exists()
    finally:
        proc.kill()


def test_a_loop_stopped_while_its_folder_is_made_leaves_nothing(repo, tmp_path):
    on = tmp_path / "on"
    slow_files(repo, f"touch {on}; sleep 5")
    proc = subprocess.Popen([sys.executable, "-m", "otto", "loop", "--worktree", "--check", "false", "a goal"],
                            cwd=repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        wait_until(on.exists, what="the checkout")
        proc.terminate()
        _, err = proc.communicate(timeout=20)
        assert proc.returncode == 130 and "Traceback" not in err, err
        assert len(git(repo, "worktree", "list").splitlines()) == 1 and "loop-" not in git(repo, "branch")
    finally:
        proc.kill()


def test_the_printed_undo_works_from_anywhere_and_keeps_later_commits(repo, did, tmp_path):
    name, _ = did("echo two > a.txt")
    text = run(repo, "--merge", name).stdout
    (repo / "later.txt").write_text("later\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "later")
    undo = next(line for line in text.splitlines() if line.startswith("Undo")).split(": ", 1)[1]
    subprocess.run(undo + " --no-edit", shell=True, cwd=tmp_path, check=True, capture_output=True)
    assert (repo / "a.txt").read_text() == "one\n" and (repo / "later.txt").exists()


def test_a_folder_that_cannot_be_read_is_not_called_unchanged(repo, monkeypatch, capsys):
    def fail(own):
        raise loop.WorkbenchError("the filter failed")
    monkeypatch.setattr(loop, "changed", fail)
    monkeypatch.chdir(repo)
    srv = serve(worker("echo x > new.txt"))
    try:
        loop.main(repo, goal="a goal", check="test -e new.txt", review=False, most=1, resume=None,
                  overrides={}, worktree=True)
        out = capsys.readouterr().out
        assert "Changed there: Git could not tell: the filter failed" in out, out
    finally:
        srv.close()


def test_new_files_outside_a_sparse_checkout_are_merged(repo, did):
    (repo / "in").mkdir()
    (repo / "in" / "x").write_text("x\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "in")
    git(repo, "sparse-checkout", "set", "in")
    name, _ = did("mkdir -p out; echo x > out/new.txt")
    got = run(repo, "--merge", name)
    assert "Merged" in got.stdout, got.stderr
    assert git(repo, "show", "HEAD:out/new.txt") == "x"


def test_a_discard_that_cannot_finish_removes_nothing(repo, did):
    name, folder = did("git checkout -q --detach; echo x > new.txt")
    git(repo, "switch", "-q", f"loop-{name}")
    got = run(repo, "--discard", name)
    assert got.returncode == 2 and "checked out in" in got.stderr and os.path.exists(f"{folder}/new.txt")


@pytest.mark.parametrize("ends", [0, 1])
def test_a_commit_made_while_a_hook_runs_survives_the_advice(repo, did, ends):
    name, _ = did("echo two > a.txt")
    # stands for the person's own commit in another terminal
    hook(repo, "pre-merge-commit", f"echo mine > b.txt; git add b.txt; git commit -qm mine; exit {ends}")
    got = run(repo, "--merge", name)
    assert got.returncode == 2 and "git merge --abort" in got.stderr, got.stdout + got.stderr
    git(repo, "merge", "--abort")
    assert git(repo, "log", "-1", "--format=%s") == "mine" and (repo / "b.txt").read_text() == "mine\n"


def test_a_refused_merge_does_not_touch_what_was_written_meanwhile(repo, did):
    (repo / "settings.local").write_text("old\n")
    git(repo, "add", "settings.local")
    git(repo, "commit", "-qm", "settings")
    name, _ = did("git rm -q --cached settings.local; echo settings.local > .gitignore")
    hook(repo, "pre-merge-commit", "echo MY KEY > settings.local; echo log > test.log; exit 1")
    refused(repo, name, "is not finished")
    assert (repo / "settings.local").read_text() == "MY KEY\n" and (repo / "test.log").exists()


def test_a_merge_a_hook_edited_and_refused_can_be_dropped_as_told(repo, did):
    name, _ = did("echo two > a.txt")
    before = (repo / "a.txt").read_text()
    hook(repo, "pre-merge-commit", "echo formatted >> a.txt; exit 1")
    refused(repo, name, "git add them first")
    git(repo, "add", "a.txt")
    git(repo, "merge", "--abort")
    assert (repo / "a.txt").read_text() == before and not git(repo, "status", "--porcelain")


@pytest.mark.parametrize("how", ["by hand", "its own commit", "reference", "web page"])
def test_reverted_work_is_noticed_however_it_was_merged(repo, did, how):
    name, folder = did("echo two > a.txt; git add -A; git -c user.name=t -c user.email=t@example.com commit -qm work")
    if how == "by hand":
        git(repo, "merge", "--no-ff", "--no-edit", f"loop-{name}")
    elif how == "web page":
        loop.gitflow.merge_back(Path(folder))
    else:
        assert "Merged" in run(repo, "--merge", name).stdout
    if how == "its own commit":
        git(repo, "revert", "--no-edit", f"loop-{name}")
    else:
        setting = "true" if how == "reference" else "false"
        git(repo, "-c", f"revert.reference={setting}", "revert", "-m", "1", "--no-edit", "HEAD")
    refused(repo, name, "was reverted")
    git(repo, "revert", "--no-edit", "HEAD")
    got = run(repo, "--merge", name)                   # done.txt was not committed, so there may be more to merge
    assert got.returncode == 0 and (repo / "a.txt").read_text() == "two\n", got.stdout + got.stderr
    assert (repo / "done.txt").exists()


def test_the_printed_undo_names_the_merge_and_not_a_hook_s_commit(repo, did):
    name, _ = did("echo two > a.txt")
    hook(repo, "post-merge", "echo v > version.txt; git add version.txt; git commit -qm version")
    text = run(repo, "--merge", name).stdout
    named = text.split("revert -m 1 ")[1].split()[0]
    assert git(repo, "log", "-1", "--format=%s") == "version"
    assert git(repo, "rev-parse", "HEAD^").startswith(named)


def test_merging_what_is_merged_already_is_no_error(repo, did):
    name, folder = did("true")
    assert "Merged" in run(repo, "--merge", name).stdout
    assert "Already up to date" in loop.gitflow.merge_back(Path(folder))["output"]


def test_a_commit_hook_that_fails_in_the_loop_s_folder_is_explained(repo, did):
    name, folder = did("true")
    hook(repo, "pre-commit", "tools/lint")
    refused(repo, name, f"could not be committed in {folder}")
