# Otto first: hard cut, bus, then the reason for the fork

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** Someone arriving from a search, package or screenshot can identify Otto, see why it exists, and run
what works today without installing or updating an unrelated product.

**Magic moment:** The bus seen in the README is the icon in the window and the welcome mark in the terminal.
Opening the app never discovers or changes a prior installation's sessions or account.

**Smallest demo:** From a fresh checkout build the wheel, launch `otto --version`, open the dark and light
welcome screens, and follow the README's first offline example. Verify the artifact and its update destination.

| ID | Contract | Proof |
|---|---|---|
| I1 | Installer, update, signing and publish paths cannot target the upstream project or unrelated packages. | B0 |
| I2 | Active identifiers, paths, commands, configuration, tests, packaging and UI are Otto only. | B1 |
| I3 | Original bus artwork works at favicon, desktop, documentation and text-only sizes. | B2 |
| I4 | All current guidance is accurate; historical material does not claim results or support for Otto. | B3 |

## Hard cut

- `Otto` in prose and product names; `otto` for the command, Python import, binary and asset namespace.
  `src/freehand` becomes `src/otto`; use `OTTO_*`, `OTTO_HOME`, `~/.otto`, project `.otto`, `otto.*`
  storage keys, `window.ottoDesktop` and `io.github.agent-frontier.otto`. Use `agent-frontier-otto` as a
  local Python distribution identifier; no claim of registry ownership. PyPI `otto` is unrelated.
- Bind the installer to `agent-frontier/otto` or an explicitly selected local build. Gate publishing, updates
  and package-manager upgrades on verified Otto identity. Disable inherited automatic publication, remote
  checks and signing until configured. Do not rename third-party IDs or borrow upstream credentials.
- Cover generated metadata, both lockfiles, CLI help/errors, launchers, session env, agent paths, APIs and
  user agents, home/trust lookup, MCP/ACP, Harbor class, exported HTML, state keys, custom events, translation
  keys, desktop bundle, update artifacts, GitHub templates, CI selectors, scripts, fixtures and documentation.
  Change root `AGENTS.md` names and paths only. Test renames as one coordinated cut, never two public names.
- No aliases, shims, environment fallback, data migration, credential lookup in old state or old release feed.
  Do not rewrite Git history, MIT attribution, the changelog, historical release records or original paper titles.
  Restrict remaining upstream mentions to reviewed locations with a reason; no directory-wide exception.
  Scan case-insensitive tracked contents and paths, packaged contents, generated artwork and rendered screens.

## Bus brief

One original city bus in side profile. A warm amber body, ink outline and two round wheels echo the two O's;
two window dividers suggest the t's. At small sizes use the silhouette, not tiny lettering. Pair it with a
plain Otto wordmark where space permits. No mascot, novelty font or route-number joke.

Use a single SVG master to generate light/dark lockups, favicon, README banners and desktop PNG/ICO assets.
Regenerate the digest manifest. Derive a small monochrome terminal bus with a text-only fallback. Replace the
old signature-specific pen geometry in splash and welcome motion with a short, skippable pull-in. Preserve
once-per-window behavior, reduced motion, safe static fallback, focus and no layout jump. Inspect the rendered
16/32 px marks, large icon, both themes, narrow terminal and reduced-motion page; hashes alone are not evidence.

## Writing brief

**Suggested opening during the port:**

> Most projects take more than one try. Starting fresh helps, but it shouldn't mean losing what worked.
>
> We're building Otto so agents can try different approaches in separate workspaces. You get the result,
> the checks behind it and the choice of what to keep.

Say why before naming the stack. Give one concrete example, an honest status table and one tested start path.
While the Python reference runs commands as the user, keep that warning beside the first command. Mark planned
isolation and learning as planned. Switch to present tense only as each gate passes. Link detailed guides.
Remove inherited badges, leaderboards, slogans, obsolete demos, rankings and unsupported installation claims.
Keep one short origin credit and the required legal notices. No upstream benchmark becomes an Otto result.

After the bus lands, re-audit all 32 baseline Markdown files plus new docs and non-Markdown entry points.
Use the [baseline report](../docs/audit/README.md) as a checklist. Cover every translation and all links,
examples, screenshots, platform claims, support contacts and disclosure routes. Put prerequisites, the
permissions warning and the expected output of `uv run otto --version` before login. Explain that excluding
untrusted instructions does not limit command permissions. Preserve the trust guide's existing anchor.
Link the optional Python 3.11+ adapter from Usage and each locale until replaced. Correct the provider table,
add `--model` to `openai-chat` examples, and remove the unsupported `writable_roots` claim. Show a real project
mount, not the image build folder, in the OCI example. Keep operator-started orchestration distinct from tools.
Do not invent policies, private contacts or working releases. A missing private reporting path blocks
product publication, not the implementation plan.

User capacity dominates: people will follow the first command they see. Prefer a source-only, verified path to
an attractive but unowned package. See `../rugged/otto.md`; holdout `identity`.
