# AGENTS.md

## Wiki Schema

The schema of the Sungrow Modbus wiki: llmwiki's starter schema
(`@llmwiki/core` 0.1.2) with this project's rules added. The root `AGENTS.md`
outranks it. This file is the core, read at every session start; the detail
is in `schema/`, read before the work it covers:

- `schema/pages.md`: page types, directories, frontmatter, naming, links.
  Before writing or renaming a page.
- `schema/ingest.md`: what is a source, and the ingest workflow. Before
  bringing a diagnosis, a test run or a document in.
- `schema/lint.md`: the lint rules and what enforces them.

Every page here was paid for by somebody's installation. Reusing one names the
project and links the page, so the next reader can see which firmware the
finding holds on: `../doc/attribution.md`.

### Writing Rules

- **Every claim cites its evidence**: a source page link, or a repository
  path in backticks. A claim with no evidence is a query.
- **Raw sources are immutable**: `device-diagnosis/results/` and `raw/`.
- **Pages state what is true now.** `log.md` is the only history.
- **Register numbers, not protocol addresses**, unless the text says
  "protocol".
- **Devices by stand-in** (`anon-86493117545`), never by a real serial. No
  addresses, not even the last two octets, but those of the installations
  mkaiser, gerd, fwitten and bar12, which the maintainer cleared.
- **Generated files are linked, never copied.**
- **Repository files in backticks, never by link**: llmwiki's lint reads any
  `.md` link as a wiki page.

Seed: llmwiki template v1.1.0
