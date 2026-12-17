# Learning and privacy

**Under design.** We want agents to improve their working methods without giving them control over the verdict.

## Experiment inside one project

A **harness** is the code around a model that sends it information, runs commands and records results.
A [worker](wiggum.md#what-happens-in-a-run) could write a tool, change how it chooses context or build
a modified copy of its own loop in [Rust](glossary.md#native-desktop). That copy, called a **variant**,
would run in a separate container. It couldn't replace the app, change its budget, give itself more access
or rewrite the test that decides whether it helped.

Compare the candidate and the current version on independent cases with the same inputs and limits.
Saving tokens only counts if quality holds. A winner gets a trial on one new task in the same project.
If it regresses, restore the previous version.

**Promotion** means choosing the tested variant for later attempts in this project only.
The **local hive** is different: it shares short, anonymous hints between your own projects, never a
worker's program or a new permission.

## What gets shared?

| Scope | Planned default |
|---|---|
| Project | Keep detailed facts, useful commands, failed attempts and evidence here. |
| Other local projects | Offer verified, anonymous hints. Never install another project's code or instructions. |
| Outside the device | No learning reports unless you opt in for that project and destination. |

For example, “check overlapping exports for duplicate IDs” is a useful lesson. The original invoices, paths,
customer names and script are not. A worker should be able to ignore a hint, and you should be able to inspect,
mute or forget it.

Sharing lessons is separate from sending the selected context to a model provider. Read the
[current security model](security.md) before working with private data.

[Wiggum loops](wiggum.md) · [Native architecture](architecture.md)
