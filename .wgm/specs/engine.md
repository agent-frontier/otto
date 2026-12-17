# Native engine and Freehand contract

Subject to [the constitution](CONSTITUTION.md). Exact commands are in the [task ledger](../IMPLEMENTATION_PLAN.md).

**Job:** A developer can run a Copilot-backed task on Linux or WSL2 without Python, Electron, a Node runtime,
an installed Copilot CLI or a second autonomous agent.

**Magic moment:** The model edits its own context through Bash and the next request contains the edit exactly
once. The operator can still see what actually happened. A chat window that only streams text does not qualify.

**Smallest demo:** Start an isolated native SDK host, feed two deterministic responses from a loopback fake,
return one requested tool, then import an edited result. Extend this to a real Bash execution in a rootless
space. Compare the outgoing messages and tool definitions, not merely the visible answer.

## Requirements

| ID | Contract | Proof |
|---|---|---|
| E1 | When the native library is missing or mismatched, fail before opening a session; never switch transport. | T1 |
| E2 | For each step import history into a fresh empty SDK session and return calls without executing them. | T2 |
| E3 | If policy, auth or the provider refuses, withhold calls, stop visibly and discard an unsafe response. | T2, T3 |
| E4 | Preserve the baseline prompt, tool, trust, edits, current tail, meter and last accepted transcript. | T4 |
| E5 | While a space runs, admit only its inputs, current transcript, writable scratch and declared outputs. | T5, T6 |
| E6 | If egress is requested, allow only a project-approved destination through a scoped fetch service. | T7 |
| E7 | When the CLI stops or resumes, expose final output separately from activity and never replay effects. | T8 |

## Trusted host versus replaceable worker

- Use the published `copilot-sdk` **2.0.15** with `default-features = false`, `local-runtime`, explicit
  `RuntimeConnection::InProcess` and verified runtime **1.0.128**. The app supplies the matching runtime pack.
  Load it inside a supervised, immutable Rust provider process. A runtime panic must not take down the scheduler.
  Reuse a client only within one account/policy generation; discard sessions per step. Bound clients by active slots.
- Use `ClientMode::Empty`, replace the system message, declare only `custom:bash` with no handler, constrain the
  tool round to one, disable discovery, hooks, skills, extra agents, continuations, persistent memory and infinite
  sessions. Deny unexpected permission requests. Keep policy retrieval enabled in production. Check managed
  settings before inference, on change and before handing back calls. Unknown or unenforceable means stop.
- Subscribe before sending; import ordered user/assistant/tool events, preserve call IDs and inline images, then
  `send_messages` with an empty batch. Aggregate chunks, deduplicate IDs, expose usage, distinguish incomplete
  from final, and handle `max_tool_turns` only after a complete handoff. Abort and delete temporary sessions
  on every path. Quarantine a failed shutdown until the owned host is reaped, then reconcile interrupted steps.
- All tests use disposable homes, local fixtures and no service credentials. Limit an offline provider override
  to the test binary. Pin the SDK/runtime as a pair. Prove a public sign-in path, not the Python adapter's private
  device methods. Prefer supported runtime device authorization; if unavailable use Otto's registered GitHub
  device app via documented SDK user authentication. No embedded secret. Keep credentials in a supported
  protected store or memory only; absence of secure persistence means sign-in again, not a plaintext fallback.
  Model discovery and `auto` honor entitlement and effort. A sign-out invalidates the affected host generation.
- The supervisor supplies a read/write **copy** of `transcript.json` inside the attempt. Validate structure,
  image limits and call pairing, append only the unsaved current tail, retain the last accepted version and
  preserve a separate immutable execution journal. A history edit cannot create a new execution or alter a charge.
  Keep actual usage separate from estimates. Do not promise the SDK never summarizes long histories internally.
- The worker talks through a bounded, versioned private channel. Request only a step for its own attempt, a
  constrained resource fetch or a result submission. The supervisor never accepts host paths or host shell
  requests from a worker. Commands execute only inside its space. Stop revokes the channel and reaps descendants.

## Environment and limits

Linux x86-64 and Ubuntu on WSL2. Require user namespaces, a non-root identity, cgroup v2 memory and PID
enforcement, an approved pinned image and safe scratch capacity. Verify limits from **inside** a real space.
CPU quota is optional and rejected when requested but unavailable. No fallback to a local shell or rootful engine.

Use isolated non-root users, read-only root, private temp/home, no new privileges, dropped capabilities, no host
or runtime sockets, no inherited credentials, and no direct networking. A bounded request through the existing
channel powers an `otto fetch` helper available via Bash. Permit HTTPS reads at configured origins/path prefixes,
validate every destination and redirect, enforce byte/request limits, reject private addresses and credentials.
No generic tunnel, ambient proxy, write methods or implicit dependency downloads. Approved endpoints still see
requests; display that trade-off. Authenticated external actions belong to the operator, not the worker.

Operational stress dominates: missing runtime, suspended WSL, host crash and cancellation. Prefer pausing an
ambiguous step over automatic retries. See `../rugged/otto.md`; holdouts `native-turn` and `space-boundaries`.
The existing direct providers, BYOK gateways and other Freehand clients are not release dependencies.
