# Contributing

Otto is an independent fork. Start with the [project goals](docs/why.md), [contributor rules](AGENTS.md)
and [code of conduct](CODE_OF_CONDUCT.md).

## Before you write code

For a large change, start a draft pull request explaining the user problem and how you will check the result.

Otto has one design rule: **minimal for the model, complete for the human.**

- Changes that serve the person at the keyboard (display, sessions, undo, export, providers, installation) are
  welcome.
- Changes that decide something for the model are out of scope: plan mode, todo tools, built-in sub-agents, automatic
  compaction, per-command approval prompts, fixed poll intervals.
- Changes to what the model sees (the system prompt in `src/otto/prompt.md`, the tool descriptions, the status
  line, harness notes) change benchmark behaviour. Such a pull request needs benchmark evidence that it helps.

The planned [Wiggum workflow](docs/wiggum.md) is started by a person, outside the agent.
It should not add tools to the model's
session, decide how it must solve a task or silently change its instructions.

## Pull requests

```bash
make setup
make check
make browser
```

Use `make help` for the full list. While iterating, run `make test PYTEST_ARGS=tests/test_runtime.py`
or `make browser PYTEST_ARGS=tests/test_web_composer.py`. See [CI](docs/ci.md) for failure diagnostics.

Both suites must pass before merging code changes. In addition:

- Add or update a test for any change in behaviour. Tests run offline against the scripted fake model APIs in
  `tests/`.
- `src/otto/runtime/` uses only the standard library and must import on Python 3.9.
- Do not edit [CHANGELOG.md](CHANGELOG.md) in ordinary pull requests; maintainers update it at release time.
- Keep a pull request to one change, and keep open pull requests to 2-3 at a time so reviews stay thorough.
- For visual or interactive changes (CLI/TUI, web UI, desktop, HTML export), attach a before/after screenshot,
  terminal snippet, or short recording in the pull request description.

AI-assisted pull requests are welcome. Please test the change yourself, describe in plain language what changed and
how you verified it, and be ready to follow up on review questions. Run your agent from the repository root so it
loads [AGENTS.md](AGENTS.md), and disclose AI assistance in the pull request template.

## Layout

```
src/otto/runtime/    stdlib-only agent loop (agent.py, providers.py, auth.py, run.sh); also runs in task containers
src/otto/cli.py      command line; ui.py the interactive session; tui.py the input area and pickers;
                         session.py sessions and first-message context; export.py the HTML export
src/otto/control.py  a session driven by a program; server.py and web/ the browser interface on top of it
src/otto/mcp.py      MCP client behind `otto mcp`
desktop/                 Electron shell around `otto web`
src/otto/prompt.md   system prompt ({transcript_path} and {image_part} are filled in at startup)
src/otto/integrations/harbor.py   Harbor adapter for benchmark runs
tests/                   offline tests against scripted fake model APIs
```

The runtime needs only Python 3.9+ and no packages, so the code that ships is the code that runs in benchmark
containers.

## Reporting bugs

See [support](SUPPORT.md) for what to include. Never attach a raw session or account file.

Security problems are not reported in issues: see [SECURITY.md](SECURITY.md).

## Releases

See [the release checklist](docs/releasing.md) for mandatory checks, desktop dependency overrides and platform targets.
