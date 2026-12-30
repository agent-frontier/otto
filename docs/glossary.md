# Glossary

You don't need to install every tool mentioned in the wiki. [Start here](start.md) lists what you need
today. The last three sections describe the proposed native build.

## Running Otto

- **Agent:** a model that can take actions. In Otto it can run commands, read the results and try again.
- **[Bash](https://www.gnu.org/software/bash/):** a shell, the program that runs those commands.
  A terminal is the window you type them in. Neither limits what a command can access.
- **Command-line interface (CLI):** the text commands you use to run a program, like `otto --version`.
  A graphical user interface (GUI) lets you use buttons and menus instead.
- **[WSL2](https://learn.microsoft.com/en-us/windows/wsl/about):** Windows Subsystem for Linux 2.
  It lets you run Linux programs on Windows. Run Otto's Linux commands in your Linux terminal.
- **[Git](https://git-scm.com/):** a tool for recording changes to files. A repository is a project with that
  history. A [worktree](https://git-scm.com/docs/git-worktree) is another checkout sharing the same history.
- **[uv](https://docs.astral.sh/uv/):** installs Python and the packages Otto uses. `.venv` is the project's
  private set of Python tools. Activating it puts the checkout's `otto` on your command search path (`PATH`).
- **[Make](https://www.gnu.org/software/make/):** runs named recipes from the `Makefile`. `make help` lists them.
- **[Electron](https://www.electronjs.org/docs/latest/):** packages the current browser interface as a desktop app.
  Its build uses [Node.js](https://nodejs.org/) to run JavaScript and [npm](https://docs.npmjs.com/) for packages.

## Conversations and models

- **Session:** a saved conversation. A **turn** starts with a message and can include several commands.
- **Context:** the information sent to the model for its next answer. The **transcript** stores the messages
  and tool results. Editing it changes future context, not what an earlier command did.
- **Token:** a small piece of text the model counts. The **context window** is how much fits in one request.
  **Compaction** shortens earlier material to make room. A token count is not a provider invoice.
- **Provider:** a service that runs the model. A [gateway](gateway.md) routes requests to one or more providers.
- **[API](https://developer.mozilla.org/en-US/docs/Glossary/API):** the rules programs use to talk to each other.
  A software development kit (SDK) is code that helps a program use a service. Otto's
  [Copilot integration](copilot.md) uses Microsoft's [official SDK](https://github.com/microsoft/copilot-sdk).
- **[ACP](acp.md):** Agent Client Protocol. An editor uses it to send tasks to Otto.
  **[MCP](usage.md#mcp-servers):** Model Context Protocol. Otto uses it to reach a configured tool or data source.
  Neither is a sandbox.
- **Checkpoint:** a saved view of eligible files that [undo](workbench.md#undo-and-rewind-safety) can use.
  A checkpoint can't undo a network request.

## Building and checking

- **[Continuous integration (CI)](ci.md):** automated checks on a proposed change. A *shard* runs one part of
  the suite, so several machines can share the work. An *artifact* is an output such as a wheel or installer.
- **[mdBook](https://rust-lang.github.io/mdBook/):** turns the Markdown guides in this repository into
  the searchable wiki. Edit the guide, not the generated page.
- **[Container](container.md):** a process with its own view of files and resources. An image supplies the files
  it starts with. A mount makes a selected host path visible. Writable mounts allow changes to the original.

## Jujutsu and Podman

**Planned for worker isolation.** [Jujutsu](https://docs.jj-vcs.dev/latest/) is a version control system.
`jj` is the command you type to use it. A [workspace](https://docs.jj-vcs.dev/latest/working-copy/#workspaces)
is a separate working directory in the same repository. Two attempts can edit the same filename in different
workspaces. Otto would compare the two revisions before accepting either. `jj` does **not** confine a process.

[Podman](https://podman.io/docs) runs containers. **Rootless** means it runs without administrator privileges
on the host. Which files, services and network destinations the container can reach still depends on its settings.

## Wiggum and Beads

- **[Wiggum loop](wiggum.md):** a new attempt starts with the goal and earlier evidence, not the full chat.
  A **lane** is one slot for running an attempt. A **worker** does the task. A **supervisor** manages the slots.
- **[WGM](https://github.com/agent-frontier/wgm):** a workflow for turning a rough goal into work you can check.
  It is a [skill you can install](wiggum.md#use-wgm-today). The built-in loop is still planned.
- **[Beads](https://github.com/gastownhall/beads)** tracks tasks and their dependencies. A **bead** is one
  task and `bd` is the command for working with it. [Dolt](https://www.dolthub.com/docs/) is the database
  that records the tracker’s history, not your source files.
- **Harness:** the code around the model that sends context, handles actions and records results. A
  [variant](learning.md) is an experimental copy. It has to pass checks it cannot rewrite.

## Native desktop

[Rust](https://rust-lang.org/learn/get-started/) is the programming language proposed for the engine.
[Tauri](https://v2.tauri.app/start/) would put the workbench in a desktop window using the system's web
renderer. On Windows that renderer is [WebView2](https://learn.microsoft.com/en-us/microsoft-edge/webview2/).
See [how the parts fit together](architecture.md).
