---
id: T-062
title: llmwiki upstream check
status: Recurring
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-02T16:47:59Z'
due_date: '2027-01-13'
labels:
  - tooling
  - agent
  - upstream
  - recurring
milestone: m-5
dependencies: []
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Move the wiki to llmwiki's newest release when there is one, checked every 6 weeks.

llmwiki is not pinned: `scripts/dev/setup.sh` installs the newest release.
The wiki follows **v1.1.0** (`@llmwiki/core` 0.1.2), named in the `Seed:` line
of `.wiki/AGENTS.md`. When a newer release is out, compare it with that one
for changes to the index, log or frontmatter format (`packages/core/src/init.ts`,
`lint.ts`, `index-ops.ts`, `log.ts`) and to its lint rules. If something
changed, update `tests/test_wiki.py`, `.wiki/AGENTS.md` and `.wiki/schema/`
together; then move the `Seed:` line, log the move in `.wiki/wiki/log.md`, and
move the due date six weeks on.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30: moved to v1.1.0 (formats and lint rules unchanged from v1.0.1, @llmwiki/core still 0.1.2; wiki_fix and wiki_delete_page new). setup.sh now builds the newest release; the Seed line and log.md say v1.1.0. Next: the next release, checked on the due date.

2026-12-02 17:45 CET: checked during T-130 (Method and tool updates): v1.1.0 is still the newest release and installed; the Seed line matches. wiki_lint clean after 1beb31e. Next: the next release, checked on the due date.
<!-- SECTION:NOTES:END -->
