# Desktop, source builds and releases

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** A Windows operator downloads one Otto release, uses a native window, and monitors the same Linux
jobs from a CLI. A contributor can produce the same component set from source.

**Magic moment:** Close the workbench mid-run, reopen it and see precisely which revision and harness produced
the result. A browser mock or a developer machine with every dependency already on PATH does not prove this.

**Smallest demo:** A Windows WebView2 window starts a WSL2 engine, displays a native offline turn and reattaches
after closing. Repeat on a clean account with the packaged bits and no developer tools.

## Requirements

| ID | Contract | Proof |
|---|---|---|
| D1 | Window and CLI use the same versioned Rust service, with ordered replay and snapshot recovery. | T8, T9 |
| D2 | Show attempts, actions, limits, evidence, revisions, variants, lessons and recoverable errors. | T21 |
| D3 | Source and packaged builds consume one component lock and produce equivalent usable payloads. | T22, T23 |
| D4 | A failed upgrade cannot switch an active run or corrupt either Otto or Freehand state. | T23, T24 |
| D5 | Ship only after a packaged cross-boundary demonstration, including a non-code project. | TZ |

## Desktop and recovery

- Start with Windows x64 Tauri 2/WebView2 and a Linux x86-64 engine plus headless CLI, including WSL2 Ubuntu.
  Reuse selected plain JS rendering, styles, shortcuts and internationalization. Avoid importing the monolithic
  `app.js` wholesale. Replace Electron preload, API bearer URLs and browser event streams with typed commands
  and scoped Tauri channels. Only local assets; no generic shell, filesystem, navigation or general `bd` IPC.
  Render output as data, not executable HTML. Commands require backend validation, not just frontend hiding.
- The trusted native bridge uses fixed argv to `wsl.exe --distribution ... --exec ...` and length-bounded
  stdio to a Linux client. It attaches to one per-user service over a private Unix socket; validate peer,
  protocol major and build. Use stable event IDs, resumable snapshots, bounded ring buffers and per-view
  subscriptions. Coalesce text and spool bounded logs; backpressure must not drop terminal outcomes.
- Keep a visible tray owner and foreground WSL connection while work runs. Closing a window detaches;
  Quit explicitly parks or cancels. Do not depend on systemd keeping WSL alive. Recover after distro shutdown
  by reconciling leases, containers and pending effects. No promise of running through logout, suspend or reboot.
- Start with projects, conversation/stream/stop/resume, attachments, drafts, activity, per-lane diffs and safe
  checkpoint recovery. Rewind only private changes against the exact reviewed base; never discard overlaps.
  Add queue, spending, approvals of project policy, run pause/drain, blocker, candidate comparison and learning
  views. Offer explicit export to a new destination and show conflicts. Do not imply full legacy UI parity.

## One release graph

- Define `cargo xtask dist --target linux-x64` from Linux and `cargo xtask dist --target windows-x64`
  from Windows with the selected WSL builder. A locked graph drives both source packaging and CI.
  Source builds compile Otto plus the pinned Go/CGO `bd` and verify or build its pinned companion binaries.
  The vendor runtime remains an acquired, hash-checked artifact; do not claim it can be rebuilt from Rust source.
- Bundle the CLI, service, SDK host and native assets, `jj`, Go `bd` including embedded Dolt, the standalone
  Dolt tools for server modes, launch resources, minimal worker image and offline harness-build image with
  Rust compiler, inner-loop source and locked dependencies. Include required runtime libraries subject to
  licensing. Pin target, source, version, digest, provenance, notices and protocol in the manifest. No `latest`.
- Distribute one signed Windows package with a Linux archive as a Tauri resource, not a Windows sidecar.
  Also produce one Linux download. Verify manifest signatures and child digests before staging under versioned
  Linux user storage. Reject loss of executable modes, unsupported architecture, path collisions and partial
  installs. Switch atomically only after health checks, retaining a compatible prior version and state backup.
  Use isolated test keys for rehearsal. Release requires real signing, SBOM, component terms and entitlement
  review. If an asset cannot be redistributed, block the bundled release rather than downloading it silently.
- Document Windows, WebView2, enabled WSL2, a supported Linux distribution, system OpenSSL 3, rootless Podman
  and sufficient space as prerequisites. `otto doctor` must identify missing capabilities and precise remedies.
  Never enable OS features, elevate or modify the user's distribution without a separate operator action.
  No user-installed Python, Electron, Node, Rust, Go, `bd`, Dolt, `jj` or Copilot CLI for the full download.
  Clean-host checks cover runtime dependencies, not just packaging file names.

## Cutover

Carry the B0-B3 Otto identity through both packages. Keep Microsoft attribution and licenses; do not imply
endorsement. Roll back application and compatible Otto state together; do not downgrade an active database.
No Freehand alias, credentials, settings, hooks, sessions, feed or runtime fallback. Keep separate versioned
native state under the Otto home. Replace the temporary Python command in the release, not in a user's PATH
behind their back. The renamed reference code remains testable from source, never shipped as a fallback.
Browser service, full terminal UI, other model providers, ACP, MCP, benchmark distribution, full Git/PTY panels
and macOS installers are deferred, not silently removed. Their retirement needs separate product gates.

User capacity and operating stress dominate: a user should not have to debug tool paths or a half-upgrade.
Accept a larger download instead. See `../rugged/otto.md`; holdouts `desktop`, `release` and `recovery`.
