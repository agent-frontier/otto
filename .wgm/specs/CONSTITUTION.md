# Otto design constraints

These constraints apply to every Otto task. Together with the root contributor rules they define the port.

1. **Freedom of method.** Keep Freehand's minimal model contract in the baseline. A person starts a Wiggum run
   and chooses its outcome and resources. No new planning, approval, task or subagent tool. A user-selected
   experimental profile is separate; never rewrite the baseline prompt, Bash schema, notes, meter or first context.
2. **One trusted boundary.** The signed Rust supervisor owns policy, SDK access, budgets, state, validation and
   delivery. Model output, project contents, agents, generated Rust and lessons are untrusted. None gets host
   execution, service credentials or authority over the judge. Provider refusals and unresolved policy stop work.
3. **One owner per fact.** Each project has one work store. A plan defines intent, not proof. Evidence belongs
   to a specific input, attempt, harness, result and check. An uncertain operation is reconciled, not repeated.
4. **Reversible by default.** Private revisions, scoped retention, explicit export and versioned rollback. Never
   silently enable a service, switch stores, retry a possibly billed request, weaken isolation or publish work.
5. **Local by default.** Never log secrets, device codes, authorization payloads or private configuration. No
   cross-project content transfer. Only validated anonymous heuristics cross local projects automatically.
   No external learning report without separate project consent. No raw prompts, patches or traces in reports.
6. **Proof before claims.** Each behavior change has a failing-then-passing offline test. Never call a real model
   in a test. Exercise actual SDK, `jj`, Podman, Beads and Windows boundaries separately from simulations. No
   feature claim on a skipped check. A live operator demonstration is separate from tests and needs authorization.
7. **Accessible operation.** Keyboard and visible state for pause, stop, blocked reason, evidence and recovery.
   Project data and decisions survive a window closing. No promise of running through a stopped Linux instance.
8. **Distribution.** Rust workspace and Tauri 2; Go/CGO for upstream Beads. Respect all notices and binary terms.
   A download may contain private executables and OCI layers. It must not depend on a user's global tool versions.

Hard-cut the active Python/Electron product to Otto **first**. Preserve its behavior and checks as the
reference for the native port. Keep all four version locations aligned. Use independent Otto product, signing
and release identities. Follow contributor rules for small commits, line lengths, tests, no changelog edits
and no push/tag without request. Name/path corrections only are authorized in root `AGENTS.md`. Model-facing
paths follow the new identity; no changes to instructions, schema, meter or behavior are part of the rename.

At review, require independent spec and quality checks, the field review in `../rugged/`, and the task's exact gate.
Record any proposed deviation with its affected requirement and operator decision before adopting it.
