---
id: T-274
title: Opt-in device reporter
status: Decision
assignee: []
created_date: '2026-12-27T10:25:48Z'
updated_date: '2026-12-27T22:02:49Z'
field_updated_at:
  content: '2026-12-27T22:02:49.849Z'
labels:
  - integration
  - agent
  - privacy
milestone: m-1
dependencies: []
priority: low
ordinal: 130000
workflow_history:
  - at: '2026-12-27T10:25:49Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the integration gets its own opt-in usage reporter (which devices, firmware and transports are in use), and if so build it.

Context (2026-12-27):
- No HACS rule against telemetry was found; in-core integrations would very likely be refused it in review (judgement, not verified). Precedent: Powercalc, off by default, own options toggle (enable_analytics), aggregated counts only (entities per manufacturer/model, versions, language, install id, server-side country), no entity ids, names or readings: docs.powercalc.nl/misc/analytics/.
- Needs a receiving endpoint the maintainer runs (e.g. a Cloudflare Worker with a small database, as HA's own analytics uses), a privacy notice, a retention period (HA analytics: 60 days raw) and only aggregates published. Under GDPR the IP address is personal data, so the maintainer becomes data controller.
- Payload candidates: inverter model, firmware, transport (dongle or direct LAN), extra devices present (battery, wallbox, iHomeManager, logger). Never a serial or an address (AGENTS.md hard constraint); firmware plus a rare model can come close to identifying an installation, so publish only bucketed aggregates.
- Cheaper alternatives first: HA's own opt-in analytics once `sungrow_modbus` is in home-assistant/brands (T-273 (Usage statistics)), and device data from the opt-in diagnoses (doc/compatibility.md).

Decide: build it or not; if yes, hosting, payload, retention, and where the toggle lives (options flow, off by default).
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Decision recorded in doc/architecture.md
- [ ] #2 If built: off by default, toggle in the options flow, payload documented for users and logged when sent, no serial or address, only aggregates published
<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-27: created as a decision; waits on the maintainer. Cheaper routes in T-273 (Usage statistics) first. Nothing uncommitted.

2026-12-27 23:0x CET: decided by the maintainer: not built. The reasoning is in doc/architecture.md, Decisions ('The integration sends nothing home'); the count of installations is T-273 (Usage statistics).
<!-- SECTION:NOTES:END -->
