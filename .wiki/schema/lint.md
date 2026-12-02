# Wiki lint rules

Part of the wiki schema; the core is `../AGENTS.md`.

llmwiki's rules, enforced in CI by `tests/test_wiki.py` with no extension
needed:

- **broken-links** (error): a link to a `.md` page that does not exist in
  `wiki/`. `index.md` and `log.md` are not pages: a page names them in
  backticks, never links them
- **orphan-pages** (error here): a page with no inbound links that is not in
  the index
- **index-completeness** (error here): a page missing from `wiki/index.md`
- **stale-entries** (error): an index entry pointing to a deleted page
- **frontmatter-validation** (error here): the required fields of
  `pages.md`

And this project's additions:

- **source-exists**: every `source_path` resolves to a tracked file.
- **diagnosis-ingested**: every committed diagnosis has its source page.
- **repo-paths-exist**: a backticked repository path (`src/...`, `doc/...`,
  `tests/...`, ...) names a file or directory that exists.

`python3 .wiki/tools/check.py --staged` (the pre-commit hook) warns when a
staged change leaves a page that names it behind. In VS Code with the llmwiki
extension, `@wiki /lint` runs the first five; through the MCP server,
`wiki_lint` does.
