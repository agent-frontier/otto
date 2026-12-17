# Otto vocabulary

| Term | Meaning |
|---|---|
| Project | A goal, selected inputs, deliverables, proof and resource policy. A repository is optional. |
| Work item | A durable objective with prerequisites and acceptance criteria. A bead in Beads mode. |
| Run | One operator-authorized execution of a frozen project and plan revision. |
| Wiggum loop | Repeated fresh-context attempts with durable progress; the Ralph pattern in Otto terminology. |
| Attempt | One claim generation, fresh conversation, workspace and execution space for one work item. |
| Step | One Otto request for a model response, not a guarantee about internal provider inference calls. |
| Lane | One independently running slot, not a persistent agent identity or a Git branch. |
| Space | A rootless OCI execution environment, not the `jj` workspace or the WSL distribution. |
| Inner loop | Replaceable Rust code deciding context and how to use Bash in a space. |
| Supervisor | Non-replaceable-by-workers Rust service managing runs and enforcing operator decisions. |
| Variant | Versioned project-local candidate for the inner loop, distinct from a solution change. |
| Gate | Independent check against a frozen deliverable. A worker saying it is finished is not a gate. |
| Project memory | A contextual fact or lesson retained for one project. |
| Hive | The user's local, cross-project store of anonymized, evidence-backed advice, not a public feed. |
| `bd` | The real Go Beads CLI. `br` is a different project and is not included. |
