# Builds and releases

Otto currently builds from source. A successful build is not a published installer.

## Build locally

| Command | Result |
|---|---|
| `make check` | Python lint, JavaScript syntax, stock Python 3.9 imports and sharded core tests |
| `make browser` | Real Chrome or Chromium suite |
| `make build` | Source archive and wheel under `dist/` |
| `make brand` | Web and README marks, desktop PNGs and their digest manifest |
| `make desktop-check` | Locked desktop dependencies, reviewed npm audit and packaging contracts |
| `make desktop` | Electron installers for the build host, without publication |

The command and import are `otto`. The Python distribution is `agent-frontier-otto`. They are deliberately
different: PyPI's `otto` is unrelated. The [manual Python workflow](../.github/workflows/release.yml)
uploads build artifacts to the run, not a registry. A tag alone publishes nothing.

## Desktop

Build on the target architecture. See the [desktop guide](../desktop/README.md) for supported hosts.
Use Node 22.12 or later. Run `npm ci`, not a floating dependency install. Review lockfile changes, including
build dependencies. Do not discard an advisory or remove an override just to pass CI.

The [desktop workflow](../.github/workflows/desktop-release.yml) runs shared checks on the selected revision.
Preview builds default to ad-hoc macOS signing. A signed release needs an explicit `OTTO_MAC_IDENTITY`,
certificate and notarization configuration. The release job verifies the application and joined artifacts.
Desktop drafts require a manual publish request and `OTTO_DESKTOP_RELEASES=enabled` in this repository.
Update checks are off in the default package. Never point the updater at a different project's feed.

## Before publishing

1. Confirm a private security contact, signing authority and redistribution terms for every bundled component.
2. Check the version across `src/otto/__init__.py`, `src/otto/runtime/agent.py` and both desktop manifests.
3. Verify [CI](ci.md) on the release commit, smoke-test each installed artifact on a clean account and exercise
   the previous version's recovery path. A green source test alone is not enough.
4. Check checksums, release notes, actual downloads and the visitor-facing installation instructions.

The [native bundle](architecture.md) is planned. Don't advertise it as available until those checks cover it.
