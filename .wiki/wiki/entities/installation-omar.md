---
type: entity
title: Installation Omar
tags: [installation, omar, sh10t, wallbox, ihomemanager]
created: '2026-11-29'
---

# Installation Omar

An [SH10T](device-sh-t.md) on [PEARL-H_B001.V001.P041](firmware-pearl-h-b001-v001-p041.md) with an
[SBH100](device-sbh-battery.md), read from Home Assistant through its [WiNet-S](device-winet-s.md)2 behind a Modbus
proxy, with evcc polling too; an [AC22E-01 wallbox](device-wallbox.md) read over TLS; and an
[iHomeManager](device-ihomemanager.md) that runs the EMS, by the owner's account. Issue #786, 2026-11-29.

## Diagnoses

- [SH10T, B001.V001.P041, Omar, through a WiNet-S2 behind a Modbus proxy](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md)
- [AC22E-01, Omar, over TLS on 516, unit 248](../sources/ac22e01-omar-anon-81163592049-wallbox-tls-summary.md)

A third file, the iHomeManager entry's diagnostics download, carried `"diagnosis": null` (integration 0.1.59) and
was not committed: there was nothing in it to ingest.

## What it shows

- **The first SH10T capability test, and the first on P041**: two runs, both outcome 5. The battery's live ceiling
  (about 1450 W at 5-14 %) is **enforced** on [33047, 33048](register-33047-and-33048.md) and
  [13052](register-13052.md), and the house held 15000 W and 5000 W above it, which no write can put back. The
  second run left those two alone; its outcome 5 is [33209](register-33209.md) alone.
- [13074](register-13074.md) stores a written word as handed on P041, by the no-op probe.
- Nothing couples the wallbox to the inverter: [33539](register-33539.md) reads 0xFFFF, a blank rather than a port.
- Between the two runs another writer, evcc by the owner's account, set the forced command to 170 and 13052 to 240 W.

## What the owner reports

- The *reset these settings* repair ("Diese Einstellungen zurücksetzen") never succeeds, however often it is pressed:
  "some registers did not accept the write". That is the restore's refusal above, offered again.
- Tests ran for up to two days without change.
- The wallbox is cabled to the LAN but is reachable only over WLAN.
