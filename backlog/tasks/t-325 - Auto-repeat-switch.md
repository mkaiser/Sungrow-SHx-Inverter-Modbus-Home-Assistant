---
id: T-325
title: Auto repeat switch
status: Decision
assignee: []
created_date: '2026-12-28T12:37:09Z'
updated_date: '2026-12-28T12:38:40Z'
field_updated_at:
  content: '2026-12-28T12:38:40.993Z'
labels:
  - diagnosis
  - person
milestone: m-1
dependencies: []
priority: medium
ordinal: 180000
workflow_history:
  - at: '2026-12-28T12:37:09Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether auto repeat becomes a switch beside Diagnosis: mode instead of a third mode, with a text that says what follows the current run. Asked by the maintainer on 2026-12-28, after an owner did not know whether a diagnosis would end (#786).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Diagnosis: mode keeps two options, Read-only and Extended test. The auto repeat option goes.
2. A switch Diagnosis: repeat automatically. It is the choice, never the leave: Start is still what allows writes, and a restart of Home Assistant still ends the repeating.
3. Switched off during a run: this run finishes, no other follows. Today only Stop ends the repeating, and it breaks the run off.
4. A text sensor says what follows, for example: Running, the next one 5 to 60 minutes after it ends / Waiting, next run at 14:20 / Last run, nothing follows / Off. It names the state, since the switch alone cannot: on after a restart, nothing is running.
5. An entry that had chosen auto repeat becomes Extended test with the switch on; automations that select the old option need the release note.
6. Site, SG and wallbox runners use the same mode, so all of them change together.
After T-324 (Auto repeat without end): a clear text about a run that never ends does not help.

To decide: whether the switch starts on for a new entry (auto repeat is today's default, the maintainer's decision of 2026-11-16) or off.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 13:38 CET: proposal given to the maintainer, two answers open: build it after 1.0.11, and the switch off (recommended) or on for a new entry.
<!-- SECTION:NOTES:END -->
