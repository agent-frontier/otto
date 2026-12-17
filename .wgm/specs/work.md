# Projects, Beads and Wiggum

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** Give Otto an outcome and walk away without coordinating parallel workers or cleaning up their checkouts.

**Magic moment:** Two independent changes pass, a dependent item starts from their combined result, and the
original directory is untouched. Interrupt the process and see the exact remaining work instead of a restarted run.

**Smallest demo:** Import a plain directory and a two-item WGM plan, run one item with `/wgm build only`,
inspect validation and resume with `/wgm build`. Repeat in Beads mode with two independent parents and one child.

## Requirements

| ID | Contract | Proof |
|---|---|---|
| W1 | Accept a goal, folder, selected revision or data set without initializing the user's directory. | T5, T10 |
| W2 | When a user invokes `/wgm`, honor its phase boundary and round-trip the WGM plan contract. | T10 |
| W3 | Expose the whole pinned `bd` CLI, with its real data engine, errors and interoperability. | T11, T12 |
| W4 | An active item has one owner. Claims, recovery and project memories belong to the chosen work store. | T13 |
| W5 | Each attempt starts fresh, within bounded resources. A stale result cannot advance the project. | T14 |
| W6 | A child may start only from independently verified, integrated prerequisite revisions. | T15 |
| W7 | After a crash or partial commit, reconcile before admitting further work. Do not repeat a side effect. | T16 |

## Project input and `/wgm`

- The project record is typed and versioned: goal, input manifest plus digests, deliverable paths/types, criteria,
  independently controlled checks or rubric, image, permitted destinations, budget and selected work store.
  A brief alone can start the interview. Missing success signals produce a proposed validation task or a human
  review requirement, not a guessed success. No source code, VCS, language or framework is mandatory.
- Materialize a private copy on the Linux filesystem. Snapshot an explicit revision or approved file manifest.
  Preview omissions and dirty/untracked choices. Never copy VCS metadata, credentials, holdouts or other
  sessions. Plain inputs receive an internal `jj git init --no-colocate`. Large immutable inputs are referenced
  read-only by digest; do not duplicate them in every workspace. Do not auto-run repository setup commands.
- Implement the workflow in Rust, **not** by executing a local skill, `pi`, shell runner or an external CLI agent.
  Map `/wgm` and `otto wgm` to one parser: grill, analyze, plan, build, loop alias, review, `only` and colon
  forms. A mode word needs a delimiter; free text is a goal. Planning ends at a reviewable contract. Execution
  requires an explicit run. `build only` admits one implementation attempt, never drains the rest.
- Import `.wgm/IMPLEMENTATION_PLAN.md` only. Unique case-insensitive IDs, bare file/directory scopes, objective,
  validation, acceptance, tier, exact status aliases, notes and explicit prerequisites. Resume eligible
  in-progress work first. Refuse duplicates, malformed status, cycles, missing gates and ambiguous mappings.
  Declare `Depends on` as an Otto extension. Preserve unknown fields and Markdown structure. Keep original
  plan text outside lanes. A single writer projects status and evidence to the managed copy using a digest
  precondition. Concurrent edits stop projection for reconciliation. Source export is explicit and non-destructive.
- A worker gets its selected task, public tests, material it may inspect and prior bounded evidence, not a
  prescription. It may propose discoveries, alternatives, new dependencies, checks and harness changes. A
  discovery links back to its source without becoming a blocker or expanding the authorized scope by itself.

## One authority for each fact

| Fact | Owner |
|---|---|
| Authorized intent and gate | Frozen plan and project manifest. Changes start a new generation. |
| Issue graph, assignee, ready/blocked, project facts | One selected store: native Rust/SQLite or real Beads. |
| Attempts, resource reservations, evidence, replay cursor | Supervisor's private SQLite journal, not the UI. |
| Source and integrated results | Supervisor-managed `jj` repository with immutable commit IDs. |
| Display state | Rebuildable workbench projections. Never a scheduling input. |

The standard bundle offers full Beads mode plus a standalone native mode. Choose explicitly at creation;
never open a `.beads` directory as SQLite or fall back to an empty native store on failure. No bidirectional
live sync or claim that JSONL is Dolt history. The native store implements the common workflow, not a second Dolt.

## Full `bd` contract

- `otto bd` is a **human CLI** route to the verified upstream binary, not a command string evaluated by a shell.
  Preserve arguments after `bd`, cwd, terminal and pipes, stdin, machine output, signals and exit status.
  The exact operator command may have normal upstream effects; launching Otto alone must not invoke it.
  No general-purpose pass-through in the WebView or a worker. Use only narrowly typed operations from the service.
- `bd` v1.4.0 is the first reference: enumerate the 118 documented top-level families, actual subcommands,
  aliases, global flags, help and schemas from a separate pinned build. Exercise every family with success and
  failure fixtures or mark the gap blocking. Compare normalized nondeterminism only, never errors or missing
  fields. Include `serve`, embedded/server/proxied operation, migrations, backup/restore, queries, administration,
  gates, formulas, molecules, messaging, history, remote sync, federation, agent setup and all external connectors.
  Upstream help alone is not proof; docs can be generated from builds without CGO.
- Rust owns the typed workflows and local observations. Use `bd schema`, `--json`, dependency direction,
  `discovered-from`, parents, blockers, deferrals, `ready`, guarded claims, `heartbeat`, `reclaim`, `unclaim`,
  `remember`, `memories`, `recall`, `forget` and capped `prime` behavior. Start with real Go operations.
  Replace a path with native logic only after differential tests prove the same results, errors and persistence.
  No raw Dolt table writes. No `br`. No custom fork of Go code just to rename a command.
- Initialize a new managed Beads space away from source control with `bd init --non-interactive --skip-agents
  --skip-hooks --prefix otto`. Connect existing stores only by selection. Serialize embedded writes; use the real
  server for external concurrent writers. Store configuration is operator-controlled. No automatic remote activity.

## Recovery model

- Use a unique project, run, task, attempt generation and actor per claim. Persist intent **before** external
  effects. On Beads, reserve a slot, claim eligible work under the unique actor, check current prerequisites,
  record the receipt and renew only at the granting replica. Heartbeats are local, not a distributed lock.
  Where supported, close by guarded status update against the exact assignee and `in_progress`; guard failure
  parks the result. Prove close policy and event equivalence before relying on the path.
- A leased attempt is prepared, run, frozen, checked, independently reviewed and proposed for integration.
  Only the supervisor can advance the private head. Revalidate a changed base in a fresh merge workspace;
  serialize integration per project. Store a proposed commit and receipt before exposing the new head. If the
  external outcome is unclear, park that project, inspect the work store and revision, then finish once or retain
  for manual recovery. A bead closed externally is not an Otto pass. No cross-store atomicity claim.
- Default two active slots across projects, three solution attempts per task including the first, and a finite
  operator dispatch budget per run. Reviews and paired trials use the same slots and budget but are not solution
  retries. No new trial panel without budget for all its pairs. Release slots before waiting on children.
  Pause on account limits, ambiguous billing, missing gates or exhausted budget. Refusals are terminal. No
  auto-switch of provider. Repeated identical failure without new evidence parks the item instead of busy looping.
- No shared writable checkout. Create each lane at a pinned parent with `jj workspace add --no-colocate
  --sparse-patterns full --name NAME -r COMMIT DEST`. Export only approved file contents into its space.
  Quiesce writes, validate a bounded output manifest and apply to the private workspace before snapshotting.
  Hold conflicts and stale work for inspection. Forget only a known finished workspace; forgetting does not
  remove its files. Retain failed-cleanup handles and retry only owned cleanup. Never delete the user's folder.

Operational stress dominates: stale work, mixed outcomes, disk pressure and retries. See `../rugged/otto.md`;
holdouts `wiggum`, `beads` and `recovery`. Multi-machine scheduling is not implied by Beads federation.
