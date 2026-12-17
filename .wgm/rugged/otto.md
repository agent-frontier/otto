# Field review: Otto plan, 2026-12-17 UTC

Scope: the hard identity cut, website, native harness, bounded Wiggum runs, inner-loop experiments and release.
Mode: `/rugged plan` (companion). This judges the verification design, not a built product.

## Context and evidence

- Operator: a developer using a native Windows workbench plus Ubuntu on WSL2, or the same Linux CLI headlessly.
  Future users may have no development toolchain. Do not assume a staffed service or a permanently running VM.
- On this host `wsl --list --verbose` showed Ubuntu on WSL2. Linux probes found amd64, systemd, OpenSSL 3.0.2,
  Rust 1.94 via rustup, `jj` 0.46 and rootless Podman 3.4.4. `podman info --format json` reported cgroup v2,
  delegated **memory and pids**, not CPU. The default non-login PATH selected Rust 1.75, not the SDK floor.
  Go tools observed were older than the upstream Beads build pin. No global `bd` was found. Use explicit versions.
  These are capability observations, not evidence that a worker has actually run with the promised isolation.
- Windows-side `rustc -V` reported 1.94. The registry-verified SDK crate's `cli-version-in-process.txt` pins
  runtime 1.0.128. Public docs confirm declaration-only tools but warn an in-process panic can kill its host.
  The Python reference uses a private login interface; Rust device sign-in is a proof obligation, not assumed.
- GitHub Pages returned 200 for the old README at `f0e2395f46d0`. Settings showed legacy `main:/` publication.
  The Wiki endpoint led to the repository; no existing Wiki Home was established. A green build is insufficient.

## Bottlenecks and reductions

| Bucket | Failure | Reduction and cost |
|---|---|---|
| Intrinsic | A worker grades itself, or separate stores decide differently. | External frozen checks and receipts. |
| User capacity | Wrong package, unsafe host fallback or confusing claims. | One verified bundle and visible stops. |
| Operational stress | Lost owner, duplicate output or stale work. | Bound concurrency; pause on uncertainty. |

**Operational stress dominates.** Queue depth is not parallel capacity. Use one local supervisor and one store
per project. Spend disk on sealed images instead of assuming network access. Pay for clean evaluation when a
variant is eligible, rather than promote every suggestion. Protect the host by withholding privileges, not by
expecting every generated tool to behave well. One public doc source costs a staging step but avoids wiki drift.

## Field checks

The IDs below bind to the **exact command** of the same ID in [the ledger](../IMPLEMENTATION_PLAN.md).
They are future implementation gates. Linux commands run in a disposable non-root account on both native Linux
and Ubuntu/WSL2; Windows checks start on the Windows side. No fixture is a live-service endorsement.

| Gate | Origin and stress | Required observation and recovery |
|---|---|---|
| B0-B1 | Linux, unrelated package and old home present | Only Otto resolves. Reject wrong source; no import. |
| B2-B3 | Chrome, narrow TTY, both themes, broken image | Bus or text fallback, usable first step. Reject stale copy. |
| P1, P1W | Serve `/otto/`; edit a guide, remove a chapter | Correct links/search; missing chapter fails build. |
| P2-P3 | Untrusted PR, authorized push and public browser | No PR write; reject stale SHA. Restore verified site. |
| T1-T2 | Wrong library or duplicate final chunk | Hard failure or one handoff. Delete session. |
| T3 | Expiry, policy change and host crash | No late tool or leaked data. Reap, invalidate and reauthorize. |
| T4 | Edit transcript during action; inject invalid edit | Preserve tail once and last accepted state. Never replay. |
| T5 | Two siblings, stale working copy and dirty input | No shared writes. Park mismatch and preserve both changes. |
| T6 | Real Podman, insufficient controller, long child | No host fallback. Stop descendants; retain failed cleanup. |
| T7 | Isolated TLS fixtures, redirect and mid-flight revocation | Only allowed request seen. Revoke independently. |
| T8-T9 | Cross-OS task, disconnect, incompatible peer | Correct exit. No second scheduler. Reconnect safely. |
| T10 | Plain folder, invalid contract, concurrent plan edit | No unexpected worker. Require reconciliation. |
| T11-T12R | Real Go/CGO tool, local peers and service failures | Same side effects as reference. No silent downgrade. |
| T13-T14 | Competing claims and exhausted budget | One fenced owner. Revoke stale calls and pause the item. |
| T15 | Clean lanes conflict when combined | No stale pass. Revalidate actual head or retain a blocked result. |
| T16 | 1,000 queued items, 16 real runs, 2 slots, failures | No exceeded cap or duplicate acceptance. Reconcile once. |
| T17-T18 | Real fork build, partial proof, bad canary | Pin or restore the incumbent on restart. |
| T19-T20 | Two projects, duplicate evidence, revoked share | One anonymous hint. Retract on loss. |
| T21 | Windows, slow reader and stopped distro | Snapshot on gap, preserve drafts. Park interrupted calls. |
| T22-T23 | Offline install, bad archive and busy upgrade | Refuse damage. Keep previous version and state usable. |
| T24, TZ | Windows package, Linux profile, code and CSV | Show proof, no stray writes. Block on any missing path. |

**Field-test gaps.** Existing product behavior and API support reach rung 2 (cited sources) with host/settings
observations at rung 4. No new implementation claim reaches rung 4 yet. Real SDK wire, effective containment,
performance under load, signing and live operator calls remain unproven. Require the named gates and direct
operator evidence before claims. In particular, the soak test is not a throughput promise.

For an authorized manual check, use a disposable project and `otto login`, `otto models`, then
`otto -p "Return only the word ready."`. Expect `ready` and an attributed usage record; cancel a second request,
sign out and verify the affected session can no longer start work. Stop on missing entitlement or policy errors.
This costs real usage, is never an automated test and is not authorized by this plan. For external integrations,
use a separate operator-controlled test tenant per claimed connector; no real customer projects.

**Verdict: RUGGED.** The plan has failure and recovery checks at the boundaries on which it relies.

**Highest-leverage next action:** make B0 reject upstream and unrelated installation or update targets before
renaming the application. A working command that installs someone else's package is worse than a failed install.

## Terminal bus and local policy diagnostics, 2026-12-17 UTC

Quick-track plan review, inline rubric. B2A and C1D do not change the native roadmap or policy enforcement.

1. **Operator/environment:** The current Python CLI user, in wide/narrow terminals and light/dark themes.
   The Copilot adapter may have managed, unresolved or unavailable policy.
2. **Bottleneck:** User capacity dominates: noisy art and a fabricated remote HTTP refusal obscure what happened.
   The intrinsic boundary remains unchanged: Otto cannot enforce managed Copilot controls.
3. **Simplify:** Smaller ASCII art; fixed, allowlisted diagnostic reasons. No new flags, dependencies or policy bypass.
4. **Exact checks:** Run each task's validation command from the checkout. The terminal suite rejects wrapping
   or missing text; the Copilot suite rejects leaked settings, lost policy stops or false remote attribution.
   Recovery is the existing plain welcome, or using an approved client/asking the administrator, not an auto-retry.
5. **Plan verdict: RUGGED.** Both slices have exact offline failure checks; no live-service success is claimed.

**B2A review verdict: RUGGED.** The updated drawing passed 29 terminal tests and pyflakes. A rendered welcome
confirmed the small side profile, three windows and two wheels. Existing tests cover both palettes, 41/80-column
layouts and 30/39/40-column text fallbacks. The change removes a drawing row, not session information.
Direct diff review was used under host small-diff rules rather than delegated review.

**C1D review verdict: RUGGED.** All 137 policy/retry/documentation checks, repository pyflakes and the Python 3.9
stdlib import gate passed. The diagnostic regressions failed on the preceding code. The actual `serve` encoder,
child-process bridge, provider and user-facing error formatter distinguish local policy blocks from remote 403s.
The SDK/policy input is fake; no live-service recovery is claimed. Private setting values do not cross the pipe,
the request is not retried, no command executes and existing mid-turn policy stops remain covered.
Direct scope/spec/code review replaced delegated reviewers under host small-diff rules.

## Managed Copilot settings that restrict nothing, 2026-12-17 UTC

**C1E review verdict: RUGGED.** C1D's block was too broad. Any managed key stopped Otto, even when the policy
contained only a default model and an empty permission object. A live read-only resolve for the affected account
showed exactly that: a server layer with an overridable `model`, empty `permissions`, no fail-closed state and no
bypass restriction. Otto now accepts only that case. Permission rules, intersected allow lists, prompt defaults in
the evaluation context and every other key still block. The runtime's `compose` preview supplied the fixture shapes.
The patched checkout then completed a live Copilot turn and a bash tool round trip.

**B2B review verdict: RUGGED.** B2A's compact mark read as a hut: its windows were bracket pairs and its wheels
floated below the body. The new mark follows the SVG: a sloped windshield, three framed windows, a headlamp and
wheels set halfway into the body. Each cell takes its logo role from the existing palette. Candidates were compared
beside the SVG in both themes, then checked in a real pseudo-terminal. Without color the shape still reads as a bus.
The wider mark raises the drawing threshold from 41 to 52 columns; narrower terminals keep the text welcome.

**B2C review verdict: RUGGED.** The brand now follows a classic hooded school bus with rock-and-roll energy: an
orange lightning stripe and an angular OTTO wordmark. It uses generic motifs only, with no character likeness and
no lettering bolt that would resemble a band's trademark. The unchanged favicon check failed a four-window draft at
16 and 32 px, so the final keeps three windows and larger wheels. `make brand` still regenerates every surface from
one SVG, and the README cache key moved to `otto-3`. AI hero and social art (B2D) waits for assetgen deployments.
