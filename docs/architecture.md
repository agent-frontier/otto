# Native architecture

**Under design, not a shopping list.** To try Otto today, follow [Start here](start.md).
The [native SDK check](build.md#native-sdk-development-check) can start the runtime offline. It does not
replace the current app. The desktop uses [Electron](https://www.electronjs.org/docs/latest/) to put the same Python
service as `otto web` in a window. The new design separates the window from the program that runs tasks.

## Where would my task run?

[Tauri](https://v2.tauri.app/start/) would display the workbench in a Windows window using
[WebView2](https://learn.microsoft.com/en-us/microsoft-edge/webview2/), Windows' built-in web renderer.
[WSL2](https://learn.microsoft.com/en-us/windows/wsl/about) runs Linux on Windows, so that window and a
Linux terminal could reach the same **supervisor**: the program that schedules tasks and enforces limits.
We're writing it in [Rust](https://rust-lang.org/learn/get-started/).

```text
Windows Tauri window ── WSL2 ──┐
Linux command line ────────────┴─ Rust supervisor
                                  ├─ Copilot SDK host
                                  ├─ Work graph and run history
                                  ├─ Private revisions and isolated workers
                                  └─ Checks and project lessons
```

Closing the window shouldn't lose a run. Stopping Linux does interrupt work. On restart the supervisor
would check what finished rather than run the same command twice.

## Why these tools?

- **Separate edits.** [Jujutsu (`jj`)](https://docs.jj-vcs.dev/latest/) tracks versions of files, like Git.
  Each attempt would get a [workspace](https://docs.jj-vcs.dev/latest/working-copy/#workspaces), a separate
  directory for its changes. This makes it possible to compare two answers without mixing their files.
- **Limit access.** [Podman](https://podman.io/docs) runs commands in containers. *Rootless* means it
  doesn't need administrator privileges on the host. The supervisor would choose which files the worker
  can see. A `jj` workspace alone does not restrict what a command can read.
- **Ask the model.** The [Copilot software development kit](https://github.com/microsoft/copilot-sdk)
  (SDK) connects Otto to the model. The model can request a command; Otto runs it. Keeping those jobs separate
  preserves the [editable conversation](glossary.md#conversations-and-models) and one Bash tool.
- **Track work.** [Beads (`bd`)](https://github.com/gastownhall/beads) records tasks, who owns them and
  what must finish first. [Dolt](https://www.dolthub.com/docs/) is the database that keeps their history.
  We plan to bundle the real Beads command, written in [Go](https://go.dev/), rather than copy part of it.

The goal is one download with the engine, SDK assets, Beads, Dolt, `jj` and worker images. On Windows the
design still requires WebView2, WSL2 and a working rootless container environment. Missing isolation should
stop a run, not silently move work onto your machine.

[Wiggum loops](wiggum.md) · [Learning and privacy](learning.md) · [Current build](build.md)
