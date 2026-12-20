---
id: T-219
title: Slow setup behind proxy
status: Decision
assignee: []
created_date: '2026-12-20T11:21:11Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how to shorten the look for devices that are not there behind a Modbus proxy: 101 s at a house without a Sungrow pack, wallbox or EnergyBridge.

Measured 2026-12-20 on 0.1.79 (.wiki/wiki/sources/mkaiser-proxy-setup-0-1-79-2026-12-20-summary.md): five questions to absent units, 20 s each, at every start and every reload of the entry. Nobody else reads the inverter through the proxy meanwhile. Without a proxy the LAN port drops such a question in 0.1 to 5 s.

Recommended: look once and remember. A unit that did not answer is stored with the entry and not asked again at a start or a reload; a button or the options page looks again, and so does a changed address or route. A device the registry knows is always asked (the retry of T-214 (Missed sub-device at setup) stays).

Alternatives:
1. Look after the entry is up, in the background: the entities come at once, but the proxy's other readers still wait 101 s at every start.
2. Only ask unit 3 once instead of twice (wallbox, EnergyBridge): 20 s less, and one lost read then costs both.
<!-- SECTION:DESCRIPTION:END -->
