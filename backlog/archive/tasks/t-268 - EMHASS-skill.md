---
id: T-268
title: EMHASS skill
status: Done
assignee: []
created_date: '2026-12-26T11:06:33Z'
updated_date: '2026-12-27T23:17:48Z'
field_updated_at:
  status: '2026-12-27T23:17:48.344Z'
  assignee: '2026-12-27T22:43:35.249Z'
  content: '2026-12-27T23:17:48.344Z'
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
  - at: '2026-12-27T22:06:11Z'
    from: Ready
    status: WIP
  - at: '2026-12-27T22:43:35Z'
    from: WIP
    status: Ready
  - at: '2026-12-27T23:17:48Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Write a user-facing skill, fetched by raw URL from README and `llms.txt`, that has an owner's assistant connect EMHASS to every device this integration brings into Home Assistant: inverter, PV, battery and wallbox.

EMHASS only plans. The skill applies its plan through this integration's entities; EMHASS and its automations open no Modbus session of their own.

Done when:
- `skills/sungrow-emhass/SKILL.md` exists, written in the style of `skills/sungrow-install` (read first, change only after a yes, no passwords or tokens in the chat), and is listed in `llms.txt` and the README;
- it finds the owner's entity ids itself and covers whichever Sungrow devices the installation has: PV and the inverter's limits, the battery (forced charge and discharge, hold, SoC limits), and a managed wallbox as a deferrable load through the inverter's EV-charger entities. Only the Sungrow devices (maintainer, 2026-12-27): a heat pump, a boiler or another make of wallbox is not the skill's;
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

2026-12-27 23:35 CET: skills/sungrow-emhass/SKILL.md written (both drafts in doc/emhass/skills folded in and deleted); package.yaml gets the tariff helpers (fixed, a price sensor's attribute mapped to half hours, or EMHASS's periods), binary_sensor.emhass_plan_fresh, the deferrable hours, the battery switch renamed emhass_control_battery; new doc/emhass/loads.yaml (switched load, car at a managed wallbox, counted down); tests/test_emhass_package.py; doc/emhass.md, README, llms.txt; wiki concept emhass-plans-the-integration-applies. Lessons from the maintainer's house (T-093 (EMHASS for Sungrow)) carried in. Not done: the fresh-agent run against the simulator (Done criterion 3); loads.yaml never ran in a Home Assistant.

2026-12-27 23:11 CET (save): running make check (log /tmp/make_check.log). Uncommitted, mine: skills/sungrow-emhass/, doc/emhass/{package,loads}.yaml, doc/emhass.md, the deleted doc/emhass/skills/, tests/test_emhass_package.py, README.md, llms.txt, .wiki/wiki/concepts/emhass-plans-the-integration-applies.md, .wiki/wiki/index.md (one line), this file, T-093 (EMHASS for Sungrow). Next: gate green, commit with .agents/tools/commit.py (wiki log entry via --append), then the fresh-agent simulator run.

2026-12-27 23:42 CET: committed 7509efd (the skill) and b921ebe (templates, guide, tests, listings), not pushed. Owed from the maintainer's house (T-093 (EMHASS for Sungrow)): a heat pump as EMHASS's thermal model in the skill and loads.yaml: fit heating_rate and cooling_constant from the house's statistics (K per kWh of heating electricity and per K·h to outdoors over 6-h windows); an end target on the last steps, or EMHASS pushes all heating past its horizon; pass def_load_config to publish-data too, or sensor.temp_predicted0 is missing. Also owed: the fresh-agent run against the simulator.

2026-12-27 23:50 CET: session closed. Committed 7509efd, b921ebe; not pushed. Next: the thermal model in the skill and loads.yaml (owed, note above), then the fresh-agent run against the simulator (Done criterion 3). The maintainer continues the house in his Home Assistant container.

2026-12-27 23:52 CET: decided by the maintainer: the skill covers only what concerns the Sungrow devices; the thermal model (house as a heat store) is not part of it and is no longer owed (it lives in the maintainer's own Home Assistant wiki). Still owed: the fresh-agent run against the simulator.

2026-12-27 23:58 CET: trimmed to the Sungrow devices (maintainer): doc/emhass/loads.yaml is now wallbox.yaml with the car only (deferrable load 0); the switched load (heat pump, boiler) removed from the skill, the guide, the tests and this task's done criteria. Still owed: the fresh-agent run against the simulator.

2026-12-28 00:25 CET: Done criterion 3 met: a fresh agent (no context but the skill and an owner's answer sheet) set EMHASS 0.21.0 up from the skill on a clean Home Assistant against scripts/dev/simulator_house.py; plans published every 5 minutes, nothing written to the battery. Its findings fixed: with one fixed price the battery action would have been limit (battery held, the house buying 602 W), now self consumption under a fixed price (proven on the test instance); no plan while the price bought is 0; the target SoC asked; the config.json prices explained; history check, docker secrets, restart and check-table wording. Not changed: its HA restart did not come back (the test launcher, not the skill). Test environment deleted.
<!-- SECTION:NOTES:END -->
