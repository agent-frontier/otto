# Wiggum loops

**Under design.** `/wgm` is not a built-in Otto command today. To work with the current app,
[start a session](start.md) and [review its changes](workbench.md).

A Wiggum loop is Otto's take on [Geoffrey Huntley's Ralph pattern](https://ghuntley.com/ralph/):
try one task in a fresh conversation, check the result and pass useful evidence to the next attempt.
The model chooses the method.

## What counts as a project?

A repository, a batch of documents or a folder of spreadsheets can all be projects. Specify the inputs,
what you want back and how to judge it. If only a person can decide whether a result is good, the task waits
for that decision. A model saying “done” isn't proof.

## What happens in a run?

1. **Plan.** Inspired by [WGM](https://github.com/agent-frontier/wgm), the planned `/wgm` command would turn
   your goal into tasks and checks. You would start execution separately.
2. **Claim.** A worker is an agent doing one task. Claiming it prevents another worker from taking the same
   task. A **lane** is one slot for running a worker. We propose two active lanes and up to three attempts per
   task, within your budget. [Beads](glossary.md#wiggum-and-beads) would track which tasks are ready.
3. **Try.** [Jujutsu (`jj`)](https://docs.jj-vcs.dev/latest/) is a version control tool. Each attempt would
   get a separate folder for its edits. [Rootless Podman](https://podman.io/docs) would run that worker
   in a container without administrator rights. Only approved destinations could supply external data.
4. **Check.** Independent checks would run on each result and again after combining changes. A conflict,
   repeated failure or unclear cost would pause work. You decide what to export.

For example, two attempts could each edit `report.csv` in their own folder. `jj` keeps the versions separate.
The [container settings](glossary.md#jujutsu-and-podman) limit what else each command can reach.
Neither makes arbitrary output safe to run on your machine.

## What survives?

The task, its dependencies, the accepted revision, failed checks and useful discoveries. The next worker
can read that evidence without inheriting another agent's entire conversation.

[Worked example](why.md) · [Learning](learning.md) · [Safety today](security.md)
