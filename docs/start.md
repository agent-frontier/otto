# Start here

You can check the installation without an account or a model call. Use a Linux or macOS terminal.
On Windows, [WSL2](https://learn.microsoft.com/en-us/windows/wsl/install) runs Linux on your PC.
After setup, open the Linux terminal (for example Ubuntu), not PowerShell.

Install [Git](https://git-scm.com/downloads) to copy the project and [uv](https://docs.astral.sh/uv/)
to set up Python. [Make](build.md) is optional. You don't need any of the [planned worker tools](architecture.md).

**Read this before giving Otto a task:** the current version runs Bash with your account's permissions.
It can change files outside your project. Use a [disposable environment](container.md) for untrusted work.

## Check the installation

```sh
git clone https://github.com/agent-frontier/otto.git
cd otto
uv sync --locked --python 3.12 --extra dev
uv run --no-sync otto --version
```

Look for `otto` followed by the version number. With Make, `make setup` and `make run ARGS=--version`
replace the two `uv` commands.
The PyPI project named `otto` is unrelated.

## Connect a model

For a GitHub subscription, follow [GitHub Copilot](copilot.md) and skip the ChatGPT command below.
For other services, see [providers](usage.md#providers). Model calls may cost money.

**Just want to explore?** Run `make copilot-web` in the checkout. In Windows PowerShell, run
`wsl -d Ubuntu -- bash -lc 'make copilot-web'` if your WSL distribution is named Ubuntu.
Open the private URL printed in the terminal, then choose **Models → Add connection → GitHub Copilot**.
Keep the URL to yourself. Press `Ctrl+C` in the terminal to stop the server.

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

Try: **“Read the Start here section of README.md. Quote the command that checks the version.”**
Compare the answer with the `--version` command above. This is a real model call, not a permission boundary.
Press Escape to interrupt. `otto -c` continues the previous session in this folder.

Prefer a browser? `otto web` opens the same sessions. Keep its local URL private.

[What can commands access?](security.md) · [Review changes](workbench.md) · [Troubleshooting](troubleshooting.md)
