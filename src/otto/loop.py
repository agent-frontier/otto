"""`otto loop`: a Wiggum (Ralph) loop. One goal, tried by one new session after another in the same folder, until a
command the person chose succeeds. Each attempt gets the goal, the notes earlier ones left and what the last check
said, and nothing of their conversations. How to work is the model's choice; whether it is done is not."""
from __future__ import annotations

import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from otto import gitflow, inputs, session, usercommands
from otto.runtime import auth
from otto.workbench import WorkbenchError, git, git_root, read_git, require

try:
    import fcntl
except ImportError:                                    # Windows
    fcntl = None  # type: ignore[assignment]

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


# also what a loop saved by an earlier version may lack
NEW: dict[str, Any] = {"attempts": 0, "sessions": [], "check_output": "", "findings": "", "base": None, "dirty": [],
                       "settings": {}, "worktree": None}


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
        elif m := re.match(r"--worktree(?=\s|$)", line):
            options.append("--worktree")
        elif m := re.match(rf"(--(?:max|check-timeout|check|resume|merge|discard))(?:\s+|=)({WORD})", line, re.S):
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
        from otto.workbench import snapshot
        root = (session.git_root(self.cwd) or self.cwd).resolve()
        try:
            seen = snapshot(root)
        except (WorkbenchError, OSError):              # not a Git repository: a stall cannot be told
            return None
        if self.state["worktree"]:
            # shared with the person's folder, where they may commit meanwhile; HEAD is this folder's own
            seen = {k: v for k, v in seen.items() if k[:2] != (0, "") or k[2] in ("HEAD", "the index")}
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
        d = session.create(self.cwd, interactive=False, overrides=self.overrides,
                           worktree=self.state["worktree"])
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
        # the uncommitted changes are in the person's folder: a worktree has none that are not the loop's
        base, dirty = self.state["base"], [] if self.state["worktree"] else self.state["dirty"]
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
        own = state["worktree"]                        # trusted as the folder it was made from is
        trusted = self.overrides.get("project_instructions", session.trust(Path(own["project"]) if own else self.cwd)
                                     ) is True
        from otto import ui
        self.goal = usercommands.expand(self.cwd, state["goal"], project=trusted, taken=ui.COMMANDS) or state["goal"]
        self.say(f"goal: {state['goal']}")             # as it was read, before anything is spent on it
        if own:
            self.say(f"working in {self.cwd}, on branch {own['branch']}; ignored files (installed dependencies, .env) "
                     "are not there")
        if state["dirty"]:
            self.say("your uncommitted changes are not in it: it starts from your last commit" if own else
                     "there is uncommitted work here; commit it first to tell it from the loop's")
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


@contextlib.contextmanager
def alone(d: Path) -> Iterator[None]:
    """One process at a time on a loop: a merge of half an attempt, or a second resume, would mix up its files."""
    with (d / "lock").open("w") as f:
        if fcntl:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise WorkbenchError(f"Loop {d.name} is running. Stop it first.", 409) from None
        yield


def load(name: str) -> tuple[Path, dict[str, Any]]:
    d = folder() / name
    if not re.fullmatch(r"[\w-]+", name) or not (d / "loop.json").is_file():
        raise WorkbenchError(f"No loop {name!r} in {folder()}.", 404)
    return d, {**NEW, **json.loads((d / "loop.json").read_text(encoding="utf-8"))}


def separate(cwd: Path, name: str) -> tuple[Path, dict[str, Any]]:
    """A worktree for loop *name*: the folder in it that matches *cwd*, and what a merge or a discard needs."""
    root = git_root(cwd)
    inside = cwd.resolve().relative_to(root).as_posix()
    try:
        base = read_git(root, "rev-parse", "--verify", "--quiet", "HEAD").strip()
        if inside != ".":
            read_git(root, "rev-parse", "--verify", "--quiet", f"HEAD:{inside}")
    except WorkbenchError:
        raise WorkbenchError("--worktree starts from the last commit, and this folder is not in one yet.") from None
    onto = read_git(root, "branch", "--show-current").strip()
    require(onto, "--worktree needs a branch to merge into later, and you are on none: git switch -c NAME", 409)
    own = {"project": str(cwd), "branch": f"loop-{name}", "base": base, "into": str(root), "onto": onto,
           "git": str(common_dir(root)), "folder": ""}
    try:
        own["folder"] = str(gitflow.new_worktree(cwd, own["branch"], base))
    except BaseException as exc:                       # a hook of the checkout can fail after the folder was made
        with contextlib.suppress(WorkbenchError, OSError):
            for block in read_git(root, "worktree", "list", "--porcelain").split("\n\n"):
                if f"branch refs/heads/{own['branch']}" in block.splitlines():
                    own["folder"] = block.split("\n", 1)[0][len("worktree "):]
                    git(root, "worktree", "remove", "--force", "--force", "--", own["folder"], timeout=120)
        with contextlib.suppress(WorkbenchError, OSError):       # Git may have removed the folder, but not this
            git(root, "branch", "-D", "--", own["branch"])
        if isinstance(exc, WorkbenchError):
            raise WorkbenchError(f"Git could not make the loop's folder; a hook may have failed.\n\n{exc}") from None
        raise
    return Path(own["folder"]) / inside, own


def common_dir(root: Path) -> Path:
    return (root / read_git(root, "rev-parse", "--git-common-dir").strip()).resolve()


def check_all(root: Path) -> None:
    """Have Git look at every file again. The loop's folder began with its own index, so a mark that hides edits
    (assume-unchanged, skip-worktree) was set in there, and a merge would leave those edits out without a word."""
    rows = [r for r in read_git(root, "ls-files", "-v", "-z", exact=True).split("\0") if r]
    for option, names in (("--no-assume-unchanged", [r[2:] for r in rows if r[0].islower()]),
                          # one that is not there is outside a sparse checkout, not deleted
                          ("--no-skip-worktree", [r[2:] for r in rows if r[0] in "Ss" and
                                                  os.path.lexists(root / r[2:])])):
        for at in range(0, len(names), 200):
            git(root, "update-index", option, "--", *names[at:at + 200])


def changed(own: dict[str, Any]) -> list[str]:
    """The files that differ from where the loop started, committed or not."""
    root = Path(own["folder"])
    check_all(root)
    # names=[]: with its content filters off, every file that has one (Git LFS) would look changed
    names = read_git(root, "diff", "--name-only", "--no-ext-diff", "--no-textconv", "-z", own["base"], names=[],
                     exact=True)
    names += read_git(root, "ls-files", "--others", "--exclude-standard", "-z", exact=True)
    found = {*filter(None, names.split("\0")), *unseen(root)}
    return ["".join(c if c.isprintable() else "?" for c in n) for n in sorted(found)]


def links(listing: str) -> dict[str, str]:
    """The submodules in what ls-tree or ls-files --stage listed: which commit each is at."""
    rows = (row.partition("\t") for row in listing.split("\0") if row.startswith("160000 "))
    return {path: next(w for w in info.split() if len(w) >= 40) for info, _, path in rows}


def unseen(root: Path) -> list[str]:
    """Submodule folders with files but no repository: a new worktree has them empty, and Git reports nothing that is
    written there."""
    listed = links(read_git(root, "ls-files", "--stage", "-z", exact=True))
    return [p for p in listed if (root / p).is_dir() and not (root / p / ".git").exists() and any((root / p).iterdir())]


def left_behind(root: Path, into: Path, base: str) -> list[str]:
    """Repositories inside the loop's folder with work a merge would not bring: Git takes in only which commit each is
    at, and the commit itself would go with the folder."""
    started = links(read_git(root, "ls-tree", "-r", "-z", base, exact=True))
    untracked = read_git(root, "ls-files", "--others", "--exclude-standard", "-z", exact=True).split("\0")
    found = [name for name in untracked if name.endswith("/")]         # listed so only when it is a repository
    found += unseen(root)
    for path, commit in links(read_git(root, "ls-files", "--stage", "-z", exact=True)).items():
        here, there = root / path, into / path
        try:
            if (here / ".git").exists():
                require(not read_git(here, "status", "--porcelain", "--untracked-files=all").strip(), "Not committed.")
                commit = read_git(here, "rev-parse", "HEAD").strip()
            if commit != started.get(path):
                require((there / ".git").exists(), "Not there.")
                read_git(there, "cat-file", "-e", commit + "^{commit}")
        except WorkbenchError:
            found.append(path)
    return found


def taken_back(into: Path, base: str, branch: str) -> tuple[str, str] | None:
    """A commit of the loop, or a merge of one, that was reverted in *into*, and the revert. However it was merged: by
    us, by hand or from the web page. Reverts on the loop's own branch are its work and do not count."""
    tip = f"refs/heads/{branch}"
    own = set(read_git(into, "rev-list", f"{base}..{tip}").split())
    rows = [r.split() for r in read_git(into, "rev-list", "--parents", "HEAD", f"^{tip}").splitlines()]
    own |= {commit for commit, *parents in rows if own & set(parents[1:])}
    undone: list[str] = []
    log = read_git(into, "log", "--topo-order", "--format=%H%n%B%x00", "HEAD", f"^{tip}", exact=True)
    for entry in log.split("\0"):
        commit, _, text = entry.strip().partition("\n")
        if not commit or any(commit.startswith(u) for u in undone):
            continue                                   # a revert that was reverted itself
        for name in re.findall(r"[Tt]his reverts commit ([0-9a-f]{7,64})", text):
            undone.append(name)
            found = next((c for c in own if c.startswith(name)), "")
            if found:
                return found, commit
    return None


def merge(name: str) -> str:
    """Commit what the loop left uncommitted and merge its branch into the folder it was started from."""
    d, state = load(name)
    own = state["worktree"]
    require(own, f"Loop {name} worked in your own folder: there is nothing to merge.")
    with alone(d):
        root, into = Path(own["folder"]), Path(own["into"])
        require(root.is_dir(), f"{root} is gone.")
        require(into.is_dir() and common_dir(into) == Path(own["git"]), f"{into} is gone, or another repository now.")
        on = read_git(root, "branch", "--show-current").strip()
        require(on == own["branch"], f"{root} is no longer on {own['branch']} but on {on or 'no branch'}: "
                                     "look at it and merge it yourself.", 409)
        now = read_git(into, "branch", "--show-current").strip()
        require(now == own["onto"], f"The loop started from {own['onto']}, and {into} is on {now or 'no branch'} now. "
                                    "Switch back, then merge again.", 409)
        try:
            read_git(into, "merge-base", "--is-ancestor", own["base"], "HEAD")
        except WorkbenchError:
            raise WorkbenchError(f"{now} no longer has commit {own['base'][:12]}, which the loop started from "
                                 "(amended or reset?), and a merge would bring it back. Take what you want from "
                                 f"{root} yourself.", 409) from None
        back = taken_back(into, own["base"], on)
        if back:
            raise WorkbenchError(
                f"Work of this loop was merged before ({back[0][:12]}), and that was reverted ({back[1][:12]}). Git "
                "takes what was reverted for merged and would leave it out. Bring it back first, then merge again if "
                f"there is more: git -C {shlex.quote(str(into))} revert {back[1][:12]}\n"
                f"To leave it out on purpose, merge {on} yourself with git merge.", 409)
        # before the commit: a refusal should leave everything as it was
        require(not git(into, "status", "--porcelain=v1", "--untracked-files=no").strip(),
                f"{into} has uncommitted changes. Commit or stash them, then merge again.", 409)
        require(not read_git(root, "ls-files", "--unmerged").strip(),
                f"The loop left a merge with conflicts in {root}. Resolve it there, then merge again.", 409)
        nested = left_behind(root, into, own["base"])
        require(not nested, f"A merge would not bring what the loop did in the repositories inside {root}: "
                            f"{', '.join(nested)}. Take it from there yourself before you discard the loop.", 409)
        check_all(root)
        if git(root, "status", "--porcelain=v1", "--untracked-files=all").strip():
            sparse = read_git(root, "config", "--type=bool", "--default=false", "--get", "core.sparseCheckout").strip()
            git(root, "add", "-A", *(["--sparse"] if sparse == "true" else []), timeout=120)
            subject = " ".join(state["goal"].split())
            subject = subject if len(subject) <= 72 else subject[:71] + "…"
            try:
                git(root, "commit", "-m", subject, "-m", f"By otto loop {name}.", timeout=600)   # hooks may run tests
            except WorkbenchError as exc:
                raise WorkbenchError(f"The loop's work could not be committed in {root}, so nothing was merged. If a "
                                     "hook needs files that are only in your own folder, commit there yourself, then "
                                     f"merge again.\n\n{exc}", 409) from None
        if read_git(into, "rev-list", "--count", f"HEAD..refs/heads/{on}").strip() == "0":
            return f"Nothing to merge: {now} has all of {on} already.\nRemove its folder and branch: " \
                   f"otto loop --discard {name}"
        done = gitflow.merge_back(root, into)
        note = done["note"]
    return (f"{note}\n\n" if note else "") + (
            f"Merged {on} into {now} in {into}.\n"
            f"Undo it with a new commit: git -C {shlex.quote(str(into))} revert -m 1 {done['commit'][:12]}\n"
            "(to have it back after that, revert the new commit: Git will not merge the same work twice)\n"
            f"Remove its folder and branch: otto loop --discard {name}")


def discard(name: str) -> str:
    """Remove the loop's folder and branch, merged or not."""
    d, state = load(name)
    own = state["worktree"]
    require(own, f"Loop {name} worked in your own folder: there is nothing to remove.")
    with alone(d):
        # not the folder it was started from: that may itself be a worktree which is gone by now
        repo, root = Path(own["git"]), Path(own["folder"])
        gone = f"The repository is no longer at {repo}, so nothing was removed. The loop's folder: {root}"
        require(repo.is_dir(), gone)
        known = f"worktree {root}" in read_git(repo, "worktree", "list", "--porcelain").splitlines()
        tip = read_git(repo, "for-each-ref", "--format=%(objectname)", f"refs/heads/{own['branch']}").strip()
        require(known or tip or not root.exists(), gone)
        require(known or not root.exists(),
                f"Git no longer lists {root} as a folder of this repository, so nothing was removed. "
                "Delete it yourself if you do not need it, then discard again.", 409)
        for block in read_git(repo, "worktree", "list", "--porcelain").split("\n\n"):
            where = block.split("\n", 1)[0][len("worktree "):]
            require(where == str(root) or f"branch refs/heads/{own['branch']}" not in block.splitlines(),
                    f"{own['branch']} is checked out in {where}, so nothing was removed. Switch that folder to another "
                    "branch, then discard again.", 409)
        last = {tip[:12]} if tip else set()
        if known and root.is_dir():                    # it may have left its branch
            with contextlib.suppress(WorkbenchError):
                last.add(read_git(root, "rev-parse", "HEAD").strip()[:12])
        if known:
            git(repo, "worktree", "remove", "--force", "--", str(root), timeout=120)
        if tip:
            try:
                git(repo, "branch", "-D", "--", own["branch"])
            except WorkbenchError as exc:
                raise WorkbenchError(f"The loop's folder is removed, but its branch {own['branch']} is not (last "
                                     f"commit: {', '.join(sorted(last))}).\n\n{exc}", 409) from None
    if not known and not tip:
        return f"The folder and branch of loop {name} were gone already."
    return f"Removed the folder and branch of loop {name}. Last commit: {', '.join(sorted(last))}."


def discard_unused(own: dict[str, Any]) -> bool:
    """Nothing was tried: leave no folder behind. Without --force, so Git still refuses if there is something in it."""
    with contextlib.suppress(WorkbenchError, OSError):
        git(Path(own["git"]), "worktree", "remove", "--", own["folder"], timeout=120)
        git(Path(own["git"]), "branch", "-D", "--", own["branch"])
        return True
    return False


def finish(action: Callable[[str], str], name: str) -> int:
    try:
        print(action(name))
    except (WorkbenchError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped. Run it again to finish.", file=sys.stderr)
        return 130
    return 0


def main(cwd: Path, *, goal: str, check: str, review: bool, most: int, resume: str | None, overrides: dict[str, Any],
         like: str | None = None, minutes: float | None = None, worktree: bool = False) -> int:
    made = None                                        # only what was made here is ever cleaned up
    try:
        if resume:
            d, _ = load(resume)                        # refuses an ID that is a path, before anything is made there
        else:
            d = made = folder() / (time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6])
            d.mkdir(parents=True)
        with alone(d):
            return start(cwd, d, goal=goal, check=check, review=review, most=most, resume=resume, overrides=overrides,
                         like=like, minutes=minutes, worktree=worktree)
    except (WorkbenchError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Stopped before the loop began.", file=sys.stderr)
        return 130
    finally:
        if made and not (made / "loop.json").exists():             # it did not start
            with contextlib.suppress(OSError):
                (made / "lock").unlink(missing_ok=True)
                made.rmdir()
                made.parent.rmdir()                    # only when no other loop is in it


def start(cwd: Path, d: Path, *, goal: str, check: str, review: bool, most: int, resume: str | None,
          overrides: dict[str, Any], like: str | None, minutes: float | None, worktree: bool) -> int:
    from rich.console import Console
    err = sys.stderr
    if most < 1 or (minutes is not None and not 0 < minutes <= 10_000):
        print("--max takes a number from 1, --check-timeout minutes above 0.", file=err)
        return 2
    if resume:
        d, state = load(resume)
        if worktree and not state["worktree"]:
            print("That loop works in your own folder, and stays there.", file=err)
            return 2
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
        state = {**NEW, "goal": goal.strip(), "check": check, "review": review, "cwd": str(cwd), "sessions": []}
        before = ""
        try:
            state["base"] = read_git(cwd, "rev-parse", "--verify", "--quiet", "HEAD").strip() or None
        except (WorkbenchError, OSError):
            pass
        try:
            status = read_git(cwd, "status", "--porcelain", "--untracked-files=all")
            dirty = [line[3:] for line in status.splitlines() if line[3:]]
            state["dirty"] = dirty[:30] + ([f"and {len(dirty) - 30} more"] if len(dirty) > 30 else [])
            if dirty and state["base"] and not worktree:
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
    if worktree and not resume:
        cwd, state["worktree"] = separate(cwd, d.name)
        state["cwd"], state["base"] = str(cwd), state["worktree"]["base"]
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
    own, files, unread = state["worktree"], [], ""
    if own:
        try:
            files = changed(own)
        except (WorkbenchError, OSError) as exc:
            unread = "Git could not tell: " + (str(exc).strip().splitlines() or ["no reason given"])[0]
        if not rc and not state["sessions"] and not files and not unread and discard_unused(own):
            return rc
        more = f" and {len(files) - 20} more" if len(files) > 20 else ""
        print(f"Its folder: {own['folder']} (branch {own['branch']})\n"
              f"Changed there: {', '.join(files[:20]) or unread or 'nothing'}{more}")
    if state["sessions"]:
        print(f"Last session: {state['sessions'][-1]} (otto --resume {state['sessions'][-1]})")
    if (d / "notes.md").is_file():
        print(f"Notes: {d / 'notes.md'}")
    if rc:
        for evidence in filter(None, (state["check_output"], state["findings"])):
            print("\n" + evidence)
        print(f"\nGo on: otto loop --resume {d.name}")
    elif own:
        print(f"\nTake it into {own['into']}: otto loop --merge {d.name}")
    if own:
        print(f"Throw it away: otto loop --discard {d.name}")
    return rc
