# Otto wiki

Otto is a local coding assistant. Give it a goal and a working directory. It uses Bash to do the work,
can edit its own conversation history, and shows you what happened.

**New here?** [Run your first offline check](start.md), then read [what commands can access](security.md)
before connecting a model. If something goes wrong, start with [troubleshooting](troubleshooting.md).

## Choose a path

| I want to… | Start here |
|---|---|
| Understand why Otto exists | [Why Otto](why.md) |
| Choose a model | [Providers](usage.md#providers) · [GitHub Copilot](copilot.md) · [Gateways](gateway.md) |
| See what changed or undo an edit | [Workbench](workbench.md#undo-and-rewind-safety) |
| Use the terminal, browser or editor | [Commands](usage.md) · [Web UI](web-ui.md) · [ACP](acp.md) |
| Limit what commands can reach | [Security](security.md) · [Container setup](container.md) |
| Understand the proposed native engine | [Architecture](architecture.md) · [Wiggum loops](wiggum.md) |
| See how projects could share lessons | [Learning and privacy](learning.md) |
| Build or contribute | [Build guide](build.md) · [Contributing](../CONTRIBUTING.md) |

## A few terms

- **Session:** a conversation and its local files. You can close a window and return later.
- **Context:** what goes to the model on its next call. Editing it doesn't undo changes to files on disk.
- **Checkpoint:** a snapshot for reviewing a change. It is not a full backup.
- **Wiggum loop:** the proposed process of trying a task again with fresh context and evidence from earlier attempts.
- **Bead:** a work item in Beads. A dependency says what must happen before it can start.

[Otto home](https://agent-frontier.github.io/otto/) · [Source](https://github.com/agent-frontier/otto)
