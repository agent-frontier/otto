# Learning and privacy

**Under design.** We want agents to improve their working methods without giving them control over the verdict.

## Experiment inside one project

A worker could write a tool, change how it selects context or compile a modified copy of its own Rust loop.
That copy would run in a fresh space, not replace the desktop app. It couldn't change its budget, grant itself
more access or rewrite the test that decides whether it helped.

Compare the candidate and the current version on independent cases with the same inputs and limits.
Saving tokens only counts if quality holds. A winner gets a trial on one new task in the same project.
If it regresses, restore the previous version.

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
