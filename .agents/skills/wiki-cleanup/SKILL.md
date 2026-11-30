---
name: wiki-cleanup
description: Clean up the LLM wiki (.wiki/): lint, orphans, broken links, pages about removed things, claims contradicting the docs or code, stale summaries. Use for the recurring wiki cleanup or when the wiki feels out of date.
---

# Wiki cleanup

Schema and upkeep rules: `.wiki/AGENTS.md`. The docs and code are the source of truth.

1. `wiki_lint`; `wiki_fix` with `dryRun` first (llmwiki v1.1.0 or later; on an older pin, fix
   what `wiki_lint` reports by hand). Deleting pages only with the maintainer's OK.
2. Pages about removed things: `python3 .wiki/tools/check.py` lists pages naming removed
   paths; a page whose subject is gone is deleted (with OK) or rewritten.
3. Stale summaries: a doc changed after its summary's `ingested:` date → edit the summary by
   hand (never re-ingest an existing summary).
4. Contradictions: a page claim that the doc or code no longer supports → fix the page.
5. Missing links between pages that name each other's subject → `wiki_add_crosslinks`.
6. One commit with a `log.md` entry; the recurring task's status-log note and next `due_date`.
7. Report: pages fixed, deleted (with OK), still open.
