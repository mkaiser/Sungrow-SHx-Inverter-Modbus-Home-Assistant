---
id: T-021
title: Entity names final
status: Done
assignee: []
created_date: '2026-11-30T15:30:00Z'
updated_date: '2026-12-01T13:49:00Z'
labels:
  - integration
  - agent
  - legacy-ids
milestone: m-1
dependencies: []
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Are the entity names final?

A rename after the release diverges new installs from existing ids, so it
is cheap only until then. *Reads*: `doc/entity_names.md`, `doc/text_translation_review.md`; a new name goes
under `NAME_DISCUSSION` in `scripts/generate/tables/naming.py`.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-01: the maintainer reviews doc/entity_names.md himself; stays in Decision until then. A name to change goes under NAME_DISCUSSION in scripts/generate/tables/naming.py.

2026-12-01: first round of the maintainer's review applied. Renamed: 13001 Power flow bitmask / Leistungsfluss-Bitmaske (a bitmask, not a code); the 15 fault/alarm count sensors 'Active ...' / 'Aktive ...' (13050 Active alarms); corrected_load_power Load power (corrected) / Leistungsaufnahme Verbraucher (korrigiert). legacy_only (YAML-id entries only, naming.LEGACY_ONLY, now domain-qualified and held to the flags by tests/test_entity_wiring.py): battery charging/discharging power signed (Battery power, 5214, + discharging, replaces them) and the four positive/negative load power bits (the sign of Load power; no repair replaces the negative-load hint). Dashboard layout rev 7 and doc/energy_dashboard.md use Battery power. Legacy entries keep the German '(mit Vorzeichen)' names. Stays in Decision until the maintainer's review of the rest is through.

2026-12-01: legacy-only names say which way is positive: Battery power (charging/discharging positive) / Batterieleistung (Laden/Entladen positiv), Grid power (export positive) / Netzleistung (Einspeisung positiv), Load power positive/negative (delayed) / Leistungsaufnahme Verbraucher positiv/negativ (verzögert). Ids unchanged (from legacy_name). Full suite 10708 passed.

2026-12-01: closed by the maintainer: the names are final, and the translations of the other texts (doc/text_translation_review.md) are fine. NAME_DISCUSSION empty.
<!-- SECTION:NOTES:END -->
