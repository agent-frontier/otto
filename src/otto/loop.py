"""`otto loop`: a Wiggum (Ralph) loop. One goal, tried by one new session after another in the same folder, until a
command the person chose succeeds. Each attempt gets the goal, the notes earlier ones left and what the last check
said, and nothing of their conversations. How to work is the model's choice; whether it is done is not."""
from __future__ import annotations

import json
import re
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from otto import inputs, session, usercommands
from otto.runtime import auth

ATTEMPTS = 5
STALLED = 2                                            # attempts in a row that changed no file
QUOTED = r"'[^']*'|\"[^\"]*\""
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
work, whether the goal is met: look at the files and run what you need. {since}Look also for a check or test that was \
weakened to pass. Do not change any file, commit, or move a branch. List what is missing or wrong, most important \
first, each with the file and line. End with PASS or CHANGES-REQUESTED alone on the last line.

The goal:

{goal}"""


def folder() -> Path:
    return auth.home() / "loops"


def split_line(line: str) -> tuple[list[str], str]:
    """`/loop --check 'make test' fix what's broken`: the options in front, then the goal as it was typed (no shell
    quoting there: an apostrophe is an apostrophe)."""
    options: list[str] = []
    while m := re.match(r"\s*(?:(--review)(?=\s|$)|(--(?:max|check|resume))(?:\s+|=)('[^']*'|\"[^\"]*\"|\S+))", line):
        if m[1]:
            options.append(m[1])
        else:
            value = m[3]
            options.append(f"{m[2]}={value[1:-1] if re.fullmatch(QUOTED, value) else value}")
        line = line[m.end():]
    return options, line.strip()


def same_as(d: Path) -> dict[str, Any]:
    """What reaches the same model in the same way, within the same boundary, as session *d*."""
    from otto import ui
    cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
    return {k: cfg[k] for k in (*ui.CONNECTION_KEYS, *ui.PERMISSION_KEYS) if k in cfg}


class Loop:
    def __init__(self, cwd: Path, d: Path, state: dict[str, Any], overrides: dict[str, Any], console: Any) -> None:
        self.cwd, self.d, self.state, self.overrides, self.console = cwd, d, state, overrides, console

    def say(self, text: str) -> None:
        from rich.text import Text
        self.console.print(Text(f"loop: {text}", style="bold"))

    def save(self) -> None:
        session._atomic_write_json(self.d / "loop.json", self.state)

    def snapshot(self) -> Any:
        from otto.workbench import WorkbenchError, snapshot
        try:
            return snapshot(session.git_root(self.cwd) or self.cwd)
        except (WorkbenchError, OSError):              # not a Git repository: a stall cannot be told
            return None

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
        command = self.state["check"]
        if not command:
            return True
        self.say(f"checking: {command}")
        rc, out = inputs.run_shell(command, self.cwd, EVIDENCE)
        self.state["evidence"] = "" if rc == 0 else f"The check `{command}` exited {rc}:\n\n{out.strip()}"
        self.save()
        self.say("the check passed" if rc == 0 else f"the check failed (exit {rc})")
        return rc == 0

    def review(self) -> tuple[bool, str | None]:
        """(accepted, why the loop cannot go on)."""
        base = self.state.get("base")
        since = f"`git diff {base}` and `git status` show what changed since the start. " if base else ""
        before = self.snapshot()
        rc, status, text = self.run_session(f"Loop review: {self.state['goal'][:50]}",
                                            REVIEW.format(since=since, goal=self.state["goal"]))
        if rc or status in ("error", "stopped_usage_limit"):
            return False, f"the review could not finish ({status})"
        touched = before is not None and before != self.snapshot()
        passed = bool(text) and text.splitlines()[-1].strip(" *`.") == "PASS"
        if passed and not touched:
            return True, None
        why = "The reviewer changed files, so its verdict does not count" if touched else "A reviewer did not accept it"
        self.state["evidence"] = f"{why}:\n\n{text or '(no report)'}"
        self.say(why[0].lower() + why[1:])
        return False, None

    def run(self, most: int) -> tuple[int, str]:
        state, idle = self.state, 0
        trusted = self.overrides.get("project_instructions", session.trust(self.cwd)) is True
        from otto import ui
        goal = usercommands.expand(self.cwd, state["goal"], project=trusted, taken=ui.COMMANDS) or state["goal"]
        if state["check"] and self.check():            # also the first attempt's evidence
            if not state["review"]:
                return 0, "had nothing to do: the check passes already. If the goal is not met, the check cannot tell"
            self.say("it passes before any work, so only the review can tell whether the goal is met")
        last = state["attempts"] + most
        while state["attempts"] < last:
            state["attempts"] += 1
            n = state["attempts"]
            self.say(f"attempt {n} of {last}")
            ends = [f"`{state['check']}` exits 0 (it is run after you end)"] if state["check"] else []
            ends += ["a separate session, reviewing the result against the goal, accepts it"] if state["review"] else []
            text = ATTEMPT.format(goal=goal, n=n, most=last, done=f"It is done when {' and '.join(ends)}.",
                                  notes=self.d / "notes.md",
                                  evidence=f"\n{state['evidence']}\n" if state["evidence"] else "")
            before = self.snapshot()
            rc, status, _ = self.run_session(f"Loop {n}: {state['goal'][:50]}", text)
            if rc or status in ("error", "stopped_usage_limit"):
                return 1, f"stopped: attempt {n} could not finish ({status})"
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
         overrides: dict[str, Any], like: str | None = None) -> int:
    from rich.console import Console
    err = sys.stderr
    if most < 1:
        print("--max takes a number from 1.", file=err)
        return 2
    if resume:
        d = folder() / resume
        if not re.fullmatch(r"[\w-]+", resume) or not (d / "loop.json").is_file():
            print(f"No loop {resume!r} in {folder()}.", file=err)
            return 2
        state = json.loads((d / "loop.json").read_text(encoding="utf-8"))
        cwd = Path(state["cwd"])
        if goal or not cwd.is_dir():
            print("A resumed loop keeps its goal; start a new one for another." if goal else f"{cwd} is gone.",
                  file=err)
            return 2
        state["check"], state["review"] = check or state["check"], review or state["review"]
        like = like or next((s for s in reversed(state["sessions"]) if session.find(s)), None)
    else:
        if not goal.strip() or not (check or review):
            print("A loop needs a goal and something other than the model's word to end on: --check 'COMMAND', "
                  "--review, or both." if goal.strip() else "No goal: otto loop --check 'make test' 'what to achieve'.",
                  file=err)
            return 2
        d = folder() / (time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
        state = {"goal": goal.strip(), "check": check, "review": review, "cwd": str(cwd), "attempts": 0,
                 "evidence": "", "sessions": [], "base": None}
        from otto.workbench import WorkbenchError, read_git
        try:
            state["base"] = read_git(cwd, "rev-parse", "--verify", "--quiet", "HEAD").strip() or None
        except (WorkbenchError, OSError):
            pass
    source = session.find(like) if like else None
    overrides = {**(same_as(source) if source else {}), **overrides}
    problem = session.credentials_problem(session.new_config(cwd, interactive=False, overrides=overrides))
    if problem:
        print(problem, file=err)
        return 2
    d.mkdir(parents=True, exist_ok=True)
    loop = Loop(cwd, d, state, overrides, Console(stderr=True, highlight=False))
    loop.save()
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
        if state["evidence"]:
            print("\n" + state["evidence"])
        print(f"\nGo on: otto loop --resume {d.name}")
    return rc
