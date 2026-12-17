# Reporting a security concern

**Do not post details in a public issue or pull request.** Otto is maintained separately from its upstream.
The fork does not yet have a confirmed private reporting channel. If this repository's
[Security tab](https://github.com/agent-frontier/otto/security) offers **Report a vulnerability**,
use that private form. If it isn't available,
withhold the details until the maintainers provide a confidential channel. Never include credentials
or session files.

## Current security model

Otto has no sandbox: the model's commands run with the permissions of the person who started it, and nothing
asks before one runs (see the [security model](docs/security.md)). The following are by design and out of
scope:

- anything a command the model runs does, including reading, changing or sending any file the account can reach;
- the model being steered by hostile content (prompt injection) into running such a command;
- what an MCP server or hook the person configured does.

In scope, for example:

- Otto itself running code from a folder before the model runs a command there, such as a command named in a
  repository's `.git/config`, or a hook, setting or MCP server taken from a repository;
- `AGENTS.md`, `CLAUDE.md` or project skills from a folder the person has not trusted reaching the model;
- a request to `otto web` answered without the token, or from another origin or host;
- credentials or tokens written to a log, transcript, trace or export by Otto itself;
- a flaw in the sign-in flow.
