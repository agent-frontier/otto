# Troubleshooting

## The command isn't found

Run `make setup` in the checkout, then `uv run --no-sync otto --version`. If another `otto` is on your
PATH, use the checkout command. The executable and the PyPI project with the same name are unrelated.

## Windows reports that Bash is required

Run the current CLI inside WSL2. Keep your checkout and environment in the Linux filesystem.
The proposed native Windows window is a [separate effort](architecture.md).

## Copilot doesn't appear

Use Python 3.11 or newer and install the [optional SDK](copilot.md) in the environment that runs Otto.
Check `uv run --no-sync otto status`. A cached sign-in doesn't guarantee model access. If organization
policy cannot be enforced, use an approved client rather than trying to override it.

## My project instructions weren't loaded

Otto loads project instructions only for trusted folders. This does **not** stop Bash from reading files.
See [trust and permissions](usage.md#trust-and-permissions).

## A command changed the wrong file

Interrupt the session, inspect the diff and use [undo or rewind](workbench.md#undo-and-rewind-safety)
only after checking what it would restore. A checkpoint does not undo network requests or changes outside
the project. Keep backups.

## A worktree file won't open

Check `git worktree list --porcelain -z` in the project. Older Git releases lack this output format.
Otto refuses to open a file when it cannot verify the worktree relationship.

[Get help](../SUPPORT.md) · [Security](security.md)
