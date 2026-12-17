# Native architecture

**Under design.** Today's desktop opens the same Python service as `otto web`.
The planned Windows app keeps the familiar workbench but replaces that launch chain.

```text
Windows Tauri window ── WSL2 ──┐
Linux command line ────────────┴─ Rust supervisor
                                  ├─ Copilot SDK host
                                  ├─ Work graph and run history
                                  ├─ Private revisions and isolated workers
                                  └─ Checks and project lessons
```

**Why Linux?** Bash, `jj` and rootless Podman can work on one filesystem. Closing the window shouldn't lose
a run. A stopped WSL distribution still interrupts it, so recovery must check what completed before retrying.

**Why the Rust SDK?** The official Copilot runtime can handle inference without taking over the task.
The first test is whether Otto can send edited history, receive exactly the declared tool request and run
that tool itself. If it can't, adding a second autonomous loop would change what the agent sees.

**Why bundle Go too?** Beads already handles dependencies, claims, history and synchronization. We plan
to package its actual CLI and Dolt rather than promise compatibility with a different tracker.
Rust will own the work process. Each project will have one source of truth for its work, not two live copies.

**What should a download include?** The app, Linux engine, SDK assets, Beads, Dolt, `jj` and worker images.
The OS still needs WebView2, WSL2 and a working rootless container environment on Windows. A missing prerequisite
should stop a run rather than silently execute on the host.

[Wiggum loops](wiggum.md) · [Learning and privacy](learning.md) · [Current build](build.md)
