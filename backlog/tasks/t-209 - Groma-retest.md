---
id: T-209
title: Groma retest
status: Event
assignee: []
created_date: '2026-12-19T09:06:36Z'
updated_date: '2027-01-01T20:07:54Z'
field_updated_at:
  assignee: '2027-01-01T20:07:54.105Z'
  content: '2027-01-01T20:07:12.654Z'
due_date: '2027-02-01'
labels:
  - tooling
  - agent
  - updates
milestone: m-4
dependencies: []
priority: low
ordinal: 88000
workflow_history:
  - at: '2026-12-19T09:06:37Z'
    status: Ready
requires:
  - "event: the retest date, Monday 2027-02-01"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Try Groma (groma.md, the optional architecture map of Backlog.md's author) again on a throwaway clone and decide whether it is worth adopting.

Tried on 2026-12-19 with groma.md 1.0.0 and @groma/scanner-python 0.2.5: the scan took 17 s and made 183 parts with no connections between them (the Python scanner reads syntax only: calls unresolved, imports read for HTTP facts only), 136 of them ungrouped, the rest mostly helper scripts; about 230 files (1.3 MB) and a section each in AGENTS.md and CLAUDE.md (read twice, CLAUDE.md imports AGENTS.md). groma lint gave 60 hints at duplicate code; those looked at were only similar functions. Not recommended then.

How: an isolated HOME and tool folder; git clone --shared; npm i groma.md; groma init --directory groma "Sungrow Modbus"; groma plugin add @groma/scanner-python (the short name python is refused); groma scan; groma view --plain; groma lint.

Look at: does the Python scanner follow imports and calls now (groma view coordinator --plain shows relationships)? The map in a browser (groma web), and under Architecture in backlog browser; neither was looked at. Adopt only if it shows something doc/architecture.md does not; otherwise archive this task with the reason.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 20:17 CET: run again in an isolated clone: groma.md 1.0.0 and scanner-python 0.2.5, both still the newest and the same as on 2026-12-19. 13 s, 315 elements, 266 parts, no relationship; the scanner says so itself (PYTHON_SYNTAX_ONLY: call targets are unresolved, imports are read only for HTTP facts). Each script became a container of its own. groma lint lists 66 findings, mostly the same method on parallel classes. Without relationships there was nothing for the browser map or the Architecture view of backlog browser to add, so neither was opened. Not adopted: it shows less than doc/architecture.md, and the map would be 320 files to curate by hand. Worth another look only when the Python scanner resolves imports and calls.

2027-01-01 21:07 CET: reopened on the maintainer's word, to be tried again on 2027-02-01. First look whether groma.md or @groma/scanner-python has a newer version than 1.0.0 and 0.2.5 (`npm view <package> version`): the same two can only give the same map.
<!-- SECTION:NOTES:END -->
