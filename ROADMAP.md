# Otto roadmap

**Next: T2, prove one real Copilot step against a local fake service.**
The [implementation plan](.wgm/IMPLEMENTATION_PLAN.md) is the task list. Update it, not this overview, after each loop.

The goal is to give an agent room to try a different approach without losing the last useful result.
Otto should keep evidence, check the outcome independently and leave the decision to use it with you.

## Where we paused

| State | What works |
|---|---|
| Usable now | Python terminal and browser, Electron workbench and optional Python Copilot adapter |
| Published | [Homepage][home] and [searchable wiki][wiki] |
| Proven in WSL2 | Rust loads the pinned native Copilot runtime, verifies a ping and shuts down without signing in |
| Not yet proven | Rust model calls, tool handoff, account sign-in or the production bundle |

## Use Otto to build Otto

Clone into the Linux filesystem, not a shared Windows virtual environment. Use Git, Make and
[uv](https://docs.astral.sh/uv/). Start from a clean working copy you are comfortable letting the model edit.

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
make setup
make run ARGS=--version
make copilot-web
```

Open the private URL printed in the terminal. Choose **Models → Add connection → GitHub Copilot**.
For terminal use, follow [the Copilot guide](docs/copilot.md). Sign-in and inference are separate from tests.
**The current Otto runs Bash with your permissions.** Use a disposable checkout and inspect changes before pushing.
Don't copy a Windows `.venv`, `target`, `build`, account directory or credentials into the new checkout.

For native work, install the [Linux build prerequisites](docs/build.md#native-sdk-development-check)
and run `make native-check`. The first run needs network access to get the pinned components. The test needs
neither a model nor an account. A new machine should repeat it before starting T2.

Paste this into the current Otto app for a first pass:

> Work on T2 only. Read AGENTS.md, the T2 entry in .wgm/IMPLEMENTATION_PLAN.md and .wgm/specs/engine.md.
> Use the existing native bootstrap and tests/test_copilot_sdk_contract.py as references. Prove that the Rust
> SDK returns a single Bash request without executing it and accepts an edited result on the next step.
> Use only a loopback fake, never a real model endpoint. Do not open .wgm/scenarios, change the prompt or
> weaken tests. Run the task's gate, record the evidence or blocker and stop for review. Do not push.

That is a normal prompt for the existing app. It does **not** require a built-in `/wgm` command.

## Direction

| Tasks | Outcome | Why |
|---|---|---|
| T2-T4 | Rust Copilot adapter and editable inner loop | Keep one Bash tool; avoid a second autonomous agent. |
| T5-T9 | Private revisions, container workers, CLI and Windows window | Compare attempts without sharing edits. |
| T10-T16 | Projects, Beads and Wiggum loops | Recover from interruptions without repeating accepted work. |
| T17-T20 | Isolated Rust variants and shared lessons | Keep methods that improve results, not just confident claims. |
| T21-TZ | Workbench, packaging and an end-to-end demo | Make one download work without a developer toolchain. |

The proposed [native architecture](docs/architecture.md) keeps the model connection outside worker containers.
[Wiggum loops](docs/wiggum.md) would run a bounded number of independent attempts. The
[learning design](docs/learning.md) keeps executable changes project-local and shares verified hints only.
[Glossary](docs/glossary.md) explains `jj`, `bd`, Podman and other terms.

**Separate owner work:** the public Pages wiki is live. GitHub's separate Wiki tab still needs a first Home
page linking there. Before a software release, confirm private reporting, signing and redistribution terms.

[home]: https://agent-frontier.github.io/otto/
[wiki]: https://agent-frontier.github.io/otto/wiki/
