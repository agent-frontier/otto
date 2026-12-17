<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-header-dark.svg?v=otto-3">
    <img src="docs/assets/readme-header-light.svg?v=otto-3" alt="Otto" width="440">
  </picture>
</p>

<p align="center">
  <img src="docs/assets/hero.jpg" alt="A yellow school bus with a lightning stripe on a desert highway at sunset">
</p>

# Otto

<!-- otto:why -->
Most projects take more than one try. Starting fresh helps, but it shouldn't mean losing what worked.

Otto gives a model Bash to run commands and a conversation it can edit. You set the goal.
The model chooses how to get there, what to remember and which tools to build along the way.
<!-- /otto:why -->

[Project](https://agent-frontier.github.io/otto/) · [Search the wiki](https://agent-frontier.github.io/otto/wiki/)
· [Glossary](docs/glossary.md) · [Roadmap](ROADMAP.md) · [Safety](docs/security.md)

[Español](README.es.md) · [Français](README.fr.md) · [日本語](README.ja.md) · [한국어](README.ko.md) ·
[简体中文](README.zh-CN.md)

## Why a fork?

We want to make it cheap to try another approach without putting the first one at risk.
Imagine reconciling two exports that contain the same order. One attempt counts it twice. A totals check
catches the mistake. Another agent starts fresh, sees the failed check and tries a different method.
You get a result you can verify, not a long chat to untangle.

<!-- otto:status -->
| Status | What you can expect |
|---|---|
| Available now | Terminal, browser and desktop sessions, editable history, usage and file checkpoints. |
| Experimental | Connect your GitHub Copilot subscription through an optional Python library. |
| Planned | A native Windows app, isolated parallel attempts, independent checks and shared lessons. |
<!-- /otto:status -->

## Start here

<!-- otto:start -->
Use a Linux or macOS terminal. On Windows, [WSL2](https://learn.microsoft.com/en-us/windows/wsl/install)
runs Linux on your PC. Open its Linux terminal, not PowerShell. Install [Git](https://git-scm.com/downloads)
to copy the project and [uv](https://docs.astral.sh/uv/) to set up Python.

**Otto is not sandboxed.** Commands run with your permissions, without a prompt. Use a disposable
environment for untrusted work. Trusting a folder controls which instructions load, not what Bash can do.

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

The last command prints `otto` and the version without calling a model. Don't install the unrelated
`otto` package from PyPI.
<!-- /otto:start -->

Choose a [model service](docs/usage.md#providers), or follow the [Copilot guide](docs/copilot.md)
(Python 3.11+). Run `uv run --no-sync otto` for a terminal session or `uv run --no-sync otto web` for the browser.
Otto uses `~/.otto` by default. It does not import another app's sessions or sign-in.

## Go deeper

From a checkout, `make build` produces the source archive and wheel in `dist/`. `make check` runs lint,
the Python 3.9 runtime check and the offline core suite. Use `make help` for browser and desktop targets.

- [Why Otto](docs/why.md) · [How fresh attempts would work](docs/wiggum.md) · [Planned learning](docs/learning.md)
- [Commands and shortcuts](docs/usage.md) · [Settings](docs/config.md) · [Gateways](docs/gateway.md)
- [Browser](docs/web-ui.md) · [Workbench](docs/workbench.md) · [Desktop build](desktop/README.md) (Node 22.12+)
- [Containers](docs/container.md) · [Editor integration](docs/acp.md) · [Contributing](CONTRIBUTING.md)

Otto started as a fork of [Microsoft FreeHand](https://github.com/microsoft/FreeHand). It is independently
maintained. [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
