# A product homepage and a searchable wiki

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** A visitor to <https://agent-frontier.github.io/otto/> can tell why Otto exists, see its actual status,
and reach the right instructions without searching GitHub.

**Magic moment:** A visitor goes from a plain-language example to the exact page explaining what gets shared.
A single Markdown edit fixes that page on GitHub and the rendered site. A republished README does not count.

**Smallest demo:** Follow the bus from the hero to the getting-started guide, the inline safety note and a
working example on a narrow screen. Reload a deep link and follow a cross-guide anchor.

| ID | Contract | Proof |
|---|---|---|
| P1 | The static homepage has its own layout, story, example and clear navigation at `/otto/`. | P1 |
| PW | `/otto/wiki/` has search, related topics, deep links and Edit on GitHub from the same Markdown. | P1W |
| P2 | Only the tested public artifact is eligible for deployment, never the repository or local agent UI. | P2 |
| P3 | The verified live site reports the intended revision; the GitHub Wiki Home points there. | P3 |

## What is already there

The public URL returned 200 and served the old README, hero and installation links at `f0e2395f46d0`.
`gh api repos/agent-frontier/otto/pages` reported `legacy`, `main`, `/`, HTTPS enforced. The repository homepage
already has the right URL. No custom domain or Pages branch is needed. The About description still names the
upstream. Issues, Discussions and private vulnerability reporting were disabled; don't link to unavailable channels.

## A visitor's path

- **Home, `/otto/`:** bespoke HTML/CSS, not an mdBook chapter. Lead with the amber bus and Otto wordmark,
  one sentence about why, then **Start here** and **Explore the wiki**. Keep Source and Releases secondary.
  Give space to one illustrated example, not a wall of features. One line traces two attempts toward a
  checked result; a second example in the wiki explains a software change. No bus puns in navigation.
  End with an honest Available / Planned table and a link to origin and licensing. Use the same visual identity
  in navigation, focus states and theme choices on both surfaces. No carousel, generic stock image or telemetry.
- **Example, explicitly labeled as a design until proven:** two CSV exports contain the same order. One
  attempt double-counts it. An independent totals check rejects that result; a fresh attempt tries another
  method. Show the corrected output and the evidence, not a fake live terminal.
- **Wiki, `/otto/wiki/`:** use a task-oriented index plus search, breadcrumbs or sidebar context, a glossary,
  stable headings, related pages, copyable examples and **Edit on GitHub** to the real Markdown source.
  Keep the history of normal pull requests. The GitHub Wiki is a signpost, not a second set of docs.
- **Learn:** What is Otto? Why a fork? One Bash tool, editable context and Wiggum in plain language.
  **Use:** Start here, Copilot, project types, examples, checking results, pause/resume, troubleshooting.
  **Understand:** Isolation, approved destinations, Beads, private revisions, budgets, harness experiments,
  memory, opt-outs and rollback. **Contribute:** Architecture, source builds, CLI/config reference and provenance.
  Mark capabilities under design on every relevant page; search results must not misrepresent status.

## Build and publish

- Use a small static landing page at `/otto/` and a themed **mdBook** under `/otto/wiki/`. Pin the verified
  build-time renderer (candidate 0.5.4); no framework, third-party scripts or runtime APIs. A public visitor never
  needs a local service. Do not ship `src/otto/web`, Tauri IPC, sessions, test files or the checkout.
- Keep the short why, status and start path in marked README sections; extract them during staging. Use one
  ordered summary to stage selected `docs/*.md`, ensuring every chapter actually exists before building.
  Set `create-missing = false`. Stage by allowlist because mdBook otherwise copies non-Markdown files too.
  Reject symlinks, unexpected files and private material. Resolve links outside the selected book to the correct
  repository blob. Use local bus assets, descriptive alt text, relative or prefix-aware URLs and a usable 404.
- Configure `site-url = "/otto/wiki/"`, local search and source-aware edit links. Link translated READMEs.
  No guessed binaries, inactive issue links or roadmap features shown as available. On phones and with
  scripts disabled the why, navigation and first command remain readable. Check keyboard order, contrast and
  motion settings. Keep the hero to one screen of meaning, not a list of technologies.
- Test at `/otto/`, not just `/`. Crawl links, fragments, redirects, canonical and social metadata, icons,
  CSS, search and CSS-contained asset URLs. Verify `wiki/` and a deep page from a clean tab. Embed a public
  revision marker. A change to guide source must change the corresponding output without editing a second copy.
- Configure a dedicated pinned GitHub Actions workflow. On PRs build and test with `contents: read` only.
  Deploy only the same checked allowlist artifact from `agent-frontier/otto` on `main` or a deliberate dispatch
  for that ref. Use a dependent `github-pages` environment job with `pages: write`, `id-token: write` and
  `contents: read`, one deployment at a time. No contributor code in the privileged deployment job.
- After authorization, change Pages source from branch publishing to GitHub Actions once a good artifact is
  available, check that fork workflows are enabled, then deploy and verify from outside GitHub Actions.
  Update About to remove the stale brand while retaining the existing homepage. If the smoke test fails,
  redeploy the last verified artifact, not the repository root. On the first cut, keep the prior working site
  until deployment is ready and retain a reviewed static maintenance page for recovery.
- **GitHub Wiki Home only:** the Wiki setting is enabled but a public visit returned to the repository and
  no existing wiki HEAD could be confirmed. After verifying Pages, inspect the authenticated Wiki tab.
  Create the first Home page through GitHub if needed. If an existing page has content, preserve it and add
  the pointer rather than replacing it. Use ordinary Markdown links, not a script or an assumed redirect:

  > [Read the Otto wiki](https://agent-frontier.github.io/otto/wiki/) for setup, examples and how Otto works.
  > [Meet Otto](https://agent-frontier.github.io/otto/).

  Visit the tab signed out and follow both links. No generated copies, sync bot or write token in site CI.

Operational stress dominates: a green PR or HTTP 200 can still serve the wrong product. See `../rugged/otto.md`
and the `pages` holdout. Publishing is a distinct operator gate, not permission to push or edit GitHub now.
