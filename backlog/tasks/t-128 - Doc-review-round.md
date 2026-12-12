---
id: T-128
title: Doc review round
status: Recurring
assignee: []
created_date: '2026-11-30T15:53:00Z'
updated_date: '2026-12-12T18:51:05Z'
due_date: '2026-12-26'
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
<!-- SECTION:NOTES:END -->
