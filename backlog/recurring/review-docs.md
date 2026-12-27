---
id: doc-005
title: Doc review units
type: other
created_date: '2026-11-30T16:45:00Z'
---

# Doc review: units, rules, traps

The project data of the skill copier-agent-workflow-doc-round: one unit a round, the oldest *Last executed*
first. The code is the source of truth; a doc is fixed to it, never the other way round.

## Units

| Unit | Docs | Last executed |
|---|---|---|
| Install and use | `README.md`, `doc/installing.md`, `doc/integration_help.md`, `doc/integration_options.md`, `doc/master_slave.md`, `skills/sungrow-install/` | 2026-12-27 |
| Migration | `doc/migration.md`, `doc/integration_migration.md`, `doc/influx_migration_llm_guide.md`, `skills/sungrow-migration/`, `skills/sungrow-influx-migration/` | 2026-12-27 |
| Dashboards and automations | `doc/dashboard.md`, `doc/dashboard_diagnosis.md`, `doc/energy_dashboard.md`, `doc/scenes.md`, `doc/evcc.md`, `doc/emhass.md` with `doc/emhass/` | 2026-12-27 |
| Capability test and wallbox | `doc/capability_tests.md`, `doc/wallbox_registers.md` | 2026-12-27 |
| Design | `doc/architecture.md`, `doc/attribution.md` | 2026-12-27 |
| Development | `doc/development.md`, `doc/development.yaml`, `doc/maintainer_setup.md`, `doc/preview-mirror/` | 2026-12-27 |
| Diagnosis | `device-diagnosis/README.md`, `device-diagnosis/reference.md`, the hand-written parts of `device-diagnosis/devices-wanted.md` | 2026-12-27 |

Not reviewed by hand, because a generator writes them (AGENTS.md, *Do not hand-edit*):
`doc/compatibility.md`, `doc/firmware_support.md`, `doc/entity_names.md`,
`doc/entity_ids.md`, `doc/text_translation_review.md`, the coverage table in `devices-wanted.md`.

## Rules

- Each doc names its reader; write to what that reader needs.
- Each rule is written down once (AGENTS.md); a doc links to the rule's owner.
- The texts users see in Home Assistant come from `strings.json` and its German tables,
  through the generator; a doc quoting one is checked against them.

## Traps

- A fenced Python block in any tracked `.md` is formatted by `ruff format`
  (`doc/development.md`, *Pitfalls*).
- The wiki cites its own frozen copy in `.wiki/raw/`, not the `doc/` page: a doc change
  does not change the raw copy, only the source page's summary, by hand.
