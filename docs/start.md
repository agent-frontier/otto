# Start here

You can check the installation without an account or a model call. Use Linux, macOS or a Linux distribution
under WSL2 on Windows. Install [Git](https://git-scm.com/downloads), [uv](https://docs.astral.sh/uv/)
and Make. Run these commands in a POSIX shell.

**Read this before giving Otto a task:** the current version runs Bash with your account's permissions.
It can change files outside your project. Use a [disposable environment](container.md) for untrusted work.

## Check the installation

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
make setup
make run ARGS=--version
```

Look for `otto` followed by the version number. No Make? Use the [equivalent uv commands](../README.md#start-here).
The PyPI project named `otto` is unrelated.

## Connect a model

For a GitHub subscription, follow [GitHub Copilot](copilot.md) and skip the ChatGPT command below.
For other services, see [providers](usage.md#providers). Model calls may cost money.

For **ChatGPT only**:

```sh
uv run --no-sync otto login
```

## Try a small task

Activate the environment in the Otto checkout **before** switching to a copy of a project you trust.
The example below uses the checkout itself.

```sh
. .venv/bin/activate
otto
```

Try: **“Read the introduction and tell me what a new contributor should run first.”**
Watch the commands and compare the answer with the source. The request is not a permission boundary.
Press Escape to interrupt. `otto -c` continues the previous session in this folder.

Prefer a browser? `otto web` opens the same sessions. Keep its local URL private.

[What can commands access?](security.md) · [Review changes](workbench.md) · [Troubleshooting](troubleshooting.md)
