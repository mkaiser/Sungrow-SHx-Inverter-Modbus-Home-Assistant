---
name: release
description: Release a new version of the integration and library (PyPI, GitHub release). Use when the maintainer asks to release.
---

# Release

`doc/maintainer_setup.md`, section 1, is the procedure; this is the checklist.
**Every push needs the maintainer's yes for that push**, and a release is one.
Before step 1, follow the skill `check-github`: a report that an earlier fix did
not hold belongs in this release or in its note.

Which branch (`doc/maintainer_setup.md`, *Branches*): a patch release and a
minor release are made on `main`, a minor one after merging `dev` into it; a
beta on `dev`. After a patch release, merge `main` into `dev` (in its own
worktree, `dev`'s side of the version files), and ask before pushing `dev`.

1. `pip install -U -r requirements_dev.txt` first: CI gets the newest Home
   Assistant (`doc/development.md`, *Pitfalls*). Then `make check` green, with `$?`
   read directly, not through a pipe; then
   `make hassfest` (after `make refs` once), with no `Invalid integrations`.
   `make check` does not run hassfest, and `release.yml` does: a finding
   there stops the release after the tag is pushed.
2. Pick the number: **a minor release (`X.Y+1.0`) where the release changes what
   the diagnosis asks or how it judges**, a patch otherwise. A minor release starts
   every house's kept diagnosis results again (test runs, the readings' checks,
   the interactive diagnosis's runs; `KEPT_RELEASE` in
   `custom_components/sungrow_modbus/kept_firmware.py`), a patch keeps them, so
   its note says so. Its betas share the minor and keep them among themselves.
   `make version VERSION=X.Y.Z`, then `make build`: it builds this version's
   wheel and runs `scripts/release/check_pinned_library.py --wheel` on it by
   name (`dist/` keeps older wheels, so a glob there is not one path).
3. Commit `Release X.Y.Z: ...` naming any issue it fixes; `git tag -a vX.Y.Z`
   with a release note for users (the tag message is published as is), in
   three parts:
   - *What changes for you*: new, better, fixed, on a very high level, in an
     owner's words, without task numbers or register numbers.
   - *Details*: what each done task changed, grouped by area, each line ending
     in its `T-### (Brief)` and issue `#n`; a beta after the first marks what
     is new in it.
   - *Compatibility*: backwards (ids, history, settings, kept results, controls
     an owner's own test unlocked, the minimum Home Assistant) and forwards
     (what a later version will change); left out where there is nothing to say.

   Where `git diff <previous tag> -- doc/entity_ids.md` changes a row, the note lists
   each under *Renamed entities*, old and new, and says that an existing
   install keeps its ids: only a fresh one gets the new. InfluxDB and Grafana
   users read it there. Every note ends with the line *"Power and energy flow
   cards by flixlix (MIT): power-flow-card-plus vX, energy-flow-card-plus vY."*,
   the versions from `scripts/release/fetch_cards.py`; a release that moves a
   card says so in a bullet of its own, with what changed upstream.
4. With leave: `git push --follow-tags origin main`.
5. The run stops before the upload, at the `pypi` environment's review.
   **Always print the maintainer the run's full link, unasked**, as soon as
   the run is `waiting`, on a line of its own:
   `gh run list -w release.yml -L 1 --json url -q '.[0].url'`. Say with it: in
   a browser (the GitHub app shows no button), the box *Deployment protection
   rules*, *Start all waiting jobs* (tick *pypi* and approve if it asks); the
   run reads *Queued* meanwhile, `gh` says `queued` or `waiting`. Print it again in every status report until
   it is approved. Then `gh run watch <release.yml run> --exit-status`, then
   `make pin-check`.
   A run started by hand starts from the tag:
   `gh workflow run release.yml --ref vX.Y.Z -f tag=vX.Y.Z`.
6. `Fixes #n` in a commit on `main` closes the issue at the push: answer it,
   with the maintainer's leave for the text.

## A beta (`X.Y.ZbN`)

For a change that should reach a few testers first (`doc/maintainer_setup.md`,
section 1, the paragraph on a beta). Steps 1 to 5 as above, with these
differences:

- On `dev` (`release.yml` refuses only a full release off `main`); the
  how and the traps are `doc/maintainer_setup.md`, section 1. On a branch
  other than `main`: `make check` there first, since validate.yml checks only
  `main`. Then `make version VERSION=X.Y.ZbN`, commit `Beta X.Y.ZbN: ...`,
  tag `vX.Y.ZbN` with a note saying it is a pre-release, what to try and,
  off `main`, which branch. On `main` its diagnosis launchers then pin the
  beta: say so to the maintainer before the push.
- With leave: `git push --follow-tags origin <branch>`. Check the GitHub
  release came out as a pre-release: `gh release view vX.Y.ZbN --json
  isPrerelease`.
- A branch's beta: its change goes into the next beta of that version, or
  `main`'s next `bN+1` takes it from the testers again. Merging back, take
  `main`'s side of the version files.
- No announcement and no `Fixes #n`: the issue waits for the full release.
  Draft each tester a short reply (the maintainer posts it) linking
  `doc/installing.md`, *Testing a pre-release*.
- A broken beta is followed by `bN+1`; a number is never reused. The full
  release is made as usual and supersedes it.

