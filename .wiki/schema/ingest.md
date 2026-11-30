# Wiki ingest: sources and the workflow

Part of the wiki schema; the core and its writing rules are `../AGENTS.md`.

## Sources

**Data the tooling writes and reads stays where it is**; everything else the
wiki relies on is a frozen copy in `raw/`, so the wiki does not depend on a
human document staying as it was:

| Source | Where | Written by |
| --- | --- | --- |
| inverter diagnoses | `device-diagnosis/results/inverter/*.json` | `sungrow_diagnosis.py --save`, a contributor's upload |
| wallbox documents | `device-diagnosis/results/wallbox/*.json` | the same |
| register documents, issue findings, portal readings | `raw/*.md` | copied in at ingest; `doc/` keeps the living copy |

A source page's `source_path` is relative to `.wiki/`, as llmwiki's ingest
writes it, for example `../device-diagnosis/results/inverter/<file>.json`.

**Never a source:** a diagnosis transcript (`sungrow-scan-*.log`), a snapshot,
or any gitignored file. These carry real serials and addresses.

Raw sources are read and cited, never rewritten. The `doc/` pages are for
people and are edited like any document, which is why the wiki cites its own
frozen copy in `raw/` rather than the page itself. The generated files are
linked, never copied: `doc/compatibility.md`, `doc/firmware_support.md`,
`doc/entity_names.md` and the generated `*_descriptions.py`.

## Ingest Workflow

Ingest is part of the change that brings the source in, the way a generated
file is regenerated in the commit that changes its input.

1. Write `sources/{slug}-summary.md`: frontmatter, the facts table, what did
   not answer, any `export_scale` and `capability_test` block. A schema-3
   block is several runs: **one** summary, its runs listed by situation
   (`read_at` and `conditions`), not one source per run.
2. Update every entity and concept page that the source touches: its
   installation, model, firmware, and any register it measures. **Where it
   contradicts a page, say so on the page**, and decide which is right from
   the evidence rather than from recency. When a measurement overturns a
   page, rewrite the page and log the ingest.
3. Answer or narrow any query it bears on.
4. Add the index entries: `- [Title](path) — summary #tag #tag`.
5. Append to `log.md`: `## [YYYY-MM-DD] ingested | <subject>`.
