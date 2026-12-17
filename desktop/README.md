# Otto desktop

The current app uses [Electron](https://www.electronjs.org/docs/latest/) to show `otto web` in a desktop
window. It uses the same sessions, settings and model
connections as the terminal. See the [workbench guide](../docs/workbench.md) for files, Git, terminal and undo.
The [Tauri design](../docs/architecture.md) is separate from this build.

## Run from source

Use macOS or Linux x64 with [uv](https://docs.astral.sh/uv/), Node 22.12+ and Make. On Windows, use the
CLI or browser in WSL2 instead. Run from the repository root:

```sh
make setup desktop-deps
cd desktop
npm start
```

Otto prefers the checkout's `.venv` CLI, then an installed `otto`. Set `OTTO_BIN` to choose another executable.
`npm run smoke` opens a hidden window and reports whether the page loaded. Set `OTTO_DESKTOP_SHOT` to a
local PNG path to capture it.

The background service outlives the window. Closing the window is not a way to stop a running command.
Reopen the app to pick up the same session. The address stored under `~/.otto/web.json` controls your local
service. Keep it private. **The current build is not a sandbox.**

## What the window adds

The desktop bridge handles the system folder picker, native menu, editor actions and notifications.
Use the sidebar to switch projects. A conversation without a project gets its own persistent working folder
under `~/.otto/workspaces`. Deleting the conversation doesn't delete that folder.

In development the page uses assets from this checkout. Reload to see UI changes. Python changes take effect
when the background service can restart without interrupting active work.

## Package locally

Build on the target OS and architecture. Linux needs `rpmbuild` and `xz` for packaging. From the root:

```sh
make desktop-check
make desktop
```

The desktop build bundles a frozen CLI and writes installers into `desktop/dist/`. The macOS targets are
DMG and ZIP; Linux builds AppImage, deb and RPM. Local packaging doesn't publish an installer or enable updates.
See [release requirements](../docs/releasing.md) before distributing a build.

## Artwork

Edit [the master bus](../docs/assets/bus.svg), then run `make brand`. It generates the web and README marks
and renders the favicon as a 1024 px icon. The macOS tile is 824 px with a margin and soft shadow.
Commit the generated icons and `build/icons.json` with the source.
