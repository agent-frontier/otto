# Build from source

Use GNU Make and [uv](https://docs.astral.sh/uv/) in Linux, macOS or WSL2. For Git worktree previews,
use a Git build that supports `git worktree list --porcelain -z`. Use Node 22.12+ for JavaScript checks
and the Electron shell. Use a recent Chrome or Chromium for browser tests.

```sh
make help
make build
make run ARGS=--version
```

`make build` syncs the locked Python environment and writes a source archive and wheel to `dist/`.
Use `make run ARGS=web` for the browser. `make setup` preserves extra packages, including a separately
installed [Copilot adapter](copilot.md).

| Command | When to use it |
|---|---|
| `make lint` | Check Python and JavaScript syntax. |
| `make runtime-check` | Verify the dependency-free runtime on Python 3.9. |
| `make test PYTEST_ARGS=tests/test_runtime.py` | Run one test file on a single shard. |
| `make check` | Run lint, runtime import and the sharded offline core suite. |
| `make browser` | Exercise the real browser. Set `OTTO_CHROME` if it isn't on PATH. |
| `make desktop-check` | Check locked npm dependencies, the audit and update logic. |
| `make desktop` | Package the [Electron desktop](../desktop/README.md) for this host. |
| `make brand` | Regenerate logos and icons after editing `docs/assets/bus.svg`. |

Override `PYTHON=3.12` or `SHARDS=3` on the Make command line. No target above publishes artifacts.

## Website

The homepage is [docs/index.html](../docs/index.html). It works as plain HTML. The wiki is built from these
Markdown files, in the order listed in [SUMMARY.md](../docs/SUMMARY.md). Edit a guide once, not the generated HTML.

Install [mdBook 0.5.4](https://github.com/rust-lang/mdBook/releases/tag/v0.5.4) on PATH or set `MDBOOK`
to its executable. Run `make site-check` to build, check local links and exercise a real browser.
Use `make serve` and open `http://127.0.0.1:8080/otto/` to preview the same project URL layout locally.
Only `build/pages/otto` belongs in the Pages artifact. Don't publish the checkout or the application UI.

[CI](ci.md) · [Release checklist](releasing.md) · [Contributing](../CONTRIBUTING.md)
