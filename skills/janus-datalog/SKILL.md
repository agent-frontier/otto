---
name: janus-datalog
description: Recall earlier Otto sessions (prompts, answers, commands and their exit codes, files changed) and keep project notes by querying them as Datalog facts with janus-datalog. Use when the person asks what was tried before, what failed or what changed, or wants a note kept for later sessions.
---

# Past sessions and notes as Datalog

This needs janus-datalog's `datalog` command. If it is missing, ask the person to run `make janus` in their Otto
checkout; do not install it yourself.

## Recall sessions

```sh
otto sessions export --edn -o /tmp/otto-sessions.edn         # this folder's sessions
otto sessions export --edn --all -o /tmp/otto-sessions.edn   # every folder; or give one session ID
datalog -db /tmp/otto-sessions.edn -query '[:find ...]'
```

Export again to see newer sessions. The file holds prompts and command output: keep it local and delete it when
you are done.

| Entity | Attributes |
| --- | --- |
| session | `:session/id` `:session/cwd` `:session/project` `:session/title` `:session/created` `:session/model` `:session/provider` |
| turn | `:turn/session` (the session) `:turn/n` `:turn/prompt` `:turn/at` `:turn/reply` `:turn/status` `:turn/file` (one per file it changed) |
| command | `:command/turn` (the turn) `:command/text` `:command/exit` `:command/killed` `:command/seconds` `:command/at` `:command/output` |

Prompts and answers are cut at 8,000 characters; `:command/output` keeps the last 2,000. A turn's answer is its
last reply; a turn taken back with a rewind is not there. `:turn/file` is recorded by the browser workbench only.

```clojure
; Commands that failed, with their session
[:find ?id ?cmd ?exit
 :where [?c :command/exit ?exit] [(!= ?exit 0)] [?c :command/text ?cmd]
        [?c :command/turn ?t] [?t :turn/session ?s] [?s :session/id ?id]]

; Prompts, newest first
[:find ?at ?prompt :where [?t :turn/prompt ?prompt] [?t :turn/at ?at] :order-by [[?at :desc]]]

; Commands run in each project under a folder
[:find ?cwd (count ?c)
 :where [?s :session/cwd ?cwd] [(str/starts-with? ?cwd "/home/me/src")]
        [?t :turn/session ?s] [?c :command/turn ?t]]

; Turns that changed a file, and how they ended
[:find ?id ?n ?status
 :where [?t :turn/file "src/app.py"] [?t :turn/n ?n] [?t :turn/status ?status]
        [?t :turn/session ?s] [?s :session/id ?id]]
```

Strings match only exactly or with `str/starts-with?`. To find a word, search the file instead
(`grep -n 'login' /tmp/otto-sessions.edn`), then follow a matching line's entity by passing its identity as input:

```sh
datalog -db /tmp/otto-sessions.edn -in '#identity "…"' \
  -query '[:find ?n ?cmd :in $ ?t :where [?t :turn/n ?n] [?c :command/turn ?t] [?c :command/text ?cmd]]'
```

## Keep notes

Notes live in a database of their own, which keeps them across sessions:

```sh
db="${OTTO_HOME:-$HOME/.otto}/janus/notes.db"
if [ ! -d "$db" ]; then
  mkdir -p "$(dirname "$db")" && : > "$db.edn" && datalog -db "$db" -import "$db.edn" && rm "$db.edn"
fi
printf '%s\n' .add 'note/checks :note/text "Run make check before committing"' \
  'note/checks :note/project "/home/me/src/app"' '' .exit | datalog -db "$db" -i
datalog -db "$db" -query '[:find ?text :where [?n :note/project "/home/me/src/app"] [?n :note/text ?text]]'
```

Each `.add` line is `entity attribute value`: a symbol names the entity (the same symbol, the same entity), the
attribute is a keyword and the value is EDN, such as a quoted string, a number, `true` or `false`. Facts are only
added, never replaced, so record a newer fact instead of editing an old one.
