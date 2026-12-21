---
id: T-230
title: Export scale at zero
status: Ready
assignee: []
created_date: '2026-12-21T09:35:24Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: low
ordinal: 95000
workflow_history:
  - at: '2026-12-21T09:35:24Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
On firmware that stores 13074 as handed, make the first feed-in limit written from a held 0 W land at the value asked for, not a tenth of it.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 CET: found with T-228 (Battery modes as blueprints). With 0 W held the write-scale probe has no word to ask with (number.py, _async_write_scale), so it divides by ten and stores nothing; the next write from a nonzero limit measures. Only a house whose limit was 0 before its first write is affected, and it errs to less export. Idea: after such a write, probe again from the new value and write once more if the factor differs. Mind the stale readback through a WiNet-S. When fixed, take the point out of doc/scenes.md, Good to know.
<!-- SECTION:NOTES:END -->
