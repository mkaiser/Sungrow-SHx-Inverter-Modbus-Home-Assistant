---
type: entity
title: Register 33539 (charger access port)
tags: [register, holding, wallbox, ems, undocumented]
created: '2026-11-29'
---

# Register 33539 (charger access port)

A holding register at the inverter (protocol 33538), in no Sungrow document here, just below the EV charger block
(33540-33550, [the wallbox](device-wallbox.md)). It is iSolarCloud's *Charger access port* in the installer's
settings (*Device Parameters*, *Energy management parameters*), measured at [gerd](installation-gerd.md)
([2026-11-29](../sources/gerd-wallbox-uncoupling-2026-11-29-summary.md)):

| Value | iSolarCloud | A WiNet-S's unit 3 (the wallbox) |
| --- | --- | --- |
| 161 (0xA1) | RS485-1 | answers |
| 162 (0xA2) | RS485-2 | no answer |
| 85 (0x55) | Off | no answer |

- **It couples the wallbox to the inverter's energy management**, even where the wallbox has only a LAN cable: with
  RS485-1 the WiNet-S reaches it and the app shows the charger online; with Off or RS485-2 the app shows it offline.
- **Whether it takes a write over Modbus is open.** Only 160 was tried, over the cable: refused with exception 0x04, in
  fast charge and in PV surplus alike ([2026-11-14](../sources/gerd-wallbox-inverter-control-2026-11-14-summary.md)). 160
  is none of the values above, and this inverter answers 0x04 to a value out of range too (5 A at 33545, same session).
  85, 161 and 162 were never written; so far it was changed only in the installer's iSolarCloud.
- It held 161 through every charge and mode at gerd's until it was changed by hand
  ([2026-11-24](../sources/gerd-wallbox-2026-11-24-summary.md)).
- **85 on every SH-RT and SH-RS that dumps it but gerd's** (`src/sungrow_modbus/dump.py`): [bigz2012](installation-bigz2012.md),
  [KuzonCode](installation-kuzoncode.md), [peter-sm](installation-peter-sm.md), [firetribe](installation-firetribe.md),
  [ulfben](installation-ulfben.md) and two anonymous houses. Older diagnoses don't dump this range.
- **0xFFFF on an SH10T** ([P041](firmware-pearl-h-b001-v001-p041.md), through a WiNet-S2, [Omar](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)): 33539 to
  33541 all read 0xFFFF, a blank rather than Off, which grants nothing.
  So do [Mike Grant](installation-mike-grant.md)'s SH15T on P067 and an anonymous SH20T on P071, every SH-T that dumps it. Omar's wallbox runs on its own, read
  over TLS, with an iHomeManager running the EMS by the owner's account.
- **The integration reads it** with the EV charger block (`ev_charger_access_port_raw` in
  `src/sungrow_modbus/hybrid_inverter/ev_charger.py`). A port grants `Capability.EV_CHARGER_PORT`, which
  `has_wallbox` counts as a wallbox there, so an inverter on its LAN cable gets the EV charger controls
  without a wallbox entry named; Off never grants it, and 0 or no answer says nothing
  ([zero means absent](../concepts/zero-means-absent.md)). The managed wallbox test refuses to write when it
  reads Off.
