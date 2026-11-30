# backlog/: how work is written down

Portable: copy backlog/ (plus the recurring skills you want from `.agents/skills/`) to another
project and run `backlog/tools/stubs.py` (*Porting*). Tool: [Backlog.md](https://github.com/MrLesk/Backlog.md)
(`backlog` CLI, config `config.yml`). Project specifics come from the root AGENTS.md
(*Host contract*).

## Layout
- `tasks/t-### - <Title>.md`: one file per open task. Plan, steps and status log in its body.
- `archive/tasks/`: finished tasks; their ids stay reserved.
- `drafts/`: the maintainer's incoming items (`DRAFT-n`).
- `milestones/`: the sections: Next, Decision, Blocker, Release, Future, Recurrent.
- `docs/`: reusable prompts and multi-file plans (id frontmatter, `doc-###`); a doc a skill
  names by path (`review-code.md`, `review-docs.md`) keeps that filename.
- `SUMMARY.md`: GENERATED index (`tools/summary.py`); never edit it.
- `tools/check.py`: the validator, part of the gate. `tools/derive.py`: sets the derived
  fields. `tools/next.py`: what to start next.

## Tasks
- Metadata only through the CLI: `backlog task create|edit|archive`. Ids are minted under a
  lock; never pick a number by hand.
- Body: edit freely, keep the `<!-- SECTION:… -->` markers. Description first line: one
  sentence, what is to be done (it is the index's *What*).
- Title = the brief, 1–4 words. Refer to a task as `T-### (brief)` everywhere: commits,
  docs, code, chat. Never link a task file by path (it follows the title).
- Fields:
  - `status`: Blocked | Ready → WIP → Built (in the repo, awaiting live verification) → Done.
    Blocked/Ready are derived (`tools/derive.py`): Blocked = an open task dependency, a
    `requires:` need, or milestone Blocker/Decision. The board's columns show it.
  - `milestone`: the section; Next is in priority order (`ordinal`).
  - `labels`: exactly one topic label (`topic_labels` in `config.yml`) first, then exactly
    one actor label (`actor_labels`), then any cross-cutting label (the rest of `labels`).
  - Actor = who can do the work once unblocked, in `actor_labels` order: an agent alone
    (repo only), an agent with access to the live system, a person (hands, hardware, an
    account). Ready + an agent actor = an agent can start now.
  - Label order: topic, actor, cross-cutting; the board shows the first two.
  - `dependencies`: tasks only; `requires:` free-text needs (person, hardware, event).
- Claim before working: read `assignee`; if empty, `backlog task edit <id> -s WIP -a @<session>`.
- Status log in Implementation Notes (`--append-notes`), newest last, after every subtask:
  done, running (command + log path), next step, resume command, uncommitted files.
- Lookups: `backlog task list --plain [-m <milestone>] [-l <label>]`,
  `backlog task <id> --plain`, `backlog search <text> --plain`. Never load SUMMARY.md to find
  one task.
- Before a new task or plan: search for its area; fold related tasks in or say why not.
- Done: what survives goes where it is read (how it works → docs; a runnable check →
  tests; an untested path → a new task), then `backlog task archive <id>`. A dependency on an
  archived task is removed in the same commit.
- `ONE-SHOT(T-###)` marks code correct only while that task is open.
- Super tasks, two kinds:
  - Epic (one piece of work in parts): a parent task; each part sets `parent_task_id:
    T-###` (keeps its id; new parts: `backlog task create -p T-###`). Order between parts:
    dependencies. The board shows the parent's progress; archive it after its last part.
  - Event (happens once, work rides on it: a rebuild, a migration, an image bump): an event
    task; what must go in first is its dependency, what can only happen at or after it
    depends on it. Archive the event when it happened; derive.py then makes its dependents
    Ready.
- Recurring work: the procedure is a skill (portable); the task in milestone Recurrent holds
  only this project's trigger: `due_date` (time) or `requires:` (event), plus the skill's
  name. A run appends a status-log note and moves `due_date` on; the task stays open.
- After creating a task or changing a dependency, `requires:` or milestone:
  `python3 backlog/tools/derive.py` (status Blocked/Ready, label order).
- What to start: `python3 backlog/tools/next.py [--actor <actor label>] [--all]`;
  SUMMARY.md shows per task how many open tasks it waits on and unblocks (whole chain).
- Board: `backlog browser` (web), `backlog board` (terminal), the VS Code extension.

## Skills and tools
Skills: the backlog's own in `backlog/skills/<name>/SKILL.md` (agents find them through stubs
in `.agents/skills/` and `.claude/skills/`, written by `tools/stubs.py`); the recurring ones in
`.agents/skills/<name>/SKILL.md`.
- `backlog-housekeeping`: take in drafts (with the maintainer), close done/decided tasks,
  report due recurring runs, reorder Next; audit mode for the recurring backlog audit.
- `close-session`: status logs, knowledge where it is read, housekeeping, gate, commit, report.
- Recurring (each has a Recurrent task holding its trigger): `review-code`, `doc-round`,
  `memory-sweep`, `tool-updates`, `wiki-cleanup`.

Tools (`backlog/tools/`, run from the repo root):
- `next.py [--actor …] [--all]`: what to start next.
- `derive.py`: status Blocked/Ready and label order, after any change to dependencies,
  `requires:`, milestone, or a new task.
- `summary.py [--staged]`: renders SUMMARY.md (precommit does it for commits).
- `check.py [--staged]`: the validator (gate and precommit).
- `stubs.py`: the discovery stubs of `backlog/skills/`.
- CLI and board: `backlog task …`, `backlog browser`, `backlog board`, the VS Code extension.

## Drafts (incoming)
- Only the maintainer creates drafts. An agent's note to a later session is a task or a
  status-log entry.
- Taken in only when the maintainer asks (skill backlog-housekeeping), with them:
  `backlog draft promote <id>`. Otherwise left standing and listed in the report.

## Committing
- Stage your task files; precommit renders SUMMARY.md from the staged tasks
  (`tools/summary.py --staged`) and runs `tools/check.py --staged`.
- `python3 backlog/tools/summary.py` re-renders the worktree copy for reading.

## Host contract
The project's root AGENTS.md names: the gate, the commit procedure, where knowledge goes
(docs, tests), and the issue tracker.

## Porting
1. Copy backlog/ without tasks/, archive/, drafts/, SUMMARY.md; run
   `python3 backlog/tools/stubs.py` (writes the skill stubs agents discover).
2. `backlog init` (no agent instructions, `auto_commit: false`, `remote_operations: false`,
   `check_active_branches: false`, `task_prefix: "T"`, `zero_padded_ids: 3`); set
   `statuses`, `labels` and the custom `topic_labels` (the topic subset); add the six
   milestones.
3. For each recurring skill copied (review-code, doc-round, memory-sweep, tool-updates,
   wiki-cleanup), create its Recurrent task with a `due_date`; add a backlog audit task.
4. Wire `tools/check.py` into the gate and `summary.py --staged` + `check.py --staged` into
   precommit; add the host-contract lines to the root AGENTS.md.
