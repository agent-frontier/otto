"""Git actions the person starts from the page's header and composer: the one-click action (commit, push, open a
pull request), the branch, and a worktree of its own for a new conversation. Nothing here runs for the model."""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote

from otto import workbench
from otto.runtime import auth
from otto.workbench import (WorkbenchError, filters, git, git_root, push_target, read_git, require, run,
                                status_rows)

_PRS: dict[tuple[str, str], tuple[float, dict[str, Any] | None]] = {}
_PRS_LOCK = threading.Lock()
PR_TTL = 60.0
MERGE = ("--no-ff", "--commit", "--no-squash", "--no-autostash", "--no-edit")
MERGE_SECONDS = 600                                    # its hooks may run tests


def web_url(remote: str) -> str | None:
    """The web page of a GitHub (or GitHub-like) remote, for its compare and pull request pages."""
    remote = remote.strip()
    found = (re.fullmatch(r"[\w.-]+@([\w.-]+):([\w./-]+?)(?:\.git)?/?", remote)
             or re.fullmatch(r"(?:https|ssh)://(?:[^@/]+@)?([\w.-]+)(?::\d+)?/([\w./-]+?)(?:\.git)?/?", remote))
    return f"https://{found.group(1)}/{found.group(2)}" if found else None


def _try(root: Path, *args: str) -> str:
    """A read the header makes by itself: nothing the repository's config names is run (workbench.read_git)."""
    try:
        # names=[]: none of the commands the header reads with converts file contents, so no filter applies
        return read_git(root, *args, names=[]).strip()
    except WorkbenchError:
        return ""


def default_branch(root: Path, remote: str) -> str:
    head = _try(root, "symbolic-ref", "--quiet", "--short", f"refs/remotes/{remote}/HEAD") if remote else ""
    if head:
        return head.split("/", 1)[-1]
    branches = set(_try(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines())
    return next((b for b in ("main", "master", "trunk") if b in branches), "")


def pull_request(root: Path, branch: str) -> dict[str, Any] | None:
    """The open or last pull request of *branch*, through the GitHub CLI when it is installed and signed in. A
    minute's cache: the header asks after every turn, and `gh` asks the network."""
    if not branch or branch.startswith("-") or not shutil.which("gh"):
        return None
    key = (str(root), branch)
    with _PRS_LOCK:
        cached = _PRS.get(key)
        if cached and time.monotonic() - cached[0] < PR_TTL:
            return cached[1]
    found = None
    try:
        out = run(root, ["gh", "pr", "view", branch, "--json", "number,url,state,title"], timeout=8)
        data = json.loads(out)
        if isinstance(data, dict) and data.get("url"):
            found = {k: data.get(k) for k in ("number", "url", "state", "title")}
    except (WorkbenchError, ValueError):
        found = None
    with _PRS_LOCK:
        _PRS[key] = (time.monotonic(), found)
    return found


def forget_pull_request(root: Path, branch: str) -> None:
    with _PRS_LOCK:
        _PRS.pop((str(root), branch), None)


def main_worktree(root: Path) -> Path:
    first = _try(root, "worktree", "list", "--porcelain").split("\n", 1)[0]
    return Path(first[len("worktree "):]).resolve() if first.startswith("worktree ") else root


def summary(cwd: Path, pr: bool = True) -> dict[str, Any]:
    """What the header and the composer show about the repository *cwd* is in, and the one action offered."""
    try:
        root = git_root(cwd)
    except WorkbenchError:
        return {"repo": False}
    branch = _try(root, "branch", "--show-current")
    files = [r["path"] for r in status_rows(root, filters(root))]
    remotes = _try(root, "remote").splitlines()
    upstream = _try(root, "rev-parse", "--abbrev-ref", "@{upstream}")
    ahead = behind = 0
    if upstream:
        counts = _try(root, "rev-list", "--left-right", "--count", "HEAD...@{upstream}").split()
        if len(counts) == 2:
            ahead, behind = int(counts[0]), int(counts[1])
    else:
        ahead = int(_try(root, "rev-list", "--count", "HEAD") or 0) if branch else 0
    remote = upstream.split("/", 1)[0] if upstream else ("origin" if "origin" in remotes else
                                                           (remotes[0] if remotes else ""))
    base = default_branch(root, remote)
    main = main_worktree(root)
    out = {"repo": True, "root": str(root), "branch": branch, "changes": len(files), "upstream": upstream,
           "changed": files[:20],
           "ahead": ahead, "behind": behind, "remote": remote, "default": base,
           "web": web_url(_try(root, "remote", "get-url", remote)) if remote else None,
           "worktree": main != root, "main": str(main), "gh": bool(shutil.which("gh")),
           "branches": _try(root, "for-each-ref", "--sort=-committerdate",
                            "--format=%(refname:short)", "refs/heads").splitlines(),
           "pr": pull_request(root, branch) if pr and remote and branch and branch != base else None}
    target = push_target(root, branch) if upstream else None
    out["push_to"] = (f"{target[0]}/{target[1][len('refs/heads/'):]}" if target
                      else f"{remote}/{branch}" if remote and branch and not upstream else "")
    out["quick"] = quick_action(out)
    return out


def quick_action(s: dict[str, Any]) -> dict[str, Any]:
    """The header's one button, after the state of the branch: what most people do next with it. The person still
    confirms what it does (a commit asks for its message, a push or a pull request says where it goes)."""
    def hint(label: str, why: str) -> dict[str, Any]:
        return {"label": label, "action": None, "hint": why}

    if not s.get("repo"):
        return hint("Commit", "This folder is not a Git repository.")
    if not s["branch"]:
        return hint("Commit", "Switch to a branch first (the repository is on a detached HEAD).")
    open_pr = bool(s.get("pr") and str(s["pr"].get("state", "")).upper() == "OPEN")
    on_default = s["branch"] == s.get("default")
    if s["changes"]:
        if not s["remote"] or s["behind"]:
            return {"label": "Commit", "action": "commit"}
        if open_pr or on_default:
            return {"label": "Commit & push", "action": "commit-push"}
        return {"label": "Commit, push & PR", "action": "commit-push-pr"}
    if not s["remote"]:
        return hint("Commit", "Nothing to commit, and no remote to push to.")
    if s["behind"] and s["ahead"]:
        return hint("Sync", "The branch and its upstream have diverged: pull or rebase in the terminal.")
    if s["behind"]:
        return {"label": "Pull", "action": "pull"}
    if s["ahead"]:
        if open_pr or on_default:
            return {"label": "Push", "action": "push"}
        return {"label": "Push & create PR", "action": "push-pr"}
    if open_pr:
        return {"label": "View PR", "action": "view-pr"}
    if not on_default and s.get("upstream"):
        return {"label": "Create PR", "action": "pr"}
    return hint("Up to date", "Nothing to commit or push.")


def commit_all(root: Path, message: str) -> str:
    require(isinstance(message, str) and message.strip(), "Write a commit message.")
    git(root, "add", "--all")
    return git(root, "commit", "-m", message[:10000], timeout=120)


REMOTE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,199}")


def remote_name(raw: Any, remotes: list[str]) -> str:
    """A remote the repository has configured, by its exact name: never an option, an empty or an unknown name."""
    require(isinstance(raw, str) and REMOTE_NAME.fullmatch(raw) and ".." not in raw, "Invalid remote name.")
    require(raw in remotes, "Choose a configured remote.")
    return raw


def _valid_branch(root: Path, name: str) -> bool:
    return bool(name) and not name.startswith("-") and _try(root, "check-ref-format", "--branch", name) == name


def push_plan(root: Path, upstream: Any = None) -> tuple[str, str, str, bool]:
    """Where a push of the current branch goes: (branch, remote, remote branch, set upstream). Read from the
    repository's state alone, so it can be shown before the person confirms and checked again right before."""
    branch = _try(root, "branch", "--show-current")
    require(branch, "Switch to a branch before pushing.")
    require(_valid_branch(root, branch), "Invalid branch name.")
    remotes = _try(root, "remote").splitlines()
    require(remotes, "Add a remote in the Git panel before pushing.")
    if upstream is not None:
        return branch, remote_name(upstream, remotes), branch, True
    if _try(root, "rev-parse", "--abbrev-ref", "@{upstream}"):
        target = push_target(root, branch)
        require(target, "Git's configuration does not name one branch this push would update. Push from a terminal.",
                409)
        return branch, remote_name(target[0], remotes), target[1][len("refs/heads/"):], False
    return branch, remote_name("origin" if "origin" in remotes else remotes[0], remotes), branch, True


def push(root: Path, upstream: Any = None, expect: Any = None) -> str:
    """Push the current branch to the one remote branch push_plan() names, as one explicit refspec after `--`: a
    remote or branch name can never be read as an option, and push.default or a remote's push refspecs cannot
    widen it. *expect* ("remote/branch", as the confirmation showed it) must still be the target, or nothing is
    pushed and the person confirms again."""
    branch, remote, into, track = push_plan(root, upstream)
    if expect is not None:
        require(isinstance(expect, str) and expect == f"{remote}/{into}",
                f"The push target changed to {remote}/{into} after you confirmed. Nothing was pushed; "
                "check the branch and remote, then push again.", 409)
    require(_valid_branch(root, into), "Invalid remote branch name.")
    # The repository's config does not choose the program run on the other side of a local or SSH remote (a
    # command-line --receive-pack wins over remote.<name>.receivepack; a -c one would not), nor an ext:: transport.
    return run(root, [*workbench.GIT, "-c", "protocol.ext.allow=never", "push", "--receive-pack=git-receive-pack",
                      *(["--set-upstream"] if track else []), "--", remote,
                      f"refs/heads/{branch}:refs/heads/{into}"], timeout=120)


def create_pr(root: Path, title: str = "", body: str = "", expect: Any = None) -> dict[str, Any]:
    """A pull request of the current branch into the default one: with the GitHub CLI when there is one, else the
    compare page in the browser, where the person writes it."""
    s = summary(root, pr=False)
    require(s["branch"] and s["branch"] != s["default"],
            f"Create a branch for this work first: pull requests go into {s['default'] or 'the default branch'}.")
    if not s["upstream"] or s["ahead"]:
        push(root, expect=expect)
    forget_pull_request(root, s["branch"])
    if s["gh"]:
        args = ["gh", "pr", "create", "--head", s["branch"]]
        args += ["--base", s["default"]] if s["default"] else []
        args += ["--title", title[:300], "--body", body[:20000]] if title.strip() else ["--fill"]
        out = run(root, args, timeout=120)
        url = next((w for w in reversed(out.split()) if w.startswith("https://")), "")
        return {"url": url, "output": out, "created": True}
    require(s["web"], "Install the GitHub CLI (gh), or add a GitHub remote, to open a pull request from here.")
    base, head = quote(s["default"] or "main", safe=""), quote(s["branch"], safe="")
    return {"url": f"{s['web']}/compare/{base}...{head}?expand=1", "created": False}


def branch_name(raw: Any) -> str:
    require(isinstance(raw, str) and raw.strip(), "Name the branch.")
    name = raw.strip()
    require(not name.startswith("-") and len(name) <= 200, "Invalid branch name.")
    return name


def new_worktree(project: Path, branch: str, base: str = "") -> Path:
    """A worktree of *project*'s repository on a new *branch* (from *base*, else from what is checked out), in
    ~/.otto/worktrees/<repository>/: its own files and index, the same history."""
    root = git_root(project)
    branch = branch_name(branch)
    git(root, "check-ref-format", "--branch", branch)
    require(branch not in _try(root, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines(),
            f"A branch named {branch} already exists. Choose another name.", 409)
    if base:
        require(not base.startswith("-"), "Invalid base branch.")
        git(root, "rev-parse", "--verify", "--quiet", base + "^{commit}")
    parent = auth.home() / "worktrees" / (re.sub(r"[^A-Za-z0-9_.-]", "-", root.name) or "repository")
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / (re.sub(r"[^A-Za-z0-9_.-]", "-", branch)[:60] + "-" + format(time.time_ns() % 16**6, "06x"))
    git_group(root, "worktree", "add", "-b", branch, str(target), *([base] if base else []), timeout=120)
    return target.resolve()


class StillRunning(WorkbenchError):
    """Git was not stopped and goes on by itself, so nothing can be said yet about how it ends."""


def git_group(cwd: Path, *args: str, timeout: int, stoppable: Callable[[], bool] = lambda: True) -> str:
    """Git in a process group of its own. Stopped, by the person or by *timeout*, it goes with all it started: a
    checkout that outlives the git we asked would go on writing. While it is not *stoppable*, Ctrl-C and SIGTERM do
    not end it, and it even survives us: Git leaves half of the files written and its lock behind."""
    from otto import inputs
    asked: list[int] = []
    held = {}
    with tempfile.TemporaryFile() as out:
        if threading.current_thread() is threading.main_thread():              # only there can a handler be set
            for which in (signal.SIGINT, signal.SIGTERM):
                held[which] = signal.signal(which, lambda number, _: asked.append(number))
        try:
            proc = subprocess.Popen([*workbench.GIT, *args], cwd=cwd, stdin=subprocess.DEVNULL, stdout=out,
                                    stderr=subprocess.STDOUT, start_new_session=True, env=workbench.git_env())
            ends = time.monotonic() + timeout
            while True:
                try:
                    proc.wait(0.1)
                    break
                except subprocess.TimeoutExpired:
                    late = time.monotonic() > ends
                if not asked and not late:
                    continue
                if stoppable():
                    if hasattr(os, "killpg"):
                        inputs.stop_shell(proc)
                    else:                                  # Windows
                        proc.kill()
                        proc.wait()
                    if asked:
                        raise KeyboardInterrupt
                    raise WorkbenchError(f"Git was stopped after {timeout} seconds.", 409)
                if late:
                    raise StillRunning(f"Git is still at work in {cwd} after {timeout} seconds (process {proc.pid}). "
                                       "It was left running; look there when it has ended.", 409)
                asked.clear()
                print("Git is writing the files; that is not stopped halfway.", file=sys.stderr)
        except OSError:
            raise WorkbenchError("Could not start git. Is it installed?", 409) from None
        finally:
            for which, handler in held.items():
                signal.signal(which, handler)
        out.seek(0)
        text = out.read().decode("utf-8", "replace")
    require(proc.returncode == 0, text[-4000:] or "The operation failed.", 409)
    return text[:1_000_000]


def in_the_way(main: Path, commit: str) -> list[str]:
    """What going on to *commit* would write over in *main* though Git does not track it there. Git itself refuses only
    for files that are not ignored: an ignored one, a local .env or database, is replaced without a word. So are edits
    in a file marked assume-unchanged."""
    incoming = read_git(main, "diff", "--name-only", "--no-renames", "--no-ext-diff", "--no-textconv",
                        "--diff-filter=d", "-z", "HEAD", commit, exact=True)
    tracked = set(read_git(main, "ls-files", "-z", exact=True).split("\0"))
    touched = read_git(main, "diff", "--name-only", "--no-renames", "--no-ext-diff", "--no-textconv", "-z",
                       "HEAD", commit, exact=True).split("\0")            # a deletion loses such edits as well
    unchecked = {row[2:] for row in read_git(main, "ls-files", "-v", "-z", exact=True).split("\0") if row[:1].islower()}
    found = unchecked & set(touched)
    for name in filter(None, incoming.split("\0")):
        parts = name.split("/")
        for n in range(1, len(parts) + 1):
            part = "/".join(parts[:n])
            path = main / part
            if part in tracked or not os.path.lexists(path):
                break
            if path.is_dir() and not path.is_symlink():
                # on the way to the file; in its place only what Git does not track would be lost
                if n < len(parts) or not read_git(main, "ls-files", "--others", "-z", "--", part, exact=True):
                    continue
            found.add(part)
            break
    return sorted(found)


def asks_hooks(main: Path) -> bool:
    """Whether a merge in *main* asks a hook before it is made."""
    # not read_git: it turns hooks off, and would name that as their folder
    folder = main / git(main, "rev-parse", "--git-path", "hooks").strip()
    return any(os.access(folder / name, os.X_OK) for name in ("pre-merge-commit", "prepare-commit-msg", "commit-msg"))


def merged(main: Path, before: str, tip: str, names: tuple[str, str], sign: bool) -> str:
    """The commit that merges *tip* into *before*, made in a temporary worktree: a conflict is found there, so there is
    nothing to undo in the person's folder. No hooks: they may need what only that folder has, as node_modules."""
    branch, target = names
    parent = auth.home() / "worktrees"
    parent.mkdir(parents=True, exist_ok=True)
    place = Path(tempfile.mkdtemp(prefix="merge-", dir=parent)).resolve()
    quiet = ("-c", f"core.hooksPath={os.devnull}")
    try:
        git_group(main, *quiet, "worktree", "add", "--detach", str(place), before, timeout=MERGE_SECONDS)
        try:
            out = git_group(place, *quiet, "merge", *MERGE, *([] if sign else ["--no-gpg-sign"]),
                            "-m", f"Merge branch '{branch}' into {target}", tip, timeout=MERGE_SECONDS)
        except WorkbenchError as exc:
            found = _try(place, "diff", "--name-only", "--diff-filter=U").splitlines()
            more = f" and {len(found) - 8} more" if len(found) > 8 else ""
            why = f"conflicts in {', '.join(found[:8])}{more}" if found else "did not go through"
            raise WorkbenchError(f"The merge into {target} {why}; nothing changed in {main}. To resolve it, merge "
                                 f"{branch} there in a terminal.\n\n{exc}", 409) from None
        commit = _try(place, "rev-parse", "HEAD")
        require(commit and _try(place, "rev-list", "--count", f"HEAD..{tip}") == "0",
                f"Git did not make the merge into {target}; nothing changed in {main}.\n\n{out}", 409)
        return commit
    except KeyboardInterrupt:
        raise WorkbenchError(f"The merge into {target} was stopped; nothing changed in {main}.", 409) from None
    finally:
        with contextlib.suppress(WorkbenchError):          # twice: also one whose checkout was cut short is locked
            git(main, "worktree", "remove", "--force", "--force", "--", str(place), timeout=120)
        shutil.rmtree(place, ignore_errors=True)


def merge_commit(main: Path, before: str, tip: str) -> str:
    """The commit since *before* that merged *tip*: not always HEAD, for a post-merge hook may commit too."""
    for row in read_git(main, "rev-list", "--reverse", "--merges", "--parents", f"{before}..HEAD").splitlines():
        commit, *parents = row.split()
        if tip in parents[1:]:
            return commit
    return _try(main, "rev-parse", "HEAD")


def unfinished(main: Path, target: str, problem: str) -> str:
    """What a merge that was not made left in *main*. Nothing is undone here: a reset could take what the person or a
    hook wrote there meanwhile. Git's own ways on are named, and none that would move the branch."""
    if _try(main, "rev-parse", "--verify", "--quiet", "MERGE_HEAD"):
        text = (f"The merge into {target} is not finished: a hook refused it, or it was stopped. Its changes are "
                f"staged in {main}. To finish it there: git commit. To drop it, with all that is staged: git merge --abort "
                "(if a hook edited the same files, git add them first).")
    elif read_git(main, "diff-index", "--cached", "--name-only", "HEAD").strip():
        # stopped in the first hook: Git has not noted yet that this is a merge, and git commit would not make one
        text = (f"The merge into {target} was stopped before it was made. Its changes are staged in {main}. To drop "
                "them, with all that is staged: git reset --merge. Then merge again.")
    elif git(main, "status", "--porcelain=v1", "--untracked-files=no").strip():
        text = f"The merge into {target} was not made, and {main} has uncommitted changes: see git status there."
    else:
        text = f"The merge into {target} was not made, and {main} has no uncommitted changes. Merge again."
    return f"{text}\n\n{problem}"


def merge_back(worktree: Path, into: Path | None = None) -> dict[str, Any]:
    """Merge the branch of a linked worktree into the branch checked out in *into*, else the main folder. The merge is
    tried elsewhere first, so a conflict never reaches that folder; it then goes on to the result (a fast-forward), or
    makes the same merge itself when the person's hooks have a say in it."""
    root = git_root(worktree)
    main = into or main_worktree(root)
    require(main != root, "This conversation is not in a linked worktree.")
    branch = _try(root, "branch", "--show-current")
    require(branch, "The worktree is not on a branch.")
    require(not branch.startswith("-"), "Invalid branch name.")
    require(not git(root, "status", "--porcelain=v1", "--untracked-files=no").strip(),
            "Commit the worktree's changes first: only commits are merged.", 409)
    target = _try(main, "branch", "--show-current")
    require(target, "The main folder is not on a branch.", 409)
    require(target != branch, "The main folder has this branch checked out already.", 409)
    require(not git(main, "status", "--porcelain=v1", "--untracked-files=no").strip(),
            f"The main folder ({main}) has uncommitted changes. Commit or stash them, then merge again.", 409)
    for head, what in (("MERGE_HEAD", "merge"), ("CHERRY_PICK_HEAD", "cherry-pick"), ("REVERT_HEAD", "revert")):
        # one that was resolved to our side has a clean status
        require(not _try(main, "rev-parse", "--verify", "--quiet", head),
                f"A {what} is in progress in {main}. Finish or abort it first.", 409)
    before = _try(main, "rev-parse", "HEAD")
    tip = _try(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}")          # a tag may have its name
    if _try(main, "rev-list", "--count", f"HEAD..{tip}") == "0":
        return {"output": "Already up to date.", "into": target, "main": str(main), "branch": branch, "commit": before,
                "note": ""}
    hooked = asks_hooks(main)
    commit = merged(main, before, tip, (branch, target), sign=not hooked)
    lost = in_the_way(main, commit)
    more = f" and {len(lost) - 8} more" if len(lost) > 8 else ""
    require(not lost, f"The merge would write over files in {main} that Git does not track, or was told not to check: "
                      f"{', '.join(lost[:8])}{more}. Move them away, then merge again.", 409)
    require((_try(main, "rev-parse", "HEAD"), _try(main, "branch", "--show-current")) == (before, target),
            f"{main} got a new commit or another branch meanwhile; nothing changed there. Merge again.", 409)

    empty = not read_git(main, "diff-tree", "-r", "--name-only", before, commit).strip()

    def written() -> bool:
        """Git has all files in place, and is at most still in a hook: it writes its index after the files."""
        try:
            return (empty or bool(read_git(main, "diff-index", "--cached", "--name-only", "HEAD").strip())
                    or _try(main, "rev-list", "--count", f"HEAD..{tip}") == "0")
        except WorkbenchError:
            return False
    how = [*MERGE, "-m", f"Merge branch '{branch}' into {target}", tip] if hooked else [
        "--ff-only", "--no-squash", "--no-autostash", commit]
    out, problem = "", ""
    try:
        out = git_group(main, "merge", *how, timeout=MERGE_SECONDS, stoppable=written)
    except StillRunning:
        raise
    except (WorkbenchError, KeyboardInterrupt) as exc:
        problem = str(exc) or "Stopped by you."
    if _try(main, "rev-list", "--count", f"HEAD..{tip}") != "0":
        raise WorkbenchError(unfinished(main, target, problem or out), 409)
    # a post-merge hook
    note = f"The merge is made, but Git did not end well after it: {problem}" if problem else ""
    return {"output": out, "into": target, "main": str(main), "branch": branch,
            "commit": merge_commit(main, before, tip), "note": note}
