# Evolving the inner loop

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** A project can benefit from a better way of working without its agent editing the application supervising it.

**Magic moment:** A second, unrelated project benefits from a measured improvement without seeing the first
project's content or running its code. Simply saving a transcript or announcing a lesson is not learning.

**Smallest demo:** Give a data-cleaning project a messy CSV and a frozen output check. Let a lane build a Rust
variant that indexes the input once, instead of continually rediscovering it. Compare it with the incumbent,
then show the resulting advisory to a documentation project that also needs to index large inputs.

## Requirements

| ID | Contract | Proof |
|---|---|---|
| L1 | Workers can create local tools and compile a real modified inner Rust loop, never its supervisor. | T17 |
| L2 | Each candidate is compared to an incumbent against independent cases under equal conditions. | T18 |
| L3 | Only project-local, reversible promotions can occur automatically. Bad canaries restore the incumbent. | T18 |
| L4 | Future workers can consult relevant project facts, failed attempts and their supporting evidence. | T19 |
| L5 | The local hive learns automatically from verified outcomes without sharing executable or private data. | T20 |
| L6 | External learning reports require explicit per-project consent and a separately selected destination. | T20 |

## What changes, and where

1. **Working memory:** the agent chooses how to edit its own transcript, take notes, make scripts and select
   evidence. A new Wiggum attempt gets a new transcript, not a recursive conversation dump.
2. **Harness lab:** a selected experiment profile provides the inner Rust crate source, versioned message schema,
   examples, a private output location and an offline compiler image. The model may change its own scheduling
   within a step budget, local search, context packing, scratch tools or project-specific instructions. It can
   decline to experiment. No injected planner or new model tool. The baseline remains independently runnable.
3. **Trusted perimeter:** untrusted builds run in disposable spaces using a pinned toolchain, locked offline
   dependencies and a private build directory. Store source diff, input digest, compiler/image digest, binary
   digest and protocol version separately from the deliverable. Run the candidate as an isolated executable,
   never a host plugin, linked library, installer or replacement for the verified supervisor or SDK host.
4. **Capabilities:** bind frames to an attempt outside the worker. Enforce a byte ceiling, sequence, cancellation,
   one outstanding request, model/role/budget and policy outside its code. No API for arbitrary host commands,
   adjusting grants, changing the validator, reporting its own score, launching siblings or publishing a result.
   An invalid frame ends that trial; the baseline remains available. A result exit code is not trusted evidence.

## Evidence and promotion

- Pin task and input digest, model identifier and settings, provider/runtime, evaluator, image, budget and
  candidate before judging. Blind the worker to holdouts. Recreate each trial separately from clean inputs.
  Never run project-supplied validators on the host. A frozen checker and an independent evaluator inspect
  outputs; no candidate can rewrite its own test, judge, rubric, baseline score or prior evidence.
- First require ABI and deterministic regressions to pass. For automatic promotion use two disjoint panels
  of five paired cases. Alternate order. In **each** panel require every hard invariant, no solved-case loss,
  and either more solved cases or equal quality with at least 10% fewer median metered tokens per paired case.
  Missing usage cannot win on efficiency. Ties, missing pairs, changed conditions, subjective-only goals and
  insufficient budget keep the incumbent. Offline replay proves selection logic, not that a live model is better.
- Stage the winner for one matching new task. Quarantine it and restore the last known good digest on any
  failed canary, contract violation or operator rollback. Activation is a compare-and-swap, never a hot patch.
  Preserve counterexamples and require a fresh trial after a relevant model, toolchain or evaluator change.
  Run only one variant generation at a time per project; nested self-forking cannot recursively multiply work.

## Learning without leaking

| Scope | Durable record | How it reaches the next attempt |
|---|---|---|
| Project | Keyed facts, evidence references, dead ends, context, exceptions and supersession links. | Opt-in reads. |
| Local hive | Validated condition, technique, counterexample class, support and effect buckets. | Advisory. |
| Upstream | Same anonymous summary and schema version, never executable content. | Separate opt-in. |

The project work store owns its facts. Harvest lane proposals and failures before cleanup. Keep raw provenance
only inside that project; compute support from unique independent evidence rather than repeated messages.
Promote an anonymous hint only after two independent checks confirm it or a successful trial and canary agree.
Never export free text, source, patch, executable, prompt, URL, path, identifiers, transcript or credential.
Use a closed vocabulary plus bucketed metrics, not cosmetic redaction. Unclassifiable lessons stay local.

Rank compatible evidence by relevance, distinct support and counterexamples. Offer at most three hints and
2 KiB combined via an optional read through Bash, with elision visible. Never silently prefix the baseline prompt.
Allow inspect, mute, supersede, retract and forget. Remove retracted evidence from aggregates and invalidate
dependent hints. An unsupported new project must validate a suggestion itself, not inherit executable policy.
External consent is off by default, revocable before delivery, and unrelated to planning-tool consent. Keep an
idempotent local outbox, deduplicate, and retain delivery status. Do not claim to retract an already sent report.

Intrinsic risk dominates: a faster variant can be a worse solver or grade itself. Spend extra evaluation work
rather than authorize an unmeasured change. See `../rugged/otto.md`; holdouts `fork` and `hive`.
