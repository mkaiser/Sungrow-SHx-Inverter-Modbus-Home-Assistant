# Agent workflow rules

Portable, copied verbatim between projects by copier-agent-workflow (version:
`.copier-answers.yml`), like backlog/AGENTS.md, backlog/tools/, .agents/tools/, .wiki/tools/
and the copier-agent-workflow-* skills. Never edited in a project (copier update would undo
it): tell the maintainer the change you propose; the skill copier-agent-workflow-upload
carries it into the template, copier-agent-workflow-update brings it back. The project's AGENTS.md outranks this file.

## Style
- Terse; no filler. Say so when the maintainer is wrong. Tools first, results, stop.
- Before a long command: the time and the expected wait; then a timestamp ≥ every 5 min.
- Open an instruction file (any `AGENTS.md`) with the file-read tool, never a shell `cat`:
  Claude Code attaches a folder's AGENTS.md on the first read there unless that read was the
  file itself; a shell read is invisible to it, so the file arrives twice.

## Code
- Open source for what the project adds (libraries, tools); a proprietary toolchain the
  project is built with is AGENTS.md's call. No backwards compatibility in the code: delete unused or duplicate code;
  ask if unsure. What users already have (data, settings, ids) is the project's call (AGENTS.md).
- Ask a service, not its config file (`getent hosts x`, not a regex over /etc/hosts).
- Enumerate a set at runtime from the store that makes an entry real, never a hand-kept
  literal; a source with a known failure gets a second one failing the other way.
- Code correct only for a while carries `REMOVE-WHEN(<the event that ends it>)` (forms:
  backlog/AGENTS.md, AGENTS.md; `backlog/tools/check.py` fails one that outlived its task or
  that no form names; a fix outside the repo: `REMOVE-WHEN(<what ends it>, <owner>/<repo>#<n>)`, watched
  by the file's owner); a comment or task is no removal mechanism.

## Git
- No `Co-Authored-By:` lines (`attribution` in `.claude/settings.json`). Push only when asked.
- Commit each finished item with only its files; the message carries the why.
- Shared worktree: commit with `python3 .agents/tools/commit.py -m "<message>" -- <paths>`
  (`-F <file>` for a long message), never `-a`, a plain `git commit` or a hand-built temp
  index. It waits for the repository's commit lock, so parallel sessions commit in turn instead
  of racing; then builds a temp index from HEAD holding only `<paths>`, commits through the
  hooks, resets `<paths>` in the shared index and shows the commit. While it waits, it prints
  the lock's holder.
- A file with another session's uncommitted edits: commit HEAD's copy plus your edit
  (`git show HEAD:f > t`, edit t and f) with `--blob f t`; an append-only file several sessions
  write (a log): `--append <path> "<line>"` (onto HEAD's copy; the worktree's after the commit).
- A failed hook commits nothing (commit.py exits 1 with its output): fix what it names and run
  it again; a commit made outside the lock that moved HEAD meanwhile is retried by commit.py.
  Never commit around the hook (`commit-tree`, `update-ref`, `--no-verify`): the content that
  lands is unchecked, and the shared index keeps the old blobs a later commit would revert to.
  The agent guard (`.agents/tools/guard.py`, rules in `.agents/guards/`) blocks these commands;
  an editor's commit button that skips hooks (VS Code's Agents window) is no way to commit
  either. The pre-push hook checks each pushed tip.
- A guard blocked a call: do what its reason says; never work around a guard.
- Before a push: `git log --oneline @{u}..HEAD`; others' commits wait for them.
- Shared files: re-read right before editing, targeted edits only; others' changes stay out
  of your commit and are named in the report.
- Gate (AGENTS.md) before committing; read its exit code.

## Docs
- Where knowledge goes: design, how-to, a code decision → the docs folder (`docs_dir`); what
  agents find out (traps, measured behaviour, cited external facts) → a `.wiki/` page; a rule →
  AGENTS.md; a procedure → a skill (`.agents/skills/<name>/SKILL.md`: read the matching one
  before acting); history → git. AGENTS.md adds only the project's own kinds.
- Current state only: no history, dates or phase numbers (a credential's last-rotation date
  and a decision log AGENTS.md names excepted); no versions (name the pinning file) unless the version is the constraint.
- Roles or labels, never replaceable hosts. Every doc has a reader.
- Act, don't note: fix comments contradicting the code, delete ones about removed things.
- Generated files are never hand-edited.

## LLM wiki
- `.wiki/` is the agents' knowledge store: findings (traps, measured behaviour, answers),
  linked to the docs and the code (schema: `.wiki/AGENTS.md`). Docs are for people; one
  fact, one place. Query it first.
- Through llmwiki's MCP server (its instructions carry `.wiki/AGENTS.md`; without the
  server, read the files); `wiki_lint` before committing a wiki change.
- A wiki of a layer vendored into the repo (a shared subtree or submodule, its own `.wiki/`) is
  read through its own MCP server, or as files where AGENTS.md says so (each server sends its
  instructions in every session); findings for it go to its repository. AGENTS.md names such
  wikis and which kind of finding goes where.
- After a doc OR code change, update the `.wiki/` pages that cover it (summary, entity,
  concept) in the same commit; precommit warns when a named file changes without them.

## Debugging and verifying
- Search the docs and the wiki for a symptom before debugging it.
- Only the unattended path verifies a fix. Report verified vs worked around; unproven
  leftovers become tasks.
- Auto-memory is an inbox: move each entry where *Where knowledge goes* (Docs) sends it.

## Tasks
- Write a task as `T-### (brief)`: id plus its 1–4 word title, everywhere. Rules:
  backlog/AGENTS.md (open it before working in backlog/).
