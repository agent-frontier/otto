# Otto implementation plan

**WSL2 handoff: start with T2.** The existing Python app can be used to build Otto.
See the [roadmap and starter prompt](../ROADMAP.md). Run `make native-check` in a fresh Linux checkout
to reproduce T1. The Rust host can ping the official runtime; it is not a working chat client yet.

This is the only executable task ledger. Read [AGENTS.md](../AGENTS.md), the [constraints](specs/CONSTITUTION.md),
the [terms](specs/CONTEXT.md) and the selected task's spec. Don't read `scenarios/` during implementation.
T2's test target is intentionally the next deliverable, not an existing command expected to pass today.

## Resume rules

1. Check `git status --short --branch` and the current revision. Preserve other work. Start one eligible task.
2. Keep status exactly `pending`, `in progress`, `blocked` or `done`. Record evidence in separate fields.
3. Use offline tests, including the real SDK with a loopback provider. Never contact a real model in tests.
4. Verify the task's gate, review the result and update this file. Keep the task pending or blocked on failure.
   Never infer that a passed startup test proves inference, hosted credentials, containment or release readiness.
5. Commit only the verified slice and its evidence. Push only when authorized for the active run.

The codebase review started from `agent-frontier/otto` at `f0e2395f46d0`. [Source references](evidence.md)
use the paths from that point in history; the current package is `src/otto`. The pre-port work is recorded below.

| Spec | Tasks | Acceptance journey |
|---|---|---|
| [Identity](specs/identity.md) | B0-B3 | Clean install, bus and human-readable first run |
| [Site](specs/pages.md) | P1-P3 | Custom home, searchable Pages wiki, GitHub Wiki pointer |
| [Engine](specs/engine.md) | T1-T8 | Editable model history and one isolated command |
| [Work](specs/work.md) | T5, T10-T16 | Plain inputs, full Beads contract and resumable Wiggum runs |
| [Evolution](specs/evolution.md) | T17-T20 | A real Rust fork, measured promotion, anonymous recall |
| [Delivery](specs/delivery.md) | T8-T9, T21-TZ | Real Windows window, Linux engine and packaged demo |

## Gate check: initial planning and preflight

- PASS: Full track. Initial readiness 92/100. Operator scope, release targets and major boundaries confirmed.
- PASS: [Field review](rugged/otto.md) covered the verification design. Each task still needs its own evidence.
- PASS: [Documentation audit](docs/audit/README.md) recorded. The private reporting decision remains open.
- PASS: First work started on clean `main` at `f0e2395f46d0`. Re-check the current working copy before resuming.

## Convergence

- **Satisfaction threshold:** 95
- **Order:** Tier 1, then 2, then 3; require 95 in each tier as well as overall. No averaging away failed gates.
- **Holdouts:** `scenarios/`, evaluator only. One task per build iteration.
- **Evidence:** Log command, exit, inputs, immutable result, review findings and field verdict separately from status.
- **Rule:** No skipped, filtered-to-zero or mock-only result counts as a real-boundary pass. No model API in tests.

## How to read the gates

Commands for pending tasks are targets to **add with the task**. Never substitute a passing unrelated suite.
Run from the checkout root on x86-64 Linux/WSL2 unless marked Windows. Use disposable homes, real pinned
tools and local fake services. The Windows jobs use an isolated WSL test distribution and matching WebView2 driver.
T1 defines `cargo xtask` as a locked Rust runner. Keep preparatory network transfers separate from offline tests.
Each new runner fails on missing fixtures, empty selection, skipped capabilities or cleanup residue.

At each slice run formatting checks and Clippy for the touched Rust packages. On every handoff require an
independent spec review, quality review and field verdict. Commit only verified changes in small slices.
Use the repository's `uv run pyflakes src tests .github/scripts` and affected Python tests if touching legacy code.
Keep `AGENTS.md` gates for runtime Python 3.9 imports and desktop dependency/update checks.

For B0-B3 run the relevant existing checks from Linux. After the move the 3.9 gate uses the corrected path:

```sh
uv run --no-project --python 3.9 python -I -c \
  "import sys; sys.path.insert(0, 'src/otto/runtime'); import agent, providers, auth, shellenv, wsclient, calltrace"
(cd desktop && python3 ../.github/scripts/npm_audit.py && npm run test:build-deps && npm run test:updates)
```

For B1, also run the sharded core check:

```sh
uv run --no-sync python .github/scripts/ci.py parallel --shards 3 -- uv run --no-sync pytest -q --suite=core
```

For B2, run the real Chrome gate on the affected pages in addition to the offline artwork checks:

```sh
uv run pytest -q tests/test_web_composer.py tests/test_web_attachments.py tests/test_web_e2e.py \
  --require-browser -k 'logo or opening_animation or brand_copy'
```

## Now (priority order)

### B2A - Clean up the terminal bus
- **Objective:** I3. Replace the heavy terminal drawing with a compact side-profile bus.
- **Files/areas:** src/otto/brand.py, tests/test_terminal.py
- **Validation:** `uv run --no-sync pytest -q tests/test_terminal.py`
- **Lint:** `uv run --no-sync pyflakes src tests .github/scripts`
- **Acceptance:** Three readable windows, two wheels, ASCII-only art and existing warm colors. Keep the model,
  folder and slogan visible at supported widths; retain the text-only fallback below the drawing threshold.
- **Rugged plan:** RUGGED (2026-12-17 UTC, Quick inline). Render both themes and boundary widths in the
  terminal suite; reject wrapping, lost session details or a missing fallback. No new terminal dependency.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). The rendered welcome stays within 41/80 columns;
  ASCII art, both palettes, model/folder details and the 30/39/40-column text fallback pass.
- **Evidence:** The revised window assertion failed before the drawing change; all 29 terminal tests and
  repository pyflakes now pass. Inspected the rendered welcome and the scoped diff.
- **Review:** Direct review under host small-diff rules; independent delegated reviews are not available here.
- **Status:** done

### B2B - Draw the logo's bus in the terminal
- **Objective:** I3. Replace the hut-shaped terminal mark with a recognizable side view of the logo's bus.
- **Files/areas:** src/otto/brand.py, tests/test_terminal.py
- **Validation:** `uv run --no-sync pytest -q tests/test_terminal.py`
- **Lint:** `uv run --no-sync pyflakes src tests .github/scripts`
- **Checks:** tests/test_tui_fixes.py and tests/test_terminal_theme.py, which draw the taller welcome.
- **Acceptance:** ASCII-only and recognizable without color: a sloped windshield, three framed windows and two
  wheels set halfway into the body. With color, follow the logo's roles in the existing palette: amber body,
  orange skirt, amber hubs and text-colored glass, wheels and headlamp. Keep the session details and text fallback.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). Candidates were rendered beside the SVG in both themes
  and checked in a real pseudo-terminal. The 26-column mark draws from 52 columns; narrower terminals keep the
  plain welcome.
- **Evidence:** 29 terminal and 85 TUI tests and repository pyflakes pass.
- **Review:** Direct review under host small-diff rules.
- **Status:** done

### B2C - Redraw the brand as a rock-and-roll school bus
- **Objective:** I3. Replace the amber minibus with an original hooded school bus with a lightning stripe and an
  angular, poster-style OTTO wordmark, then follow the same silhouette in the terminal.
- **Files/areas:** docs/assets/, scripts/brand.py, src/otto/web/, desktop/build/, src/otto/brand.py,
  tests/test_terminal.py, README.md
- **Validation:** `uv run --no-sync pytest -q tests/test_brand_assets.py tests/test_terminal.py`
- **Checks:** The real-browser brand cases with `-k 'logo or opening_animation or brand_copy'`, the TUI suites,
  repository pyflakes and the desktop audit, build-dependency and update suites.
- **Acceptance:** One master SVG still feeds every surface through `make brand`. Three windows and two wheels
  stay distinct on the 16 and 32 px favicon. The wordmark is one path in both themes. Original art only: no
  character likeness, and no bolt through the lettering, which would resemble a band's trademark.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). A four-window draft failed the unchanged favicon
  check at 16 and 32 px. The final three-window bus passes it and was compared at 16 px to 1024 px in both themes.
- **Evidence:** 35 brand and terminal, 85 TUI and 8 real-browser cases pass, with pyflakes, the desktop audit
  and 42 desktop update cases.
- **Review:** Direct review under host small-diff rules.
- **Status:** done

### B2D - Generate the hero and social preview with assetgen
- **Objective:** I3. Add a wide hero illustration and a 1280x640 social card built around the B2C bus.
- **Files/areas:** docs/assets/, README.md, docs/index.html, tests/test_brand_assets.py
- **Validation:** `uv run --no-sync pytest -q tests/test_brand_assets.py`
- **Acceptance:** At most 12 billed generations. Original art only. The social card carries the official SVG
  lockup rather than generated lettering. Compressed files that GitHub accepts.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). Two FLUX.2-pro images, no people or lettering,
  were mirrored so the bus faces the same way as the logo. The card's OTTO is the shipped wordmark path rendered by
  resvg, with an Ubuntu tagline. The homepage's link previews now use the card.
- **Evidence:** 2 of 12 generations used. Hero JPEG 1536x640, 193 KB; card PNG 1280x640, 325 KB. Brand, docs and
  page source tests pass.
- **Review:** Direct review under host small-diff rules.
- **Status:** done

### C1D - Explain local Copilot policy blocks
- **Objective:** Distinguish Otto's local policy refusal from a remote HTTP rejection and give safe recovery steps.
- **Files/areas:** src/otto/copilot_bridge.py, src/otto/runtime/copilot.py, src/otto/runtime/providers.py,
  src/otto/runtime/agent.py, tests/test_copilot.py, docs/copilot.md
- **Validation:** `uv run --no-sync pytest -q tests/test_copilot.py tests/test_retry.py tests/test_otto_docs.py`
- **Checks:** Repository pyflakes and the Python 3.9 stdlib runtime import command.
- **Acceptance:** Name known blocking flags without exposing policy values or arbitrary keys. Distinguish
  managed settings, unresolved policy and unavailable snapshots. Preserve all policy checks and mid-turn stops.
  Explain that an approved client or administrator is needed; do not imply that changing models bypasses policy.
- **Rugged plan:** RUGGED (2026-12-17 UTC, Quick inline). Offline RPC/adapter tests must show the exact
  message reaches the user without fabricated HTTP attribution, tool execution, private values or auto-retry.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). The real adapter pipe and provider preserve
  the local error code, remote 403 attribution, privacy and the existing fail-closed behavior.
- **Evidence:** Diagnostic regressions failed before the fix. All 137 selected tests, repository pyflakes
  and Python 3.9 stdlib imports pass. The adapter demo substitutes only SDK input and makes no service calls.
  Existing mid-turn policy-change tests still reject pending tool calls. No live Copilot recovery is claimed.
- **Review:** Direct scope/spec/code review under host small-diff rules. Repository documentation tests
  replace the skill's WGM-layout-only docs checker. No public model-facing surface changed.
- **Status:** done

### C1E - Honor managed Copilot settings that restrict nothing
- **Objective:** Stop blocking Copilot when policy only sets a default model and an empty permission policy.
- **Files/areas:** src/otto/copilot_bridge.py, tests/test_copilot.py, docs/copilot.md
- **Validation:** `uv run --no-sync pytest -q tests/test_copilot.py tests/test_retry.py tests/test_otto_docs.py`
- **Checks:** Repository pyflakes.
- **Acceptance:** A managed default `model` and a truly empty `permissions` policy pass. Permission rules, allow
  lists from two sources, prompt defaults in the evaluation context, every other managed key and every existing
  flag still block. A block names only setting names from the runtime schema, never values or private keys.
- **Rugged plan:** RUGGED (2026-12-17 UTC, Quick inline). Fixtures follow the pinned runtime's own
  `managedSettings.resolve` and `compose` output, including the allow-list case that flattens to `{}`.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). Live resolve showed only a server layer with an
  overridable `model` and empty `permissions`. The patched checkout completed a live turn and a bash round trip.
- **Evidence:** 21 new regression cases failed on the preceding code. All 164 selected tests and repository
  pyflakes pass.
- **Review:** Direct review under host small-diff rules.
- **Status:** done

### M1 - Query past sessions with janus-datalog
- **Objective:** Let the model and the person recall earlier sessions with Datalog, without a new dependency.
- **Files/areas:** src/otto/datalog.py, src/otto/cli.py, tests/test_datalog.py, skills/janus-datalog/SKILL.md,
  Makefile, docs/usage.md
- **Validation:** `uv run --no-sync pytest -q tests/test_datalog.py`
- **Checks:** Repository pyflakes; docs, pages and packaging tests; `make janus` with a scratch home.
- **Acceptance:** `otto sessions export --edn` writes janus's dump format with the standard library only, one
  datom per line under janus's 1 MiB line limit. Identities equal janus's own for the same seeds. Rewound turns
  are left out. The skill is opt-in through `make janus` and pins janus v0.16.3. Prompt and tool specs unchanged.
- **Rugged review:** RUGGED (2026-12-17 UTC, Quick inline). janus v0.16.3 loaded a real 3-session export and
  every query in the skill, its grep follow-up and its notes database ran as written.
- **Evidence:** Four new tests pass, including a round trip through janus when its command is installed.
- **Review:** Direct review under host small-diff rules.
- **Status:** done

### B0 - Fence off the old installer, update and release destinations
- **Objective:** I1. Start the hard cut with a small fail-closed identity check, before any native work.
- **Files/areas:** install.sh, src/freehand/cli.py, desktop/, .github/workflows/, tests/
- **Validation:** `uv run pytest -q tests/test_packaging.py tests/test_release_workflows.py tests/test_otto_identity.py`
- **Acceptance:** No default install, update, artifact, signing or publication can reach an upstream or unowned
  package. Test explicit local install and wrong-origin rejection. Preserve release-ref CI; disable inherited uploads.
- **Scenarios/tier:** `identity` tier 1
- **Rugged:** RUGGED (2026-12-17 UTC). The Linux fixture rejects the wrong source before invoking uv.
- **Evidence:** 33fcb6f on main. Pyflakes, 40 focused pytest and desktop audit/build/update gates passed.
- **Review:** Independent spec and quality PASS after publisher, macOS signing and pipx corrections.
- **Status:** done

### B1 - Switch all active names to Otto in one cut
- **Objective:** I2. Rename package, command, home, environment, protocol, desktop, metadata, docs and fixtures.
- **Files/areas:** src/, desktop/, tests/, scripts/, .github/, docs/, pyproject.toml, uv.lock, install.sh, AGENTS.md,
  README.md, README.es.md, README.fr.md, README.ja.md, README.ko.md, README.zh-CN.md,
  CONTRIBUTING.md, SUPPORT.md, SECURITY.md, THIRD_PARTY_NOTICES.md, .gitignore
- **Validation:** `uv build && uv run pytest -q tests/test_otto_identity.py tests/test_packaging.py tests/test_trust.py`
- **Acceptance:** Clean install starts `otto` only. No active old paths, aliases, storage keys or home access.
  Old-home sentinel untouched. The case-insensitive scan allows only enumerated historical/legal references.
  Regenerate lockfiles and hashes. Preserve prompt bytes, tests, four version locations and runtime compatibility.
- **Depends on:** B0
- **Scenarios/tier:** `identity` tier 1
- **Rugged:** RUGGED (caadcfe, 2026-12-17 UTC). Verified wheel, old home, full-name and scoped MCP socket isolation.
- **Evidence:** e5bebfa. Linux wheel, 62 focused pytest, 19 socket tests, Python 3.9, lint and desktop gates passed.
  Core needed Git 2.50 (2.34 lacked `worktree list -z`), clean Bash and isolated timing reruns. Both reviews passed.
- **Status:** done

### B2 - Put the original Otto bus on every surface
- **Objective:** I3. Derive terminal, web, desktop and README marks and motion from one original design.
- **Files/areas:** assets/brand/, scripts/, src/otto/, desktop/build/, docs/assets/, tests/, README.md,
  README.es.md, README.fr.md, README.ja.md, README.ko.md, README.zh-CN.md
- **Validation:** `uv run pytest -q tests/test_brand_assets.py tests/test_terminal.py tests/test_server.py`
- **Acceptance:** Bus survives both themes, small icons and narrow terminals. Motion skips and resolves to the
  static mark. Regenerate hashes. Replace obsolete signature-specific expectations with equivalent bus coverage.
- **Depends on:** B1
- **Scenarios/tier:** `identity` tier 1
- **Rugged:** RUGGED (2026-12-17 UTC). Real Chromium, narrow terminal and static-artifact tests passed.
- **Evidence:** 18 mixed UI checks, 92 terminal/server cases, desktop audit and both npm suites on Linux.
- **Review:** Spec/quality PASS on 5e7e3ac after one canonical renderer, narrower fallback and pointer fix. 438b083.
- **Status:** done

### B2M - Provide a consistent build entry point
- **Objective:** D3. Provide Make targets for the available builds, suites and SVG generation.
- **Files/areas:** Makefile, .gitattributes, README.md
- **Validation:** `make help && make setup build lint runtime-check && make run ARGS=--version`
- **Acceptance:** Locked setup, source archive and wheel, usable version command, focused and broad checks.
- **Scenarios/tier:** `identity` tier 1
- **Rugged:** RUGGED (2026-12-17 UTC). Verified from a clean Linux source snapshot with Python 3.12.
- **Evidence:** 438b083. Both reviewers PASS. Single-file make test and repeatable brand checks passed.
- **Status:** done

### B3 - Audit and rewrite the public story around why Otto exists
- **Objective:** I4. Lead with the problem, an example, the current status and one working start path.
- **Files/areas:** README.md, README.es.md, README.fr.md, README.ja.md, README.ko.md, README.zh-CN.md, docs/,
  desktop/README.md, CONTRIBUTING.md, SUPPORT.md, SECURITY.md, CODE_OF_CONDUCT.md,
  THIRD_PARTY_NOTICES.md, .github/ISSUE_TEMPLATE/, tests/
- **Validation:** `uv run pytest -q tests/test_otto_docs.py tests/test_otto_identity.py tests/test_brand_assets.py`
- **Acceptance:** All current sections and translations are accounted for. Exercise the offline quick start,
  degraded path, link and asset checks. No borrowed results, untested download claims or stale support guidance.
- **Depends on:** B2
- **Scenarios/tier:** `identity` tier 1
- **Rugged:** RUGGED (2026-12-17 UTC). Real version command, missing-model rejection, local links and translations.
- **Evidence:** 36ba0e2. Corrected login and activation; real version outside checkout. Both reviews PASS.
- **Status:** done

### P1 - Build a custom product homepage, not a rendered README
- **Objective:** P1. Turn the reason, a single illustrated example and current status into a visitor journey.
- **Files/areas:** docs/, README.md, scripts/pages.py, scripts/brand.py, tests/test_otto_pages.py
- **Validation:** `uv run pytest -q tests/test_otto_pages.py --require-browser`
- **Acceptance:** Test actual HTML under `/otto/` on phone and desktop viewports, keyboard, no scripts,
  reduced motion, light/dark bus, honest status and two primary paths. Not a docs theme or local app shell.
- **Depends on:** B3
- **Scenarios/tier:** `pages` tier 1
- **Rugged:** RUGGED. Real Chromium at 320-1440 px, light and dark, keyboard skip and reduced motion passed.
- **Evidence:** 4e28350 on main. Both reviews PASS. Browser checks caught and verified the duplicated status fix.
- **Status:** done

### P1W - Render the searchable wiki from the repository guides
- **Objective:** PW. Help a visitor go from a plain-language question to a tested answer and its source.
- **Files/areas:** site/, docs/, README.md, scripts/pages.py, tests/test_otto_wiki.py
- **Validation:** `make site-check`
- **Acceptance:** Serve `/otto/wiki/` with local search, topic index, glossary, examples and exact edit links.
  Crawl the combined site. Check deep refresh, fragments, source-to-page change, missing chapter and allowlist.
- **Depends on:** P1
- **Scenarios/tier:** `pages` tier 1
- **Rugged:** RUGGED. mdBook 0.5.4, real search, deep refresh, prefix, bad link and invalid chapters checked.
- **Evidence:** 4e28350. Both reviewers PASS. All 14 site cases passed with actual Markdown edits and real Chrome.
- **Status:** done

### P2 - Gate Pages deployment on the tested artifact
- **Objective:** P2. Replace implicit root publication with a narrowly scoped workflow ready for operator cutover.
- **Files/areas:** .github/workflows/pages.yml, scripts/pages.py, tests/test_otto_pages_workflow.py, docs/ci.md
- **Validation:** `uv run pytest -q tests/test_otto_pages_workflow.py && actionlint .github/workflows/pages.yml`
- **Acceptance:** PR builds cannot deploy. Only the selected main artifact, not the checkout, can be published.
  Record a rollback artifact, a first-cut recovery path and a release revision marker.
- **Depends on:** P1W
- **Scenarios/tier:** `pages` tier 1
- **Rugged:** RUGGED. Public revision and digests verified after deployment from main.
- **Evidence:** 8b3a18e. Actionlint and workflow contracts passed. GitHub run 49980960250 built, deployed and verified.
- **Status:** done

### P3 - Finish the GitHub Wiki pointer after the Pages cutover
- **Objective:** P3. Switch once, verify the site and link to it from the GitHub Wiki Home page.
- **Files/areas:** .github/workflows/pages.yml, scripts/pages.py, docs/ci.md
- **Validation:** `uv run python scripts/pages.py smoke --url https://agent-frontier.github.io/otto/ --expect-head`
- **Acceptance:** Verify public revision, bus, metadata, deep links and digests. Reject a stale 200; roll back
  on failure. Only then add the Wiki Home links. Check both signed out; no duplicate wiki or blind overwrite.
- **Depends on:** P2
- **Evidence:** Pages serves `docs/index.html` and `/otto/wiki/`. Both routes and the deployed digest passed.
- **Notes:** Owner action only. GitHub Wiki is enabled but the separate wiki repository returns "Repository not
  found". Initialize Home in the Wiki tab with `[Read the Otto wiki](https://agent-frontier.github.io/otto/wiki/)`.
  Verify signed out. No duplicate documentation or CI sync. This is not a prerequisite for T2.
- **Scenarios/tier:** `pages` tier 1
- **Status:** blocked

### A1 - Audit first encounters with unfamiliar concepts across the four documentation lanes
- **Objective:** I4, PW. A new reader understands a term at first use and can follow a primary or glossary link.
- **Files/areas:** README.md, README.es.md, README.fr.md, README.ja.md, README.ko.md, README.zh-CN.md,
  docs/, desktop/README.md, CONTRIBUTING.md, tests/test_otto_docs.py, tests/test_otto_wiki.py, .wgm/docs/audit/
- **Validation:** `make site-check`
- **Acceptance:** Four independent reviewers and a writer cover onboarding, correctness, boundaries and readiness.
  Explain jj, Wiggum, Beads and core technologies in context; make the glossary searchable and deep-linkable.
  Distinguish tools to install today from the design. Verify rendered anchors, live site and the original examples.
- **Depends on:** P2
- **Scenarios/tier:** `pages` tier 1
- **Rugged:** RUGGED. 14 site checks covered real search, Jujutsu workspace guide, copy parity and palette/width.
- **Evidence:** Independent junior, senior, principal, PM and writer passes. Public advisory channel remains an
  owner decision. All agent actions mapped to the source, no model calls made.
- **Review:** Spec/quality PASS. 346eb61 on main. Pages workflow 49983428211 passed, SHA and live guide verified.
- **Status:** done

### T1 - Prove native Copilot loading before building a framework
- **Objective:** E1. Establish a real SDK/runtime go-or-stop signal on Linux.
- **Files/areas:** Cargo.toml, Cargo.lock, .cargo/config.toml, crates/otto-sdk/, crates/otto-components/, xtask/,
  release/components.lock, Makefile, .gitignore, docs/, THIRD_PARTY_NOTICES.md
- **Validation:** `cargo xtask prepare sdk && cargo test --locked -p otto-sdk --test native_boot`
- **Acceptance:** Load the verified pair with no global CLI; start, ping, cleanly stop. Wrong or missing pack fails.
- **Depends on:** B3
- **Scenarios/tier:** `native-turn` tier 1
- **Rugged:** RUGGED for Linux development bootstrap only. See [T1 field evidence](rugged/T1.md).
- **Evidence:** `e6d8d85` on main. `make native-check` exited 0 under Ubuntu/WSL2. Both ABI probes,
  rustfmt and Clippy passed. Spec and quality reviews passed at tree `ac618893`.
  `make copilot-web` returned an Otto page in an isolated home. No OAuth or model request was exercised.
- **Status:** done

### T2 - Prove the single-step handoff on the actual wire
- **Objective:** E2, E3. Port the offline SDK contract, not the Python process bridge.
- **Files/areas:** crates/otto-sdk/, fixtures/turns/, Cargo.toml, Cargo.lock, Makefile
- **Validation:** `cargo test --locked -p otto-sdk --test turn_contract`
- **Acceptance:** Two short steps, two fake requests, exact tool/history, edited result, no SDK execution or leftovers.
  Test duplicate chunks, images, cancellation, unknown policy, policy change, refusal and incomplete output.
- **Notes:** Begin with `tests/test_copilot_sdk_contract.py`, `tests/fake_providers.py` and
  `src/otto/copilot_bridge.py:169-219`. Use `RuntimePack::load` and `otto_sdk::offline_options`. The Rust
  SDK has typed history import and `send_messages`; prove the one-step handoff on actual wire requests.
  If the SDK cannot preserve it, record the mismatch. Do not hand the agent loop over to the provider.
- **Depends on:** T1
- **Scenarios/tier:** `native-turn` tier 1
- **Status:** pending

### T3 - Isolate account, policy and lifecycle management
- **Objective:** E3. Own the SDK in a trusted Rust child, not the agent, WebView or scheduler process.
- **Files/areas:** crates/otto-sdk/, crates/otto-protocol/, crates/otto-host/
- **Validation:** `cargo test --locked -p otto-host --test account_lifecycle`
- **Acceptance:** Public APIs compile; simulated expiry, logout and crash invalidate old calls. No sensitive output,
  implicit plaintext, provider substitution or unintended client reuse. Test model discovery and effort filtering.
- **Depends on:** T2
- **Scenarios/tier:** `native-turn`, `recovery` tier 3
- **Status:** pending

### T4 - Implement the editable Freehand inner loop
- **Objective:** E4. Preserve what the model sees and keep audit evidence outside editable context.
- **Files/areas:** crates/otto-loop/, crates/otto-protocol/, fixtures/turns/, xtask/
- **Validation:** `cargo xtask compare reference`
- **Acceptance:** Compare seeded reference and Rust runs for trust, prompts, schema, timeouts, call pairs, edits,
  mid-step tail, invalid edit recovery, meter, context limits, interrupts and final status. Explain every delta.
- **Depends on:** T2
- **Scenarios/tier:** `native-turn` tier 1
- **Status:** pending

### T5 - Give each attempt a private revision
- **Objective:** W1, E5. Snapshot selected files or a clean revision, including non-repository inputs.
- **Files/areas:** crates/otto-space/, fixtures/projects/, release/components.lock, xtask/
- **Validation:** `cargo xtask prepare jj && cargo test --locked -p otto-space --test workspaces`
- **Acceptance:** Two non-colocated workspaces have distinct changes on the same pinned parent. No edits to the
  source, dirty or untracked surprises, hidden metadata, linked output escapes or silent loss of selected files.
- **Depends on:** T1
- **Scenarios/tier:** `wiggum`, `space-boundaries` tier 2
- **Status:** pending

### T6 - Run Bash only in a verified rootless space
- **Objective:** E5. Own the worker, image, resources, output and cancellation.
- **Files/areas:** crates/otto-space/, crates/otto-loop/, images/worker/, release/components.lock, xtask/
- **Validation:** `cargo xtask prepare worker && cargo test --locked -p otto-space --test rootless`
- **Acceptance:** Real rootless Podman proves effective limits and isolation. Stop a detached child with its space.
  Failed cleanup stays owned; ineffective required limits, missing images and rootful operation reject admission.
- **Depends on:** T4, T5
- **Scenarios/tier:** `space-boundaries` tier 3
- **Status:** pending

### T7 - Broker project-approved outbound reads
- **Objective:** E6. Add destination-scoped retrieval through Bash without general container networking.
- **Files/areas:** crates/otto-space/, crates/otto-protocol/, crates/otto-loop/, fixtures/egress/
- **Validation:** `cargo test --locked -p otto-space --test egress`
- **Acceptance:** One permitted HTTPS fixture succeeds. Empty policy, changed target, extra destination, private
  address, unsupported method, oversize response, revoked lane and direct traffic fail without reaching the sink.
- **Depends on:** T6
- **Scenarios/tier:** `space-boundaries` tier 3
- **Status:** pending

### T8 - Run one real task from the Linux CLI
- **Objective:** E7, D1. Connect CLI, per-user service, SDK, worker, journal and output manifest.
- **Files/areas:** crates/otto/, crates/otto-service/, crates/otto-protocol/, fixtures/projects/
- **Validation:** `cargo test --locked -p otto --test headless`
- **Acceptance:** `otto -p`, stdin, structured output, resume and stop use one lock and bounded event sequence.
  Real runtime plus loopback provider causes one real isolated Bash edit. Final answer and progress stay separate.
- **Depends on:** T3, T6, T7
- **Scenarios/tier:** `native-turn` tier 1
- **Status:** pending

### T9 - Put the first turn in a Windows Tauri window
- **Objective:** D1. Establish the actual WebView2 to WSL2 path before expanding the workbench.
- **Files/areas:** apps/desktop/, crates/otto/, crates/otto-protocol/, xtask/
- **Validation:** `cargo xtask desktop-smoke --case first-turn`
- **Acceptance:** Windows: launch actual WebView2, connect through fixed stdio, stream the T8 result and stop.
  Protocol mismatch, stale build and disconnected engine are visible. No Electron, Python server or global shell IPC.
- **Depends on:** T8
- **Scenarios/tier:** `desktop` tier 1
- **Status:** pending

### T10 - Own project intake and the WGM authoring contract
- **Objective:** W1, W2. Make a brief, codebase, data or documents into reviewable work without a separate agent CLI.
- **Files/areas:** crates/otto-work/, crates/otto/, crates/otto-service/, fixtures/plans/
- **Validation:** `cargo test --locked -p otto-work --test wgm_contract`
- **Acceptance:** All mode and delimiter cases, plan-only stop, empty goal, rubric-only work, WGM round-trip,
  prerequisites, status, tier and scope validation pass. Reject cycles, untrusted configuration and concurrent edits.
- **Depends on:** T8
- **Scenarios/tier:** `wiggum` tier 1
- **Status:** pending

### T11 - Build and ship the real Beads command surface
- **Objective:** W3. Package pinned Go/CGO Beads and Dolt without requiring a global installation.
- **Files/areas:** release/components.lock, xtask/, crates/otto/, crates/otto-work/, fixtures/beads/
- **Validation:** `cargo xtask prepare beads && cargo xtask bd-contract --suite inventory`
- **Acceptance:** Build from the pinned Go source. Compare CLI tree, flags, aliases, schema, TTY, streams and exits
  with a separately verified upstream release. Fail on missing commands, CGO features or an unrecorded difference.
- **Depends on:** T1
- **Scenarios/tier:** `beads` tier 1
- **Status:** pending

### T12 - Exercise the whole CLI, not just the help tree
- **Objective:** W3. Bind every public command family to successful and degraded-path coverage.
- **Files/areas:** xtask/, fixtures/beads/, crates/otto-work/, docs/otto/
- **Validation:** `cargo xtask bd-contract --suite behavior`
- **Acceptance:** Include graph, workflow, lifecycle, compaction, gate, formula, agent setup, administration,
  history, queries and memory semantics. Compare side effects and stdout/stderr/exit, including expected denials.
- **Depends on:** T11
- **Scenarios/tier:** `beads` tier 2
- **Status:** pending

### T12D - Exercise Dolt and cross-process compatibility
- **Objective:** W3. Prove embedded, server, proxied, backup, migration, remote and federation behavior.
- **Files/areas:** xtask/, fixtures/beads/, release/components.lock
- **Validation:** `cargo xtask bd-contract --suite dolt`
- **Acceptance:** Two local peers exchange and reconcile history using the real backend. Restore a disposable
  backup; both upstream and packaged CLI reopen it. No JSONL substitution. Foreign leases are not locally reaped.
- **Depends on:** T11
- **Scenarios/tier:** `beads`, `recovery` tier 3
- **Status:** pending

### T12R - Verify connector and service surfaces
- **Objective:** W3. Keep external tooling behavior without giving any worker operator credentials.
- **Files/areas:** xtask/, fixtures/beads/, docs/otto/
- **Validation:** `cargo xtask bd-contract --suite connectors`
- **Acceptance:** Exercise real `serve` readiness and connector request/response contracts against local endpoints.
  Auth failures, unsupported offline fixtures and unverified live integrations are reported, not counted as passes.
- **Depends on:** T11
- **Scenarios/tier:** `beads` tier 3
- **Status:** pending

### T13 - Give the scheduler a fenced work store
- **Objective:** W4. Use one native or Beads store per project; no dual-written issue or memory database.
- **Files/areas:** crates/otto-work/, crates/otto-service/, fixtures/beads/
- **Validation:** `cargo test --locked -p otto-work --test store_contract`
- **Acceptance:** Both stores honor dependency direction, guarded claims and recovery. Compare races, owner-only
  heartbeats, stale closure, deferral, external edits and keyed memory. Store outage pauses work without a fallback.
- **Depends on:** T10, T12, T12D
- **Scenarios/tier:** `beads`, `recovery` tier 3
- **Status:** pending

### T14 - Schedule many bounded Wiggum attempts
- **Objective:** W5. Build a persistent, fair queue with fresh context, progress evidence, pause, drain and stop.
- **Files/areas:** crates/otto-service/, crates/otto-work/, crates/otto/, fixtures/plans/
- **Validation:** `cargo test --locked -p otto-service --test wiggum`
- **Acceptance:** One `build only` attempt. Two active slots by default. Three attempts at most per task by default.
  Enforce finite run budget across all roles. Block ambiguous usage, refusals, exhausted budgets and repeated stalls.
- **Depends on:** T13
- **Scenarios/tier:** `wiggum` tier 1
- **Status:** pending

### T15 - Accept work on the exact combined revision
- **Objective:** W6. Separate the author, frozen validation, independent review and serialized private integration.
- **Files/areas:** crates/otto-eval/, crates/otto-service/, crates/otto-space/, fixtures/projects/
- **Validation:** `cargo test --locked -p otto-eval --test integration`
- **Acceptance:** Rerun gates on the combined head, bind results to immutable IDs and block invalidation, stale
  results, overlap, changed gates and human-only rubrics. Only an accepted revision can unblock a dependent task.
- **Depends on:** T14
- **Scenarios/tier:** `wiggum`, `recovery` tier 2
- **Status:** pending

### T16 - Demonstrate restart, pressure and cleanup behavior
- **Objective:** W7. Reconcile durable intents and receipts across the journal, Beads, Podman and jj.
- **Files/areas:** crates/otto-service/, crates/otto-work/, crates/otto-space/, xtask/
- **Validation:** `cargo xtask soak --queued 1000 --real 16 --slots 2 --faults all`
- **Acceptance:** Exercise 1,000 queued synthetic items and 16 real isolated attempts, not 1,000 containers.
  Interrupt every handoff; require no duplicate accepted result, lost changes, orphaned ownership or cap overrun.
- **Depends on:** T15
- **Scenarios/tier:** `recovery` tier 3
- **Status:** pending

### T17 - Build an agent-authored inner Rust fork
- **Objective:** L1. Make the harness itself an experiment artifact distinct from task output.
- **Files/areas:** crates/otto-loop/, crates/otto-lab/, images/lab/, release/components.lock, xtask/
- **Validation:** `cargo xtask prepare lab && cargo test --locked -p otto-lab --test fork`
- **Acceptance:** Build a real source change offline, pin its executable digest, and launch in a new space.
  Invalid protocol, bad build and a request outside the grant cannot change the host, evaluator or incumbent.
- **Depends on:** T6, T15
- **Scenarios/tier:** `fork` tier 1
- **Status:** pending

### T18 - Prove a candidate and reverse a bad promotion
- **Objective:** L2, L3. Evaluate matched pairs and canary a winner on only the selected project.
- **Files/areas:** crates/otto-eval/, crates/otto-lab/, crates/otto-service/, fixtures/trials/
- **Validation:** `cargo test --locked -p otto-lab --test promotion`
- **Acceptance:** A winner needs complete independent evidence. Loss, tie, inconsistent model, incomplete pairing,
  judge change and missing efficiency data cannot produce a false win. Canary rollback survives restart.
- **Depends on:** T17
- **Scenarios/tier:** `fork` tier 3
- **Status:** pending

### T19 - Harvest project memory before cleanup
- **Objective:** L4. Provide searchable, scoped discoveries, counterexamples and durable facts.
- **Files/areas:** crates/otto-work/, crates/otto-service/, fixtures/beads/
- **Validation:** `cargo test --locked -p otto-work --test project_memory`
- **Acceptance:** Search, recall, explicit-key overwrite, bounded prime, links, supersession, deduplication and
  forget work on both stores. Raw facts remain project-local. No automatic prompt injection.
- **Depends on:** T13, T16
- **Scenarios/tier:** `beads`, `hive` tier 2
- **Status:** pending

### T20 - Feed the user's local hive without exporting project contents
- **Objective:** L5, L6. Turn verified evidence into relevant, revocable advice across local projects.
- **Files/areas:** crates/otto-hive/, crates/otto-service/, crates/otto/, fixtures/trials/
- **Validation:** `cargo test --locked -p otto-hive --test boundaries`
- **Acceptance:** Independent evidence produces an anonymous hint for a compatible second project by default.
  Duplicates, unrelated hints and private fields do not cross. Opt-out, retraction, revocation and outbox replay pass.
- **Depends on:** T18, T19
- **Scenarios/tier:** `hive` tier 2
- **Status:** pending

### T21 - Make the workbench usable for parallel projects
- **Objective:** D2. Surface projects, queue, spending, actions, changes, harness comparison and lessons.
- **Files/areas:** apps/desktop/, crates/otto-protocol/, crates/otto-service/, xtask/
- **Validation:** `cargo xtask desktop-smoke --case workbench`
- **Acceptance:** Windows: keyboard-drive a run, review policy, pause, cancel, inspect a failed lane, inspect
  evidence and undo a private change. Drafts, attachments, cursors and terminal results survive reconnect.
- **Depends on:** T9, T16, T20
- **Scenarios/tier:** `desktop`, `hive` tier 2
- **Status:** pending

### T22 - Produce one self-contained Linux payload
- **Objective:** D3. Lock the source build and assemble the CLI, SDK, Beads, Dolt, jj and OCI resources.
- **Files/areas:** xtask/, release/, images/, docs/otto/
- **Validation:** `cargo xtask dist --target linux-x64 && cargo xtask verify-dist --target linux-x64`
- **Acceptance:** From-source and prebuilt manifests agree. Isolated clean account runs offline without developer
  tools. Verify SBOM, notices, digests, dependency closure, executable bits, sizes and offline fork compilation.
- **Depends on:** T12R, T16, T17, T20
- **Scenarios/tier:** `release` tier 1
- **Status:** pending

### T23 - Deliver the same Linux payload through Windows
- **Objective:** D3, D4. Install verified Tauri resources into the chosen WSL distribution and support rollback.
- **Files/areas:** apps/desktop/, xtask/, release/, docs/otto/
- **Validation:** `cargo xtask dist --target windows-x64 && cargo xtask verify-dist --target windows-x64`
- **Acceptance:** Windows: verify clean install, missing prerequisites, tampered content, interrupted staging,
  deferred busy upgrade, backup, rollback and removal without modifying an unrelated project or distribution.
- **Depends on:** T21, T22
- **Scenarios/tier:** `release`, `recovery` tier 3
- **Status:** pending

### T24 - Separate the Otto release path from Freehand
- **Objective:** D4. Make the cutover reversible and document exactly what is supported.
- **Files/areas:** .github/workflows/otto.yml, .github/workflows/otto-release.yml, README.md, docs/otto/, xtask/
- **Validation:** `cargo xtask release-audit --offline`
- **Acceptance:** Windows: exercise both artifacts and identity checks from the release graph. No Freehand feed,
  credentials or remote write. Check build docs, notices, compatibility manifest, rollback and legacy CI separation.
- **Depends on:** T23
- **Scenarios/tier:** `release` tier 3
- **Status:** pending

### TZ - Demonstrate the whole packaged workflow
- **Objective:** D5. Prove both a code change and a non-code deliverable, including a harness experiment.
- **Files/areas:** xtask/, fixtures/projects/, fixtures/trials/, docs/otto/
- **Validation:** `cargo xtask demo --packaged --offline --distro Otto-Test`
- **Acceptance:** Windows: start in Tauri, resume in Linux, integrate two lanes, compare a real Rust fork,
  roll back a regression and recall one anonymous lesson on another project. No real inference, no publish.
  Require separate operator sign-off for entitlement, production signing and claims involving real integrations.
- **Depends on:** T24
- **Scenarios/tier:** `native-turn`, `desktop`, `wiggum`, `beads`, `fork`, `hive`, `release` tier 1
- **Status:** pending
