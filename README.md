<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/readme-header-dark.svg?v=otto-1">
    <img src="docs/assets/readme-header-light.svg?v=otto-1" alt="Otto" width="440">
  </picture>
</p>

# Otto

<!-- otto:why -->
Most projects take more than one try. Starting fresh helps, but it shouldn't mean losing what worked.

Otto gives a model a Bash shell and a conversation it can edit. You set the goal. The model chooses how
to get there, what to keep in context and which tools to build along the way.
<!-- /otto:why -->

[Project](https://agent-frontier.github.io/otto/) · [Wiki](docs/README.md) · [Safety](docs/security.md)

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
| Available now | Terminal and browser sessions, editable context, usage, checkpoints and an Electron workbench. |
| Experimental | GitHub Copilot through the optional Python SDK adapter. |
| Planned | Rust and Tauri, isolated parallel attempts, independent checks and shared lessons. |
<!-- /otto:status -->

## Start here

<!-- otto:start -->
Use Linux, macOS or WSL2 on Windows. You'll need Git and [uv](https://docs.astral.sh/uv/).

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

Choose a [connection](docs/usage.md#providers), or follow the [Copilot guide](docs/copilot.md)
(Python 3.11+). Run `uv run otto` for a terminal session or `uv run otto web` for the browser.
Otto uses `~/.otto` by default. It does not import another app's sessions or sign-in.

## Go deeper

From a checkout, `make build` produces the source archive and wheel in `dist/`. `make check` runs lint,
the Python 3.9 runtime check and the offline core suite. Use `make help` for browser and desktop targets.

- [Why Otto](docs/why.md) · [Wiggum loops](docs/wiggum.md) · [Learning and privacy](docs/learning.md)
- [Commands and shortcuts](docs/usage.md) · [Settings](docs/config.md) · [Gateways](docs/gateway.md)
- [Browser](docs/web-ui.md) · [Workbench](docs/workbench.md) · [Desktop build](desktop/README.md) (Node 22.12+)
- [Containers](docs/container.md) · [Editor integration](docs/acp.md) · [Contributing](CONTRIBUTING.md)

Otto started as a fork of [Microsoft FreeHand](https://github.com/microsoft/FreeHand). It is independently
maintained. [MIT license](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)
