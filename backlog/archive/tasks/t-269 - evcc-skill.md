---
id: T-269
title: evcc skill
status: Done
assignee: []
created_date: '2026-12-26T11:06:33Z'
updated_date: '2026-12-26T11:21:06Z'
field_updated_at:
  content: '2026-12-26T11:21:06.398Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 126000
workflow_history:
  - at: '2026-12-26T11:06:34Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Write a user-facing skill, fetched by raw URL from README and `llms.txt`, that has an owner's assistant set up evcc on top of this integration, using only evcc's `homeassistant` templates, so this integration is the only program that opens a Modbus session or writes to a Sungrow device.

The rule, from the maintainer: evcc must never use its own Sungrow meter, charger or battery templates, its Modbus or its plugins for a Sungrow device. Two writers at once race each other, and a Sungrow accepts few sessions (wiki `concepts/contention.md`).

Done when:
- `skills/sungrow-evcc/SKILL.md` exists, written in the style of `skills/sungrow-install`, and is listed in `llms.txt` and the README;
- it configures grid, PV and battery meters, the battery modes as Home Assistant scripts with their read-back and watchdog, the managed wallbox as a `homeassistant` charger, and the solar forecast and the car SoC from Home Assistant, all from the owner's real entity ids (checked to exist, because Home Assistant answers success for a missing entity);
- it finds any Sungrow template or Modbus device already in the owner's evcc configuration, and removes it after a yes;
- `doc/evcc.md` follows the same rule: its section *A wallbox no inverter manages*, which recommends evcc's own Sungrow charger, is replaced. Until T-003 (Finish wallbox control) gives a standalone wallbox controls, the skill and the doc say that evcc only reads such a wallbox.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
- Base it on `doc/evcc.md` and T-060 (evcc drives Sungrow)'s findings: the entity mapping, the scripts (`script.turn_on` does not wait, so a failed script is invisible to evcc), no `mode:` in a loadpoint's YAML, no `phaseswitch` on a managed wallbox, and the watchdog on evcc's `/api/state`.
- One writer: if EMHASS (T-093 (EMHASS for Sungrow)) or another automation also drives the battery or the wallbox, the skill asks which one writes and turns the other off.
- Mark it experimental for as long as T-060 (evcc drives Sungrow) is open, and drop that once it has watched evcc drive a Sungrow.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 12:21 CET: created at the maintainer's request; nothing built. Next: write skills/sungrow-evcc/SKILL.md (homeassistant templates only) and replace doc/evcc.md's section on a wallbox no inverter manages. Uncommitted: this file, backlog/SUMMARY.md; awaiting the maintainer's OK to commit.

2026-12-29 00:16 CET: built: skills/sungrow-evcc/SKILL.md, listed in llms.txt and README; doc/evcc.md's section on a wallbox no inverter manages now reads only (a consumer meter in evcc) and no longer recommends evcc's own Sungrow charger. The parameters were checked against evcc's templates and core/site.go on master, not run in evcc. Watching evcc drive a Sungrow stays with T-060 (evcc drives Sungrow).
<!-- SECTION:NOTES:END -->
