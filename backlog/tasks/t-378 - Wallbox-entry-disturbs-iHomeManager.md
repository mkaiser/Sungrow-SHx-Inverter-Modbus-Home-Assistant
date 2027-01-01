---
id: T-378
title: Wallbox entry disturbs iHomeManager
status: Hands
assignee: []
created_date: '2027-01-01T15:59:26Z'
updated_date: '2027-01-01T16:00:06Z'
field_updated_at:
  labels: '2027-01-01T16:00:06.168Z'
labels:
  - wallbox
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 218000
workflow_history:
  - at: '2027-01-01T15:59:27Z'
    status: Ready
requires:
  - "hands: the #816 owner's debug log of the wallbox entry during Eco Charging"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Find out whether a wallbox entry of its own keeps an iHomeManager from regulating the wallbox, and stop it if so.

#816 (s-wolfgang, 2026-12-31 and 2027-01-01; SH25T, SBH250, iHomeManager, AC22E-01 on the LAN): with the wallbox entry loaded, Eco Charging did not regulate the power as it should, the iHomeManager's commands reaching the wallbox only in part; it worked again once the owner disabled that entry. Commands by hand in the iSolarCloud app worked throughout. The day before, the wallbox's sensors had dropouts. The owner suspects the shared port 516. One report, no log, not measured here.

What is known: the iHomeManager is a client of the wallbox on 516; the entry keeps one TLS session open there and polls it about every ten seconds; the port refuses connections opened in quick succession (.wiki/wiki/entities/device-wallbox.md). How many sessions the wallbox serves at once is not measured.

Steps:
1. Ask the owner for a debug log of the entry during Eco Charging, and whether the integration or anything else wrote to the wallbox then (their own TLS tool, register 21263 working mode).
2. Decide with the maintainer what an entry does where an iHomeManager manages the wallbox (wallbox_manager.py knows): poll less often, close the session between polls, read the charger through the iHomeManager only, or a repair notice.
3. Say so under Known limitations in doc/integration_help.md, and the finding on the wallbox's wiki page.
<!-- SECTION:DESCRIPTION:END -->
