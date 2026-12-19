---
id: T-128
title: Doc review round
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-19T18:49:48Z'
field_updated_at:
  content: '2026-12-19T18:49:48.722Z'
due_date: '2027-01-02'
labels:
  - docs
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 34000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Review the doc unit with the oldest Last executed in `backlog/recurring/review-docs.md`, every 2 weeks (skill copier-agent-workflow-doc-round).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-11-30, unit Install and use: checked against the code (options labels and defaults, setup fields, actions, 180 read entities, sweep size, firmware gates). Fixed: an SG's extended modes run its own test, so installing_a_preview, integration_help and the two action refusal messages (EN, DE) no longer say nothing writes to an SG; the options' collapsed sections on wallbox and iHomeManager entries; README's unsourced 2026.9 claim. Filed T-133 (SG capability action). Next unit: Migration.

2026-12-06 02:01 CET, unit Migration: integration_migration.md and influx_migration_llm_guide.md checked against the code (setup and options texts in strings.json, the archive suffix, the energy-sum repair, the million-kWh ceiling, the 600 s consumed-energy hold, the lock's 1.5 s, the legacy rows). Fixed: the Influx guide's one unit-change example was wrong (a filter sensor takes its source's kWh), so no adopted entity changes measurement; its delete commands lacked the time range the text promised and influx delete's required --start/--stop; integration_migration called !include_dir_named deprecated, which only the YAML package's own install instructions did. Code: influx_migration.py's 1.x sed needed a comma after the entity_id tag, which on Home Assistant's own tags alone is last and ends in a space, so it rewrote nothing; now either, with a test running the printed sed (fails without the fix). No task filed. Next unit: Dashboards and automations.

2026-12-12 20:00 CET: unit Dashboards and automations reviewed (dashboard.md, dashboard_diagnosis.md, energy_dashboard.md, scenes.md, evcc.md) against entity_ids.md, strings.json and the dashboard frontend. Fixed: scenes.md said three ids are renamed under the newer ids, its table lists four. Every entity id, option, view, card name, Site sensor and anchor the five name exists. No task filed. Next round: Capability test and wallbox.

2026-12-19 11:55 CET: on the maintainer's go four units in one go, against the code: Diagnosis, Capability test and wallbox, Development, Install and use. Fixed: the help said no firmware has the wallbox charging window (P022 has), the README listed the forced-charging schedule as offered everywhere and missed the heartbeat, reference.md said no device maps the EnergyBridge and that nothing writes to an SG, devices-wanted.md lacked P073 in item 8 and a section for item 14. Hand-kept firmware lists are links to firmware_support.md now, held by tests/test_docs.py. Left: Design (never).

2026-12-19 11:55 CET (save): uncommitted, waits for the gate and commit named in T-127 (Code review round). Next unit: Design.

2026-12-19 CET, unit Design: architecture.md and attribution.md against the code. Fixed: the EnergyBridge and the iHomeManager's and SG's own tests were missing, two functions had moved, the hybrid map's document is V1.1.17, the one-second claim for the library's tests is gone, decision dates outside Decisions are gone. tests/test_attribution.py covers the EnergyBridge, history and Site files too. No task filed. Every unit has a date now; next unit: Migration.

2026-12-19 18:50 CET (save): the unit Design is committed as 8bb6646, not pushed, asked. Nothing runs.

2026-12-19 19:52 CET (close): committed with this note, not pushed. Nothing of this session runs or is uncommitted.
<!-- SECTION:NOTES:END -->
