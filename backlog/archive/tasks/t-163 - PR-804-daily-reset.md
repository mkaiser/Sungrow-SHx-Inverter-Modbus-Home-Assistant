---
id: T-163
title: PR 804 daily reset
status: Decision
assignee: []
created_date: '2026-12-08T17:28:53Z'
labels:
  - migration
  - person
milestone: m-1
dependencies: []
ordinal: 48000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide on Tsopic's PR #804: last_reset on the YAML package's Daily consumed energy (state_class total), fixing #801's negative daily statistic. The YAML package lives on main, not on this branch, and is maintained by hand there.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-10 10:20 CET: done. The maintainer merged PR #804 on 2026-12-08 and #801 closed with it; `main` carries `last_reset` on *Daily consumed energy*, and its multiple-inverter files were regenerated.
<!-- SECTION:NOTES:END -->
