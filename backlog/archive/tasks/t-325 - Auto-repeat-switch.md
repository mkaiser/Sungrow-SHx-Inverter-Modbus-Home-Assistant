---
id: T-325
title: Auto repeat switch
status: Done
assignee: []
created_date: '2026-12-28T12:37:09Z'
updated_date: '2026-12-28T14:06:51Z'
field_updated_at:
  content: '2026-12-28T14:06:51.340Z'
  status: '2026-12-28T14:06:51.340Z'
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
  - at: '2026-12-28T14:06:51Z'
    from: Decision
    status: Done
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

2026-12-28 14:00 CET: the maintainer: build it now, on by default. Built, uncommitted: switch diagnosis_continuous and sensor diagnosis_what_follows on every entry with a test and on the Site; the mode keeps read_only and extended; an old single-run choice comes up with the switch off. Docs, dashboard, texts in both languages done. Left: the gate, a look at it in a real Home Assistant, new screenshots of the Start card (doc/images/HA-dashboard-diagnosis-start.png, HA-dashboard-site-diagnosis.png, HA-settings-device-start-diagnosis.png).

2026-12-28 14:14: seen in a scratch Home Assistant against the simulator: a new entry has extended with the switch on; in a run, off reads 'last run' and on 'repeats', on the entity and the card; the Site view shows both (its run was not started there). Layout revision 21, three images retaken.

2026-12-28 14:21 CET: uncommitted with T-324 (Auto repeat without end): custom_components, src/sungrow_modbus/capability_test, tests, doc with three images, scripts, skills/sungrow-install, device-diagnosis, backlog. Full gate running, log /tmp/gate2.log, last line 'exit N'. Next: exit 0, commit both, then the release (T-323 (Wallbox run link)).

2026-12-28 14:43 CET: committed as cdfe416 and pushed with v1.0.11; done once the release is out.

2026-12-28 15:06 CET: released in 1.0.11.
<!-- SECTION:NOTES:END -->
