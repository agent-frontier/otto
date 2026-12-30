# Build from source

[GNU Make](https://www.gnu.org/software/make/) runs the recipes below and [uv](https://docs.astral.sh/uv/)
sets up Python. Use Linux, macOS or [Linux on Windows (WSL2)](https://learn.microsoft.com/en-us/windows/wsl/about).
For [Git worktree](https://git-scm.com/docs/git-worktree) previews, use a Git build that supports
`git worktree list --porcelain -z`. You don't need [Jujutsu (`jj`)](glossary.md#jujutsu-and-podman).
JavaScript checks and the desktop shell use [Node 22.12+](https://nodejs.org/). Browser tests need Chrome or Chromium.

```sh
make help
make build
make run ARGS=--version
```

`make build` installs the versions recorded in `uv.lock`. It writes a source archive and a wheel
(a ready-to-install Python package) to `dist/`.
Use `make run ARGS=web` for the browser. `make setup` preserves extra packages, including a separately
installed [Copilot adapter](copilot.md).

| Command | When to use it |
|---|---|
| `make install` | Install `otto` outside `.venv`, including [Copilot](copilot.md) on Python 3.11+. |
| `make update` | Fast-forward the current branch from its upstream. Run `make install` only if the pull succeeds. |
| `make wgm` | Install the pinned [WGM skill](wiggum.md#use-wgm-today). Set `WGM=main` for the newest. |
| `make lint` | Check Python and JavaScript syntax. |
| `make runtime-check` | Verify the dependency-free runtime on Python 3.9. |
| `make test PYTEST_ARGS=tests/test_runtime.py` | Run one test file on a single shard. |
| `make check` | Run lint, runtime import and the sharded offline core suite. |
| `make browser` | Exercise the real browser. Set `OTTO_CHROME` if it isn't on PATH. |
| `make desktop-check` | Check locked npm dependencies, the audit and update logic. |
| `make desktop` | Package the [Electron desktop](../desktop/README.md) for this host. |
| `make brand` | Regenerate logos and icons after editing `docs/assets/bus.svg`. |
| `make web` | Start the current browser workbench and print the private URL. |
| `make copilot-web` | Include the optional Python Copilot adapter when starting the workbench. |

Override `PYTHON=3.12` or `SHARDS=3` on the Make command line. No target above publishes artifacts.

## Native SDK development check

This **developer check** is separate from the Python app. It is not a native chat client yet.
Use x86-64 Linux or WSL2 with glibc, [Rust](https://rustup.rs/) 1.94 or newer, Cargo, rustfmt, Clippy,
a C compiler, `pkg-config`, OpenSSL 3 development files, `curl` and `tar`.

```sh
make native-check
```

The first build downloads the official GitHub Copilot runtime to `build/components/`. `cargo xtask prepare sdk`
checks the archive, native library, launcher and license against `release/components.lock`. Keep the package
intact. A mismatch stops the build. A successful test starts the native SDK in a disposable home, verifies a
ping and stops it. It doesn't sign in, send a prompt or run a shell command through the model.

## Website

The homepage is [docs/index.html](../docs/index.html). For working wiki links use `make serve`, not a raw
HTML file. [mdBook](https://rust-lang.github.io/mdBook/) builds the wiki from these Markdown files in the
order listed in [SUMMARY.md](../docs/SUMMARY.md). Edit a guide once, not the generated HTML.

Install [mdBook 0.5.4](https://github.com/rust-lang/mdBook/releases/tag/v0.5.4) on PATH or set `MDBOOK`
to its executable. Run `make site-check` to build, check local links and exercise a real browser.
Use `make serve` and open `http://127.0.0.1:8080/otto/` to preview the same project URL layout locally.
Only `build/pages/otto` belongs in the Pages artifact. Don't publish the checkout or the application UI.

[CI](ci.md) · [Release checklist](releasing.md) · [Contributing](../CONTRIBUTING.md)
