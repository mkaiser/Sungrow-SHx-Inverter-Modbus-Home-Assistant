---
id: T-219
title: Slow setup behind proxy
status: Done
assignee:
  - '@claude'
created_date: '2026-12-20T11:21:11Z'
updated_date: '2026-12-20T11:47:58Z'
field_updated_at:
  status: '2026-12-20T11:47:58.145Z'
  assignee: '2026-12-20T11:47:58.145Z'
  content: '2026-12-20T11:47:58.145Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: medium
ordinal: 95000
workflow_history:
  - at: '2026-12-20T11:21:11Z'
    status: Ready
  - at: '2026-12-20T11:47:58Z'
    from: Decision
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Shorten the look for devices that are not there behind a Modbus proxy: 101 s at a house without a Sungrow pack, wallbox or EnergyBridge.

Measured 2026-12-20 on 0.1.79 (.wiki/wiki/sources/mkaiser-proxy-setup-0-1-79-2026-12-20-summary.md): five questions to absent units, 20 s each, at every start and every reload of the entry. Nobody else reads the inverter through the proxy meanwhile. Without a proxy the LAN port drops such a question in 0.1 to 5 s.

Recommended: look once and remember. A unit that did not answer is stored with the entry and not asked again at a start or a reload; a button or the options page looks again, and so does a changed address or route. A device the registry knows is always asked (the retry of T-214 (Missed sub-device at setup) stays).

Alternatives:
1. Look after the entry is up, in the background: the entities come at once, but the proxy's other readers still wait 101 s at every start.
2. Only ask unit 3 once instead of twice (wallbox, EnergyBridge): 20 s less, and one lost read then costs both.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-20 CET: the maintainer took the recommendation. Built: silent_units.py keeps the units that stayed silent in the entry's data; setup leaves them out; a device the registry has is always asked; Look for new devices, another address or another path asks all again. A diagnostics-only entry always asks. Needs the library's Prober(skip), so it goes out with the next release of both. Tests: tests/test_silent_units.py. Not seen at a real proxy: the first start after the update still takes the whole look, the next ones none of it.
2026-12-20 CET: 0.1.80 installed on the maintainer's Home Assistant with their go, restarted twice. Verified at a real proxy: the first start took the whole look and kept the silent units, the second left them out and was up in seconds. Open, not looked into: External EMS heartbeat reads unknown there since the update. Uncommitted: this note and T-050 (Migration at production scale)'s.
<!-- SECTION:NOTES:END -->
