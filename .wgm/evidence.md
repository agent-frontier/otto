# Evidence behind the plan

Observed 2026-12-17 UTC. These paths describe the starting checkout, not filenames after B1.

## Fork at `f0e2395f46d0`

| Starting point | Why it matters |
|---|---|
| `pyproject.toml:7-51`, `src/freehand/cli.py:22-23,572-613,1177-1219` | Entry point, headless UX and upgrade source. |
| `src/freehand/runtime/auth.py:68-73`, `session.py:579-606,1060-1088` | Home, workspace and trust boundary. |
| `src/freehand/runtime/agent.py:282-326,1016-1069,1533-1583,1703-1716,1811-1995` | Bash, edits, meter, termination. |
| `src/freehand/runtime/providers.py:1630-1698`, `copilot_bridge.py:169-219,286-318` | SDK step, not a second agent. |
| `tests/test_copilot_sdk_contract.py:30-118`, `tests/test_copilot.py:203-297,555-695` | Offline parity cases. |
| `src/freehand/control.py:197-274,666-743`, `server.py:1058-1094` | Locks, queue, checkpoints, event replay. |
| `src/freehand/web/app.js:85,118-124,3707`, `web/state.js:5-25` | HTTP/SSE and desktop globals need adapters. |
| `src/freehand/daemon.py:76-128`, `desktop/main.js:94,221,280` | Window owns a launcher, not the whole agent. |
| `src/freehand/gitflow.py:237-275`, `docs/workbench.md:57-86` | Separate edits, conflict-aware merge and rewind. |
| `src/freehand/usercommands.py:1-9,68-86` | Old slash commands expand text; native `/wgm` needs explicit dispatch. |
| `tests/test_brand_assets.py:23-105`, `tests/test_terminal.py:107-131` | Artwork, theme, digest and narrow fallback. |
| `desktop/package.json:1-75`, `desktop/updates.js:1-12`, `install.sh:3-10` | Old identity and release destinations. |

`git grep -il -I -e freehand`, the corresponding matching-line counts, and `git ls-files` distinguish 280 files
containing the name, 2,340 matching lines and 80 matching pathnames. Do not add those figures together.
See the [baseline docs audit](docs/audit/README.md). The [PyPI project](https://pypi.org/project/otto/)
is an unrelated WSGI publisher. No public package name is assumed owned by this fork.

## External contracts to pin and verify

- [Rust SDK guide][rust] and [session mode handling][mode]: `copilot-sdk` 2.0.15, Rust 1.94 minimum, system
  OpenSSL 3 for Linux runtime builds. The checksum-verified [published crate][crate] contains the native pack
  version 1.0.128 in `cli-version-in-process.txt`. `local-runtime` avoids embedding an unused full CLI.
  [Rust declarations][tools] support a tool with no handler. [Generated RPCs][rpc] include history import and
  an empty send batch. These APIs are experimental. Verify serialization, auth and policy; types alone do not
  guarantee the same behavior. [In-process risks][proc] justify a small, trusted native provider host.
- [OAuth][auth]: use supported client authorization. Do not transplant the private Python login interface.
  Live sign-in, policy and billing require operator evidence independent of the isolated offline contract.
- [Beads v1.4.0][bd] reference commit `98652e20e06d6e1f5d20c54533dd5640119f6bc2`. [Go module][go] selects
  toolchain 1.27.4. [Release configuration][cgo] enables CGO on Linux amd64. [Dolt][dolt] pin 2.6.0 for the
  standalone CLI. [CLI reference][cli] lists 118 top-level commands. Test actual binaries, not just docs:
  federation can differ by build. [Sync][sync] is Dolt, not JSONL. [Reclaim][lease] is replica-aware.
- [br comparison][compare] and [license rider][rider]: classic SQLite/JSONL is not the current `bd` contract.
  The rider imposes additional restrictions. Exclude it; no embedding, translation or benchmark is needed.
- [Jujutsu working copy][jj]: automatic snapshots and stale workspaces matter. The locally inspected 0.46 CLI
  supports `--no-colocate`, `--sparse-patterns full` and explicit parents. Test the exact packaged release.
  [Podman][podman] is the execution boundary, not `jj`. Do not substitute native Windows bind mounts for
  [Linux-local files][wsl]. [WSL service lifetime][lifetime] is distinct from the lifetime of a desktop window.
- Tauri 2 [channels][channels], [capabilities][caps], [resource packaging][resources] and [WebDriver][wd].
  Verify the actual Windows-to-Linux process boundary. A static page rendering test is not a desktop test.
- [Pages][actions], [Wiki Home][ghwiki] and [mdBook][book]. The selected renderer is 0.5.4. Stage inputs first:
  its build can create missing chapters and copy non-Markdown files. Serve previews at `/otto/`, not `/`.
- [WGM](https://github.com/agent-frontier/wgm) at `05fafbf` and `pi`'s plan parser were compatibility references.
  Plan semantics use exact status values, comma-separated paths, optional tier and separate evidence. Neither
  checkout is a runtime dependency. This repository's WGM reporting preference is not product consent.

[rust]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/rust/README.md
[mode]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/rust/src/session.rs#L3972-L4002
[crate]: https://crates.io/crates/copilot-sdk/2.0.15
[tools]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/rust/src/types.rs#L452-L541
[rpc]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/rust/src/generated/rpc.rs#L19705
[proc]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/docs/setup/in-process-runtime.md
[auth]: https://github.com/microsoft/copilot-sdk/blob/v2.0.15/docs/setup/github-oauth.md
[bd]: https://github.com/gastownhall/beads/releases/tag/v1.4.0
[go]: https://github.com/gastownhall/beads/blob/v1.4.0/go.mod
[cgo]: https://github.com/gastownhall/beads/blob/v1.4.0/.goreleaser.yml
[dolt]: https://github.com/gastownhall/beads/blob/v1.4.0/docs/architecture/dolt.md
[cli]: https://github.com/gastownhall/beads/blob/v1.4.0/docs/cli-reference/index.md
[sync]: https://github.com/gastownhall/beads/blob/v1.4.0/docs/core-concepts/sync-concepts.md
[lease]: https://github.com/gastownhall/beads/blob/v1.4.0/docs/cli-reference/reclaim.md
[compare]: https://gascity.com/guide/beads-vs-br/
[rider]: https://github.com/Dicklesworthstone/beads_rust/blob/v0.7.6/LICENSE
[jj]: https://docs.jj-vcs.dev/latest/working-copy/
[podman]: https://docs.podman.io/en/latest/markdown/podman-run.1.html
[wsl]: https://learn.microsoft.com/en-us/windows/wsl/filesystems
[lifetime]: https://github.com/MicrosoftDocs/WSL/blob/main/WSL/systemd.md
[channels]: https://v2.tauri.app/develop/calling-frontend/
[caps]: https://v2.tauri.app/security/capabilities/
[resources]: https://v2.tauri.app/develop/resources/
[wd]: https://v2.tauri.app/develop/tests/webdriver/
[actions]: https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
[ghwiki]: https://docs.github.com/en/communities/documenting-your-project-with-wikis/adding-or-editing-wiki-pages
[book]: https://rust-lang.github.io/mdBook/cli/build.html
