# Wiki pages: types, directories, frontmatter, naming, links

Part of the wiki schema; the core and its writing rules are `../AGENTS.md`.

## Page Types

- **entity**: something that exists and can be measured. A device family
  (`device-sh-rt`), a register (`register-13074`), a firmware
  (`firmware-sapphire-h-b001-v000-p023`), or an installation under its
  owner's handle (`installation-fwitten`).
- **concept**: something the measurements taught, which code and tests
  depend on (`contention`, `capability-test`, `legacy-id-adoption`).
- **source**: one raw source, summarized, with its facts in a table.
- **summary**: not used here. A source page already is the summary.
- **query**: an **open question**, or a saved answer to one. A claim with no
  source belongs here until a measurement answers it, with `results_count: 0`.

## Directory Structure

- `raw/`: raw documents with no other home in the repository.
- `schema/`: this schema's detail, beside the core `AGENTS.md`.
- `wiki/`: processed wiki pages.
  - `wiki/entities/`: entity pages
  - `wiki/concepts/`: concept pages
  - `wiki/sources/`: source pages
  - `wiki/queries/`: query pages
  - `wiki/index.md`: master index
  - `wiki/log.md`: change log

## Frontmatter Schema

**Required fields:**
- `type`: entity, concept, source, summary or query
- `title`: page title
- `tags`: array of tag strings
- `created`: creation date (YYYY-MM-DD)

**Required on source pages:** `source_path`, and `ingested`.
**Required on query pages:** `query`, and `results_count`.

```yaml
type: entity | concept | source | summary | query
title: string
tags: string[]
created: YYYY-MM-DD
updated: YYYY-MM-DD       # optional
source_path: string       # source pages only, relative to .wiki/
ingested: YYYY-MM-DD      # source pages only
query: string             # query pages only
results_count: number     # query pages only
```

No other keys. Anything more goes in the page body, so llmwiki's own tools
keep reading the pages.

## Naming Conventions

- Filenames are lowercased, extensions are stripped, non-alphanumeric
  characters become hyphens, and leading and trailing hyphens are removed.
- Source pages: `sources/{slug}-summary.md`, where the slug is the source's
  filename. That is the name llmwiki's ingest would give it, so its
  duplicate detection works.
- Entity pages: `entities/{device|register|firmware|installation}-{slug}.md`.
- Concept pages: `concepts/{slug}.md`, named for the claim where possible
  (`failed-read-is-not-refusal`).
- Installations go by the handle in the diagnosis's `user_inputs.reporter`.
  An owner who published as `anonymous` stays anonymous: never connect a
  stand-in serial to a name the document does not carry.

## Cross-Referencing Guidelines

- Link wiki pages with standard Markdown links: `[Title](relative/path.md)`,
  relative to the current file.
- **Refer to repository files in backticks, never by link.** llmwiki's lint
  treats any `.md` link as a wiki page, so a link to `doc/architecture.md`
  would be a broken link. The repo-paths-exist rule checks backticked paths
  instead (`src/sungrow_modbus/hybrid_inverter/layout.py`,
  `tests/test_export_scale.py`).
- External URLs (http/https) are ignored by lint.
