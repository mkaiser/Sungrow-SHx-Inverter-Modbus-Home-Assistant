---
id: T-209
title: Groma retest
status: Event
assignee: []
created_date: '2026-12-19T09:06:36Z'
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
  - "event: the retest date, Saturday 2027-01-02"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Try Groma (groma.md, the optional architecture map of Backlog.md's author) again on a throwaway clone and decide whether it is worth adopting.

Tried on 2026-12-19 with groma.md 1.0.0 and @groma/scanner-python 0.2.5: the scan took 17 s and made 183 parts with no connections between them (the Python scanner reads syntax only: calls unresolved, imports read for HTTP facts only), 136 of them ungrouped, the rest mostly helper scripts; about 230 files (1.3 MB) and a section each in AGENTS.md and CLAUDE.md (read twice, CLAUDE.md imports AGENTS.md). groma lint gave 60 hints at duplicate code; those looked at were only similar functions. Not recommended then.

How: an isolated HOME and tool folder; git clone --shared; npm i groma.md; groma init --directory groma "Sungrow Modbus"; groma plugin add @groma/scanner-python (the short name python is refused); groma scan; groma view --plain; groma lint.

Look at: does the Python scanner follow imports and calls now (groma view coordinator --plain shows relationships)? The map in a browser (groma web), and under Architecture in backlog browser; neither was looked at. Adopt only if it shows something doc/architecture.md does not; otherwise archive this task with the reason.
<!-- SECTION:DESCRIPTION:END -->
