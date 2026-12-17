# Wiggum loops

**Under design.** A Wiggum loop is Otto's name for the Ralph pattern: try one task in a fresh conversation,
check the result, record the evidence, then start the next attempt. The model chooses the method.

## What counts as a project?

A repository, a batch of documents or a folder of spreadsheets can all be projects. Specify the inputs,
what you want back and how to judge it. If only a person can decide whether a result is good, the task waits
for that decision. A model saying “done” isn't proof.

## What happens in a run?

1. You start `/wgm` to describe the work. Planning stops at a reviewable plan. Execution is a separate action.
2. A worker claims an eligible task. Independent tasks can run together. The initial defaults are two active
   lanes and three attempts per task, within a budget you set for the run.
3. Each attempt gets a private `jj` workspace. A rootless Podman container separates the worker from your
   home and other agents. Only approved destinations are eligible for outbound reads.
4. Independent checks run on the proposed result and again on the combined revision. A conflict, repeated
   failure or unclear cost pauses work. You decide what to export.

`jj` separates changes. It doesn't restrict processes. Podman provides that second boundary. Neither makes
arbitrary output safe to run on your machine.

## What survives?

The task, its dependencies, the accepted revision, failed checks and useful discoveries. The next worker
can read that evidence without inheriting another agent's entire conversation.

[Worked example](why.md) · [Learning](learning.md) · [Safety today](security.md)
