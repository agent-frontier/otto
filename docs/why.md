# Why Otto?

The first solution is rarely the last. A long conversation can fill up with false starts. Starting a new one
clears the noise, but it can also lose the one observation that mattered.

Otto starts with a simple idea from [Microsoft FreeHand](https://github.com/microsoft/FreeHand): give the model
one Bash tool, an editable conversation and a meter. If it needs a parser, it can write one. If a long command
dump has served its purpose, it can shorten the history. You don't have to predict the right tool in advance.

## What we want to change

Suppose you ask for a report from two exports:

| File | Orders | Total |
|---|---|---|
| Morning | A17: $22, B18: $12 | $34 |
| Evening | B18: $12, C19: $6 | $18 |

Adding the columns gives $52. Counting each order once gives **$40**.

In the proposed workflow you would provide the exports and the rule: one row per order ID. A separate check
would catch the duplicate. A fresh attempt could take a different approach without losing the first report.
You could compare the outputs and see why one passed.

That's why we're building [Wiggum loops](wiggum.md). We want another attempt to inherit evidence, not a
prescribed solution. And we want [lessons](learning.md) to help later projects without copying their data.

## What's real today

The Python CLI, browser and Electron workbench run from source. The model can already use Bash and edit
its context. Automatic parallel trials, built-in worker isolation and harness promotion are design goals,
not guarantees of this build. Upstream benchmark scores are not Otto measurements.

[Start here](start.md) · [Native architecture](architecture.md)
