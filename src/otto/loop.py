"""`otto loop`: a Wiggum (Ralph) loop. One goal, tried by one new session after another in the same folder, until a
command the person chose succeeds. Each attempt gets the goal, the notes earlier ones left and what the last check
said, and nothing of their conversations. How to work is the model's choice; whether it is done is not."""
from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from otto import inputs, session, usercommands
from otto.runtime import auth

ATTEMPTS = 5
STALLED = 2                                            # attempts in a row that changed no file
CHECK_MINUTES = 30
EVIDENCE = 12_000                                      # characters of a check's output the next attempt is given
ATTEMPT = """{goal}

---
This is attempt {n} of at most {most} at the goal above, each by a new session in this same folder. Earlier attempts' \
work is in the files; their conversations are gone.

{done}

Notes for the attempts after you: {notes} (read it first if it exists). Before you end, leave there what the next \
one could not see from the files: what was tried and failed, what is left. If the goal is several tasks, finishing \
one well is a good attempt.
{evidence}"""
REVIEW = """Another session worked on the goal below in this folder. Judge, as a careful reviewer who did not do the \
work, whether the goal is met: look at the files and run what you need. {since}{check} \
Do not change any file, commit, or move a branch. List what is missing or wrong, most important \
first, each with the file and line. End with PASS or CHANGES-REQUESTED alone on the last line.

The goal:

{goal}"""


NEW: dict[str, Any] = {"attempts": 0, "sessions": [], "check_output": "", "findings": "", "base": None, "dirty": [],
                       "settings": {}}                 # also what a loop saved by an earlier version may lack


def folder() -> Path:
    return auth.home() / "loops"


WORD = r"""(?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^\s'"\\])+(?=\s|$)"""     # one shell word, quoted parts and all


def unquote(word: str) -> str:
    """*word* as bash reads it. shlex.split keeps the backslash of `\\$` in double quotes, and a check that then tests a
    literal text passes."""
    def part(m: re.Match[str]) -> str:
        if m[0][0] == "'":
            return m[0][1:-1]
        return re.sub(r'\\([$`"\\])', r"\1", m[0][1:-1]) if m[0][0] == '"' else m[0][1:]
    return re.sub(r"""'[^']*'|"(?:\\.|[^"\\])*"|\\.""", part, word, flags=re.S)


def split_line(line: str) -> tuple[list[str], str]:
    """`/loop --check 'make test' fix what's broken`: the options in front, then the goal as it was typed (no shell
    quoting there: an apostrophe is an apostrophe). ValueError for an option that cannot be read: part of a check
    taken for the goal could pass, and end the loop as done."""
    options: list[str] = []
    line = line.strip()
    while line.startswith("--"):
        if m := re.match(r"--review(?=\s|$)", line):
            options.append("--review")
        elif m := re.match(rf"(--(?:max|check-timeout|check|resume))(?:\s+|=)({WORD})", line, re.S):
            options.append(f"{m[1]}={unquote(m[2])}")
        else:
            raise ValueError(f"Cannot read {line.split()[0]} and what follows it. "
                             "A command with spaces goes in quotes.")
        line = line[m.end():].strip()
    return options, line


def same_as(d: Path) -> dict[str, Any]:
    """What reaches the same model in the same way, within the same boundary, as session *d*."""
    from otto import ui
    cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
    return {k: cfg[k] for k in (*ui.CONNECTION_KEYS, *ui.PERMISSION_KEYS) if k in cfg}


def another_model(settings: dict[str, Any], model: str) -> dict[str, Any]:
    """A loop's saved *settings* for a different model: its own route through a gateway and its own options."""
    new = {**settings, "model": model}
    if settings.get("gateway"):
        new.update(session.gateway_route(model, settings["gateway"]))
    defaults = dict(settings.get("model_defaults") or {})
    effort = settings.get("reasoning_effort")
    # what the defaults alone gave the old model, fitted to it: anything else was chosen since (--effort, /effort)
    old = {**settings, **defaults}
    given = session.model_changes(old, str(settings.get("model"))).get("reasoning_effort", old.get("reasoning_effort"))
    if effort and effort != given:
        defaults["reasoning_effort"] = effort
    new.update(defaults, model_defaults=defaults)
    new.update(session.model_changes(new, model))
    return new


class Loop:
    def __init__(self, cwd: Path, d: Path, state: dict[str, Any], overrides: dict[str, Any], console: Any) -> None:
        self.cwd, self.d, self.state, self.overrides, self.console = cwd, d, state, overrides, console
        self.goal = state["goal"]                      # as the model gets it: run() expands a slash command

    def say(self, text: str) -> None:
        from rich.text import Text
        self.console.print(Text(f"loop: {text}", style="bold"))

    def save(self) -> None:
        session._atomic_write_json(self.d / "loop.json", self.state)

    def snapshot(self) -> Any:
        from otto.workbench import WorkbenchError, snapshot
        root = (session.git_root(self.cwd) or self.cwd).resolve()
        try:
            seen = snapshot(root)
        except (WorkbenchError, OSError):              # not a Git repository: a stall cannot be told
            return None
        logs = []                                      # `otto loop ... 2> log` in the folder: its own writing
        for fd in (1, 2):
            with contextlib.suppress(OSError):
                logs.append(os.fstat(fd))
        for key in [k for k in seen if k[0] == 1]:
            with contextlib.suppress(OSError):
                st = (root / key[1] / key[2]).lstat()
                if any(os.path.samestat(st, log) for log in logs):
                    del seen[key]
        return seen

    def run_session(self, title: str, task: str) -> tuple[int, str, str]:
        """One new session on *task*: (exit code, status, its last message)."""
        from otto import ui
        d = session.create(self.cwd, interactive=False, overrides=self.overrides)
        session.set_title(d, title)
        self.state["sessions"].append(d.name)
        self.save()
        trusted = json.loads((d / "config.json").read_text(encoding="utf-8")).get("project_instructions") is not False
        (d / "task.md").write_text(session.context_block(self.cwd, project=trusted) + task + "\n", encoding="utf-8")
        rc, text = ui.run_headless(d, console=self.console)
        if rc == 130:                                  # it tidied up after Ctrl-C and returned; the loop ends too
            raise KeyboardInterrupt
        return rc, str(session.info(d).get("meta", {}).get("status")), (text or "").strip()

    def check(self) -> bool:
        """Run the person's command. What it said is kept for the next attempt when it failed."""
        command, minutes = self.state["check"], self.state["check_minutes"]
        if not command:
            return True
        self.say(f"checking: {command}")
        try:
            rc, out = inputs.run_shell(command, self.cwd, EVIDENCE, timeout=minutes * 60)
            passed, ended = rc == 0, f"exited {rc}"
        except subprocess.TimeoutExpired as exc:
            passed, out = False, str(exc.output or "")
            ended = f"did not end within {minutes:g} minutes, or left something running that holds its output open"
        self.state["check_output"] = "" if passed else f"The check `{command}` {ended}:\n\n{out.strip()}"
        self.save()
        self.say("the check passed" if passed else f"the check {ended}")
        return passed

    def review(self) -> tuple[bool, str | None]:
        """(accepted, why the loop cannot go on)."""
        from otto.workbench import changes
        base, dirty = self.state["base"], self.state["dirty"]
        since = f"`git diff {base}` and `git status` show what changed since commit {base[:10]}. " if base else ""
        if dirty:
            since += (f"These files already had uncommitted changes before that: {', '.join(dirty)}. Do not reject the "
                      "work for those earlier changes, but what was changed in these files since is part of it. ")
            if (self.d / "before.diff").is_file():
                since += (f"{self.d / 'before.diff'} is what `git diff HEAD` said at the start (cut short if it was "
                          "very long). ")
        check = (f"The command `{self.state['check']}` succeeds; look also for a check or test that was weakened to "
                 "make it.") if self.state["check"] else ""
        before = self.snapshot()
        rc, status, text = self.run_session(f"Loop review: {self.state['goal'][:50]}",
                                            REVIEW.format(since=since, check=check, goal=self.goal))
        if rc or status != "done" or not text:         # a limit or a refusal is no verdict
            return False, f"the review could not finish ({status})"
        after = self.snapshot()
        touched = [] if before is None else ["what Git can no longer read"] if after is None else changes(before, after)
        if text.splitlines()[-1].strip(" *`.") == "PASS" and not touched:
            self.state["findings"] = ""
            return True, None
        why = "A reviewer did not accept it"
        if touched:
            more = f" and {len(touched) - 8} more" if len(touched) > 8 else ""
            why = f"The reviewer changed files, so its verdict does not count: {', '.join(touched[:8])}{more}"
        self.state["findings"] = f"{why} (after attempt {self.state['attempts']}):\n\n{text}"
        self.say(why[0].lower() + why[1:])
        return False, None

    def run(self, most: int) -> tuple[int, str]:
        state, idle = self.state, 0
        trusted = self.overrides.get("project_instructions", session.trust(self.cwd)) is True
        from otto import ui
        self.goal = usercommands.expand(self.cwd, state["goal"], project=trusted, taken=ui.COMMANDS) or state["goal"]
        self.say(f"goal: {state['goal']}")             # as it was read, before anything is spent on it
        if state["dirty"]:
            self.say("there is uncommitted work here; commit it first to tell it from the loop's")
        if self.snapshot() is None:
            self.say("Git cannot read this folder: attempts that change nothing, and a reviewer that changes "
                     "something, will go unnoticed")
        if state["check"] and self.check():            # also the first attempt's evidence
            if not state["review"]:
                return 0, (f"had nothing to do: `{state['check']}` passes already. "
                           "If the goal is not met, that check cannot tell")
            self.say("it passes before any work, so only the review can tell whether the goal is met")
        last = state["attempts"] + most
        while state["attempts"] < last:
            state["attempts"] += 1
            n = state["attempts"]
            self.say(f"attempt {n} of {last}")
            ends = [f"`{state['check']}` exits 0 (it is run after you end)"] if state["check"] else []
            ends += ["a separate session, reviewing the result against the goal, accepts it"] if state["review"] else []
            evidence = "\n\n".join(e for e in (state["check_output"], state["findings"]) if e)
            text = ATTEMPT.format(goal=self.goal, n=n, most=last, done=f"It is done when {' and '.join(ends)}.",
                                  notes=self.d / "notes.md",
                                  evidence=f"\n{evidence}\n" if evidence else "")
            before = self.snapshot()
            rc, status, _ = self.run_session(f"Loop {n}: {state['goal'][:50]}", text)
            if rc or status in ("error", "stopped_usage_limit", "stopped_max_cost", "stopped_refusal"):
                return 1, f"stopped: attempt {n} could not finish ({status})"
            if status != "done":                       # out of turns or context: a new session is what helps
                self.say(f"attempt {n} was cut short ({status})")
            idle = idle + 1 if before is not None and before == self.snapshot() else 0
            if self.check():
                if not state["review"]:
                    return 0, f"done after {n} attempt{'s' * (n != 1)}: the check passes"
                accepted, problem = self.review()
                self.save()
                if problem:
                    return 1, f"stopped: {problem}"
                if accepted:
                    return 0, f"done after {n} attempt{'s' * (n != 1)}: a separate session accepted it"
            if idle >= STALLED:
                return 1, f"stopped: {idle} attempts in a row changed no file"
        return 1, f"not done after {last} attempts"


def main(cwd: Path, *, goal: str, check: str, review: bool, most: int, resume: str | None,
         overrides: dict[str, Any], like: str | None = None, minutes: float | None = None) -> int:
    from rich.console import Console
    err = sys.stderr
    if most < 1 or (minutes is not None and not 0 < minutes <= 10_000):
        print("--max takes a number from 1, --check-timeout minutes above 0.", file=err)
        return 2
    if resume:
        d = folder() / resume
        if not re.fullmatch(r"[\w-]+", resume) or not (d / "loop.json").is_file():
            print(f"No loop {resume!r} in {folder()}.", file=err)
            return 2
        state = {**NEW, **json.loads((d / "loop.json").read_text(encoding="utf-8"))}
        cwd = Path(state["cwd"])
        if goal or not cwd.is_dir():
            print("A resumed loop keeps its goal; start a new one for another." if goal else f"{cwd} is gone.",
                  file=err)
            return 2
        state["check"], state["review"] = check or state["check"], review or state["review"]
        if {"provider", "api_base", "api_key_env"} & set(overrides):
            print("A resumed loop keeps its connection; only --model and --effort can change.", file=err)
            return 2
        settings = state["settings"]
        if overrides.get("model") not in (None, settings.get("model")):
            settings = another_model(settings, overrides["model"])
        overrides = {**settings, **overrides}
    else:
        if not goal.strip() or not (check or review):
            print("A loop needs a goal and something other than the model's word to end on: --check 'COMMAND', "
                  "--review, or both." if goal.strip() else "No goal: otto loop --check 'make test' 'what to achieve'.",
                  file=err)
            return 2
        d = folder() / (time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
        state = {**NEW, "goal": goal.strip(), "check": check, "review": review, "cwd": str(cwd), "sessions": []}
        before = ""
        from otto.workbench import WorkbenchError, read_git
        try:
            state["base"] = read_git(cwd, "rev-parse", "--verify", "--quiet", "HEAD").strip() or None
        except (WorkbenchError, OSError):
            pass
        try:
            status = read_git(cwd, "status", "--porcelain", "--untracked-files=all")
            dirty = [line[3:] for line in status.splitlines() if line[3:]]
            state["dirty"] = dirty[:30] + ([f"and {len(dirty) - 30} more"] if len(dirty) > 30 else [])
            if dirty and state["base"]:
                before = read_git(cwd, "diff", "--no-ext-diff", "--no-textconv", "--no-color", "HEAD")
        except (WorkbenchError, OSError):
            pass
        source = session.find(like) if like else None
        overrides = {**(same_as(source) if source else {}), **overrides}
    state["check_minutes"] = minutes or state.get("check_minutes") or CHECK_MINUTES
    from otto import ui
    cfg = session.new_config(cwd, interactive=False, overrides=overrides)
    problem = session.credentials_problem(cfg)
    if problem:
        print(problem, file=err)
        return 2
    # what it resolved to, for a resume: the defaults may be others by then
    overrides = {k: cfg[k] for k in (*ui.CONNECTION_KEYS, *ui.PERMISSION_KEYS) if k in cfg}
    state["settings"] = overrides
    d.mkdir(parents=True, exist_ok=True)
    loop = Loop(cwd, d, state, overrides, Console(stderr=True, highlight=False))
    loop.save()
    if not resume and before:
        (d / "before.diff").write_text(before, encoding="utf-8", errors="replace")
    try:
        rc, result = loop.run(most)
    except KeyboardInterrupt:
        rc, result = 130, "stopped by you"
    loop.save()
    print(f"Loop {d.name} {result}.")
    if state["sessions"]:
        print(f"Last session: {state['sessions'][-1]} (otto --resume {state['sessions'][-1]})")
    if (d / "notes.md").is_file():
        print(f"Notes: {d / 'notes.md'}")
    if rc:
        for evidence in filter(None, (state["check_output"], state["findings"])):
            print("\n" + evidence)
        print(f"\nGo on: otto loop --resume {d.name}")
    return rc
