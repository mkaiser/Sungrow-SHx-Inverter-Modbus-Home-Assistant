---
name: release
description: Release a new version of the integration and library (PyPI, GitHub release). Use when the maintainer asks to release.
---

# Release

`doc/maintainer_setup.md`, section 1, is the procedure; this is the checklist.
**Every push needs the maintainer's yes for that push**, and a release is one.

1. `pip install -U -r requirements_dev.txt` first: CI gets the newest Home
   Assistant (`doc/development.md`, *Pitfalls*). Then `make check` green, with `$?`
   read directly, not through a pipe; then
   `make hassfest` (after `make refs` once), with no `Invalid integrations`.
   `make check` does not run hassfest, and `release.yml` does: a finding
   there stops the release after the tag is pushed.
2. `make version VERSION=X.Y.Z`, then `make build`: it builds this version's
   wheel and runs `scripts/release/check_pinned_library.py --wheel` on it by
   name (`dist/` keeps older wheels, so a glob there is not one path).
3. Commit `Release X.Y.Z: ...` naming any issue it fixes; `git tag -a vX.Y.Z`
   with a release note for users (the tag message is published as is). Where
   `git diff <previous tag> -- doc/entity_ids.md` changes a row, the note lists
   each under *Renamed entities*, old and new, and says that an existing
   install keeps its ids: only a fresh one gets the new. InfluxDB and Grafana
   users read it there. Every note ends with the line *"Power and energy flow
   cards by flixlix (MIT): power-flow-card-plus vX, energy-flow-card-plus vY."*,
   the versions from `scripts/release/fetch_cards.py`; a release that moves a
   card says so in a bullet of its own, with what changed upstream.
4. With leave: `git push --follow-tags origin main`.
5. `gh run watch <release.yml run> --exit-status`, then `make pin-check`.
6. `Fixes #n` in a commit on `main` closes the issue at the push: answer it,
   with the maintainer's leave for the text.
