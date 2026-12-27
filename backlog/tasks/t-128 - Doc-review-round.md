---
id: T-128
title: Doc review round
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-27T14:03:30Z'
field_updated_at:
  assignee: '2026-12-27T14:03:30.374Z'
  content: '2026-12-27T14:03:10.571Z'
due_date: '2027-01-10'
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

2026-12-27 14:50 CET: all seven units in one round, on the maintainer's request, after the complete code review of T-127 (Code review round) was committed (12 commits, not pushed). One fork per unit reads its docs and their wiki pages against the code and fixes what no longer matches; nothing gated or committed yet.

2026-12-27 15:03 CET: all seven units done and committed, one commit each, gate green (make check exit 0, 14745 passed, 1 skipped), not pushed. Install and use: what an SG refuses of the writing actions; which options sections start open; a microinverter entry has no options. Migration: the InfluxDB guide follows the helper (no pair for legacy-only entities, seven-day windows, the unpaced dry run) and warns beside the two recipes T-307 (InfluxDB helper recipes) questions; the entity_ids values in the migration skill. Dashboards and automations: the hold button's text, the refused export-limit write in scenes.md, the wallbox window in evcc.md, an entity name in emhass.md; the panel's id patterns follow the blueprints. Capability test and wallbox: the restore page and a comment no longer promise 100 s at a stop (T-294 (Restore under closed link)); the cable rule and the battery-moved rule; wallbox_registers.md's 21364/21365 rows. Design: the EnergyBridge probe's condition, simulated runs, the entry kinds, delivery. Development: the layout, the restart deadline, the generated files, the retired preview channel. Diagnosis: Enter at the capability-test question, read_on, the address tail. Filed: T-311 (Preview mirror leftovers), T-312 (Wallbox 21364 echo). Not read: listed per unit in the session report (emhass skills, sync.yml's steps, the wiki source summaries, measured figures not traced to their wiki sources).
<!-- SECTION:NOTES:END -->
