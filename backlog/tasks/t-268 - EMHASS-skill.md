---
id: T-268
title: EMHASS skill
status: Ready
assignee: []
created_date: '2026-12-26T11:06:33Z'
updated_date: '2026-12-26T11:21:06Z'
field_updated_at:
  content: '2026-12-26T11:21:06.046Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 125000
workflow_history:
  - at: '2026-12-26T11:06:33Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Write a user-facing skill, fetched by raw URL from README and `llms.txt`, that has an owner's assistant connect EMHASS to every device this integration brings into Home Assistant: inverter, PV, battery and wallbox, plus the owner's other loads.

EMHASS only plans. The skill applies its plan through this integration's entities; EMHASS and its automations open no Modbus session of their own.

Done when:
- `skills/sungrow-emhass/SKILL.md` exists, written in the style of `skills/sungrow-install` (read first, change only after a yes, no passwords or tokens in the chat), and is listed in `llms.txt` and the README;
- it finds the owner's entity ids itself and covers whichever devices the installation has: PV and the inverter's limits, the battery (forced charge and discharge, hold, SoC limits), the wallbox as a deferrable load (a managed wallbox through the inverter's EV-charger entities), and any other load the owner names (heat pump, boiler: a generic deferrable load);
- an agent that knows nothing of this repository has run it once on a clean Home Assistant against the simulator.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
- Start from T-093 (EMHASS for Sungrow): its prototype (`doc/emhass/config.json`, `package.yaml`, `forecast.yaml`), its rules for the automations (one writer, read back each write, a stale or failed plan returns to self consumption) and its two draft skills in `doc/emhass/skills/` (battery, forecast). Fold those two into this skill, or have it link them, and leave one place for each fact.
- Wallbox: a managed wallbox is steered through the inverter's EV-charger block, never its own mode select (a mode change ends the session; found in T-060 (evcc drives Sungrow)). A standalone wallbox has no control path yet (T-003 (Finish wallbox control)), so the skill only reads it and says so.
- If evcc runs too, exactly one of the two may write the battery and the wallbox. The skill asks which one, and turns the other off.
- T-093 (EMHASS for Sungrow) stays the real-house prototype and heat pump work. Lessons from it are carried into this skill.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-26 12:21 CET: created at the maintainer's request; nothing built. Next: write skills/sungrow-emhass/SKILL.md from T-093 (EMHASS for Sungrow)'s prototype and draft skills. Uncommitted: this file, backlog/SUMMARY.md; awaiting the maintainer's OK to commit.
<!-- SECTION:NOTES:END -->
