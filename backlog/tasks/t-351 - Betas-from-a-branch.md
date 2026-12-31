---
id: T-351
title: Betas from a branch
status: Done
assignee: []
created_date: '2026-12-30T18:08:59Z'
updated_date: '2026-12-31T07:30:23Z'
field_updated_at:
  status: '2026-12-31T07:30:23.380Z'
  content: '2026-12-31T07:30:23.380Z'
labels:
  - release
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 202000
workflow_history:
  - at: '2026-12-30T18:08:59Z'
    status: Ready
  - at: '2026-12-31T07:22:16Z'
    from: Ready
    status: WIP
  - at: '2026-12-31T07:30:23Z'
    from: WIP
    status: Done
    checked: {ac: [1, 2, 3]}
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
release.yml refuses a tag whose commit is not on main (the step *The tagged commit must be on main*, against a mistake: a tag runs the tagged commit's own copy of the file). Let a pre-release (PEP 440 aN/bN/rcN) also come from a branch named beta/*; a full release stays main-only. The step that computes `prerelease` runs after that check today, so the order changes.

What already holds for a tag on a branch: the tag ruleset (refs/tags/v*, only the admin creates), the pypi environment (one tag rule v*, the maintainer's approval), and the Marketplace installs sungrow_modbus.zip built from the tag (hacs.json zip_release). validate.yml runs only on pushes to main, so make check on the branch before tagging; the release job still runs make ci, hassfest and HACS on the tagged commit.

Measured on a site's Home Assistant 2026.12.3 through marketplace/repository/releases: *Install another version* lists every GitHub release, pre-releases included, with the integration's pre-release switch on or off; the switch decides only the update offered (off: the newest full release; on: the newest of all). So a tester installs a branch beta by its version without switching pre-releases on, and goes back to main by picking a version from the same list.

Traps to write down: version numbers are one line for everyone (a branch's bN followed by a main bN+1 without its change takes the change away from testers who press Update); sync_version.py's version commit on the branch conflicts with main's on merge (pyproject.toml, manifest.json, the diagnosis launchers' pins): take main's side; main's launchers keep their pin, so the command-line diagnosis does not run a branch beta.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 release.yml accepts a pre-release tag whose commit is on any branch and still refuses a full release off main; tests/ holds the workflow to that
- [x] #2 doc/maintainer_setup.md's beta paragraph and the release skill's beta section say how: branch, make check, sync_version, tag on the branch, approve PyPI, merge back taking main's version files
- [x] #3 doc/installing.md's Testing a pre-release names Install another version, which lists pre-releases with the switch off too
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 07:41 CET: maintainer: a beta should be releasable from any branch, whatever its name, not only main or beta/*.

2026-12-31 08:30 CET: release.yml decides pre-release first, then checks main only for a full release; a beta may be tagged on any branch. Test in tests/test_check_published_files.py; maintainer_setup.md section 1, the release skill's beta section and installing.md (Install another version) describe it and its three traps. Gate: 16089 passed, the one failure (schema_releases.py missing from development.md) fixed in its own commit.
<!-- SECTION:NOTES:END -->
