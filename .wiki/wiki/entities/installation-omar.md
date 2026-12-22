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
- [SH10T, B001.V001.P041, Omar, second reading, with three days of readings checks](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md)
- [AC22E-01, Omar, over TLS on 516, unit 248](../sources/ac22e01-omar-anon-81163592049-wallbox-tls-summary.md)
- [SH10T, B001.V001.P041, Omar, third reading, with twelve days of readings checks](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2-summary.md)
- [AC22E-01, Omar, second reading, with a week of checks](../sources/ac22e01-omar-anon-81163592049-wallbox-tls-2-summary.md)

A third file of 2026-11-29, the iHomeManager entry's diagnostics download, carried `"diagnosis": null` (integration 0.1.59) and
was not committed: there was nothing in it to ingest.

## What it shows

- **The first SH10T capability test, and the first on P041**: two runs, both outcome 5. The battery's live ceiling
  (about 1450 W at 5-14 %) is **enforced** on [33047, 33048](register-33047-and-33048.md) and
  [13052](register-13052.md), and the house held 15000 W and 5000 W above it, which no write can put back. The
  second run left those two alone; its outcome 5 is [33209](register-33209.md) alone.
- [13074](register-13074.md) stores a written word as handed on P041, by the no-op probe.
- Nothing couples the wallbox to the inverter: [33539](register-33539.md) reads 0xFFFF, a blank rather than a port.
- Between the two runs another writer, evcc by the owner's account, set the forced command to 170 and 13052 to 240 W.
- **Five days later the house is not left changed where the restore was refused**: [33209](register-33209.md) reads its
  original 1 and 13100 its original 5 % ([the second reading](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-summary.md)).
- **The intermittent reads were the busy dongle**: with this entry's polling held off, no block came and went; with
  it polling beside iHomeManager and evcc, holding blocks are refused with 0x04 now and then (the same reading).
- Three days of readings checks matched every power and counter they could reach; the meter, import and export were
  never reached (the same reading).
- **The wallbox could be read 55 % of the time** in the week to 2026-12-21, the inverter 99.8 %. It announces two addresses,
  and the entry moved to each as it was announced, which is changed ([the reading](../sources/ac22e01-omar-anon-81163592049-wallbox-tls-2-summary.md)).
- **The inverter measures no load, import or export**: the meter is the iHomeManager's, so *Total consumed energy* is
  unavailable by design ([the reading](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-winet-lan-2-summary.md)).

## What the owner reports

- On 0.1.85 the wallbox seems to stay available, by the owner's account shortly after the update (#786, 2026-12-21, 14:18 UTC) is from before it; **twelve hours later it drops out as before** (#786, 2026-12-22, 08:51 UTC, screenshot): overnight in stretches of
  roughly 40 minutes, in the morning within minutes. Whether the entry's own moves between its two addresses cause it is open:
  T-245 (Wallbox moves on proof). What follows is from before it.
- The wallbox was unavailable at times, the LAN address turns up in the search now and then, *Total consumed energy* is empty, and a
  `select.charger_mode` known from an older setup is missing (#786, 2026-12-21). That entity comes from another integration, the owner found:
  https://github.com/Jam3s97/sungrow_ihomemanager/.

- The *reset these settings* repair ("Diese Einstellungen zurücksetzen") never succeeds, however often it is pressed:
  "some registers did not accept the write". That is the restore's refusal above, offered again.
- Tests ran for up to two days without change.
- The wallbox is cabled to the LAN but is reachable only over WLAN. On 0.1.68 only its WLAN address is offered, that link
  drops, so the entry retries with "the wallbox serial did not read" between stretches where everything reads; the search does
  not find the wallbox at its static LAN address, nor does typing that address (#786, 2026-12-09, screenshots). The
  message was that of any failed first read, not of the serial, and the address form of 0.1.68 asked only for an
  inverter, so the typed attempt says nothing about the LAN address. What answers there is unread.
- The controls no longer go unavailable since 0.1.68 (#786, 2026-12-09).
- Every control on the control dashboard reads *unavailable* at times, as the YAML package's did; the preview is off
  for now, for fear it interferes with an automation that charges through the wallbox (2026-12-05).
