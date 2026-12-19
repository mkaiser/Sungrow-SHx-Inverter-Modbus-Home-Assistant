# backlog/: how work is written down

Part of copier-agent-workflow (using backlog/ without it: its README). Tool: [Backlog.md](https://github.com/MrLesk/Backlog.md)
(`backlog` CLI, config `config.yml`). Project specifics come from the root AGENTS.md
(*Host contract*).

## Layout
- `tasks/t-### - <Title>.md`: one file per open task. Plan, steps and status log in its body.
- `archive/tasks/`: finished tasks; their ids stay reserved.
- `drafts/`: the maintainer's incoming items (`DRAFT-n`).
- `milestones/`: the sections: Next, Decision, Release, Future, Recurring.
- `docs/`: reusable prompts and multi-file plans (id frontmatter, `doc-###`).
- `recurring/`: the project data of the recurring skills, under the names the skills use
  (`review-code.md`, `review-docs.md`: units, checklist, *Last executed*).
- `SUMMARY.md`: GENERATED index (`tools/summary.py`); never edit it. It opens with *Start
  now*: the Ready agent tasks and the maintainer's queue (Decision, Go, Hands, a person's
  tasks), by priority.
- `tools/`: the validator and helpers (*Skills and tools*).

## Tasks
- Metadata only through the CLI: `backlog task create|edit|archive`. Ids are minted under a
  lock; never pick a number by hand. Two fields the CLI cannot set go into the frontmatter by
  hand: `requires:` and a part's `parent_task_id:` (*Super tasks*).
- Where the CLI does not run (check.py says so: a glibc binary on musl), edit the frontmatter
  by hand and run `derive.py` and `check.py` after it; a new task takes the next id after the
  highest in `tasks/` and `archive/tasks/`, created by one session at a time (check.py fails an
  id used twice). Archive: `git mv` the file to `archive/tasks/`.
- Body: edit freely, keep the `<!-- SECTION:… -->` markers. Description first line: one
  sentence, what is to be done (it is the index's *What*).
- Title = the brief, 1–4 words. Refer to a task as `T-### (brief)` everywhere: commits,
  docs, code, chat; after a retitle check.py names the references that carry the old brief.
  Never link a task file by path (it follows the title).
- Fields:
  - `status`: waiting | Ready → WIP → Verify (in the repo, awaiting live verification) → Done.
    A Verify task names the run that proves it: `requires: "event: <the run>"` (`hands:` where
    a person runs it) or a dependency on its event task (*Super tasks*); derive.py leaves the
    status, SUMMARY.md shows the need.
    Waiting and Ready are derived (`tools/derive.py`); a waiting status names what unblocks
    the task, one board column each:
    - Decision: milestone Decision, the maintainer's answer.
    - On-demand: an `on-demand:` need, one that may never come (a leak, a site that wants it).
    - Go: a `go:` need, the maintainer's OK or a time slot; the answer is known.
    - Dependency: an open task in `dependencies`.
    - Upstream-release: an `upstream-release:` need, a release or a dependency bump upstream.
    - Event: an `event:` need, something that happens in the running system.
    - Hands: a `hands:` need, a person, hardware, an account, lab time.
    A task with several takes the first in this order (what may cancel it, then what must
    come first; hands last). Recurring (derived too): the tasks of milestone Recurring, in a
    column of their own.
  - `milestone`: the section, on every task (check.py); Next is in priority order (`ordinal`).
  - `priority`: high | medium | low, on every open task outside Recurring (check.py): value
    and urgency together (a security hole, a task that unblocks others: high). It orders
    SUMMARY.md's *Start now* (what an agent can start, what waits on the maintainer), so set
    it on creation (`--priority`) and change it when the stakes change.
  - `labels`: exactly one topic label (`topic_labels` in `config.yml`) first, then exactly
    one actor label (`actor_labels`), then any cross-cutting label (the rest of `labels`).
  - Actor = who can do the work once unblocked, in `actor_labels` order: an agent alone
    (repo only), an agent with access to the live system, a person (hands, hardware, an
    account). Ready + an agent actor = an agent can start now.
  - Label order: topic, actor, cross-cutting; the board shows the first two.
  - `dependencies`: tasks only. `requires:` the needs outside the backlog, each starting
    with its kind: `go:`, `upstream-release:`, `event:`, `hands:` or `on-demand:` (e.g.
    `"upstream-release: tool >= 1.106"`, `"hands: two free SATA ports"`); check.py fails an
    entry without one. A need several tasks share is an event task (*Super tasks*).
- Claim before working: read `assignee`; if empty, `backlog task edit <id> -s WIP -a @<session>`.
- Status log in Implementation Notes (`--append-notes`), newest last, after every subtask:
  done, running (command + log path), next step, resume command, uncommitted files.
- Lookups: `backlog task list --plain [-m <milestone>] [-l <label>]`,
  `backlog task <id> --plain`, `backlog search <text> --plain`. Lists and searches stop after 50
  entries (last line: `Showing 1-50 of N`): `--max-count 500` for all. Never load SUMMARY.md to find
  one task.
- Before a new task or plan: search for its area; fold related tasks in or say why not.
- Done: what survives goes where it is read (how it works → docs; a runnable check →
  tests; an untested path → a new task), then `backlog task archive <id>`. A dependency on an
  archived task is removed in the same commit.
- `REMOVE-WHEN(T-###)` (or `REMOVE-WHEN(T-### (brief))`, on one line) marks code to remove when that task closes (correct only while it is open);
  check.py fails while the marker outlives the task, and on a form it does not know
  (`remove_when_forms` in config.yml: the project's own, which a project check enforces).
- Super tasks, two kinds:
  - Epic (one piece of work in parts): a parent task; each part sets `parent_task_id:
    T-###` and keeps an id of its own: create a new part without `-p` (that mints a sub-id
    `T-###.01`, which check.py fails), then add `parent_task_id:` to its frontmatter. Order between parts:
    dependencies. The board shows the parent's progress; archive it after its last part.
  - Event (happens once, work rides on it: a rebuild, a migration, an image bump): an event
    task; what must go in first is its dependency, what can only happen at or after it
    depends on it. Archive the event when it happened; derive.py then makes its dependents
    Ready.
- Recurring work: the procedure is a skill (portable); the task in milestone Recurring holds
  only this project's trigger: `due_date` (time) or `requires:` (`event:`), plus the skill's
  name; derive.py gives it the status Recurring and the label `recurring`. It is never
  Ready, WIP or Done: a run claims it by `assignee` only, appends a status-log note and moves
  `due_date` on; the task stays open. Due runs, and the event-triggered ones with their event:
  `next.py`. The skill's project data: `recurring/`.
- After creating a task or changing a dependency, `requires:` or milestone:
  `python3 backlog/tools/derive.py` (derived status, label order).
- What to start: `python3 backlog/tools/next.py [--actor <actor label>] [--all]`;
  SUMMARY.md shows per task how many open tasks it waits on and unblocks (whole chain), and
  in *Waiting* what each waiting task waits on. One waiting status:
  `next.py --waiting <status>` (`hands` to plan lab time, `upstream-release` before a round
  of dependency updates, `decision` for a decision session).

## Skills and tools
Skills: `.agents/skills/<name>/SKILL.md` (the Agent Skills location; Codex and Cursor read
it). Claude Code reads only `.claude/skills/`: `tools/stubs.py` writes an entry there per skill
(stub, or symlink with `claude_skill_links: symlink`), and stubs for the skills of a vendored
layer (`skill_dirs`).

Tools (`backlog/tools/`; each runs in its own copy's root, from any directory):
- `next.py [--actor …] [--all]`: what to start next; `--waiting <status>`: one waiting column.
- `derive.py`: the derived status (waiting, Ready, Recurring) and label order, after any change to dependencies,
  `requires:`, milestone, or a new task.
- `summary.py [--staged]`: renders SUMMARY.md (precommit does it for commits).
- `check.py [--staged]`: the validator (gate and precommit).
- `stubs.py`: the Claude Code entries in `.claude/skills/` and the stubs of `skill_dirs`.
- CLI and board: `backlog task …`, `backlog browser`, `backlog board`, the VS Code extension.
  The CLI writes a marked section (`BACKLOG.MD GUIDELINES`) into the root AGENTS.md, again when
  it is removed; its guide contradicts this file (task bodies, docs, decisions). Between the
  markers, below the version line, keep one line that points here: the CLI leaves it until a
  version of its own rewrites it. Shorten it again then; this file holds. An empty value clears nothing: `--clear-assignees`, not `-a ""`.

## Drafts (incoming)
- Only the maintainer creates drafts. An agent's note to a later session is a task or a
  status-log entry.
- Taken in only when the maintainer asks (skill copier-agent-workflow-backlog-housekeeping),
  with them: `backlog draft promote <id>`. Otherwise left standing and listed in the report.

## Committing
- Stage your task files; precommit (`.githooks/pre-commit` → `.agents/tools/precommit.sh`)
  renders SUMMARY.md from the staged tasks (`tools/summary.py --staged`) and runs
  `tools/check.py --staged`, the wiki check and `.agents/tools/mcp.py --check`.
- A partial commit (`git commit -- <paths>`) lets the hook render into git's temporary index:
  afterwards `git status` shows SUMMARY.md staged with the old content; the next commit through
  the hook fixes it (or `python3 backlog/tools/summary.py --staged`).
- `python3 backlog/tools/summary.py` re-renders the worktree copy for reading.
- Nested copies (`nested_copies` in `config.yml`, e.g. a board revision with a backlog of its
  own): precommit and `tools/check.py` run their checks too; their tasks stay in their backlog.

## Host contract
The project's root AGENTS.md names the gate and the issue tracker, and where its knowledge goes
beyond AGENTS.workflow.md (*Docs*); commits follow AGENTS.workflow.md (*Git*).
