---
type: source
title: sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan.json
ingested: '2026-11-29'
created: '2026-11-29'
tags:
  - diagnosis
  - sh10t
  - pearl-h-b001-v001-p041
  - omar
  - winet
  - proxy
  - capability-test
---

# SH10T, B001.V001.P041, Omar, through a WiNet-S2 behind a Modbus proxy

Read 2026-11-29 at 12:22 UTC from Home Assistant (schema 29), with two capability test runs, posted to issue #786.
Source: `device-diagnosis/results/inverter/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan.json`.

| | |
| --- | --- |
| Installation | [Omar](../entities/installation-omar.md) |
| Model | [SH10T](../entities/device-sh-t.md), type code `0x0E23`, three phase |
| Stand-in serial | `anon-60905054500` |
| Inverter firmware | [`PEARL-H_B001.V001.P041`](../entities/firmware-pearl-h-b001-v001-p041.md), version 1 / 2 `PEARL-H_01011.01.45` / `PEARL-H_03011.01.45`, ARM and DSP `*_PEARL-H_V11_V01_A` |
| Battery | [SBH100](../entities/device-sbh-battery.md) at unit 2, BCU `SBHBCU-S_22011.04.11`, SoH 100 % |
| Communication module | `WINET-SV300.001.03.P033`, in the path |
| Transport (owner) | `direct_lan`, through a Modbus proxy |
| Transport (measured) | through a communication module: [6100](../entities/register-6100.md) refused |
| Other pollers (owner) | evcc |
| Cluster mode | 33500 reads 0x55, 33501 reads 160: a lone inverter |
| EV charger block | [33539](../entities/register-33539.md) to 33541 read 0xFFFF: no charger port reported |
| At the time | SoC 13.8 %, EMS mode 3, backup off, export limit 8200 W with its mode off |

The owner answered `direct_lan`; 6100 refused and the module's firmware answered, so every read went through the
[WiNet-S](../entities/device-winet-s.md)2, which also explains the stale readbacks below.

**Did not answer:** the battery and sub-controller firmware blocks (2629, 2613), the PV and export-from-PV history
(6227, 6596), the clock and the fast holding block. In the block read test 23 blocks answered, those four never, and
twelve holding blocks intermittently (the fast holding block, the PV cut, the forced-charging window, the import
limit, the EV charger, both discharge schedules, the clock and the cluster mode), each mixing answers with 0x04: the busy-dongle pattern ([busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md)).

## Export limit scale

`export_write_scale` (run 2): the held 8200 W written back to [13074](../entities/register-13074.md) was **accepted**,
where ten times it, 82000 W, would be above the 10000 W maximum and refused: **stored as handed**, by the no-op probe.
The limit's effect was not watched: at 13.8 % there was nothing to export.

## Capability test (outcome 5, twice)

| Run (UTC) | Schema | PV | SoC | Battery ceiling |
| --- | --- | --- | --- | --- |
| 2026-11-29 08:55 | 2 | 173 W | 5.0 % | 1450 W |
| 2026-11-29 12:24 | 2 | 481 W | 13.8 % | 1482 W |

**What the inverter refused, with 0x04:**

- the forced charge: 1250 W to [13052](../entities/register-13052.md) (protocol 13051);
- the forced-charging window: the days word, [33209](../entities/register-33209.md) (protocol 33208);
- EMS modes 0 and 2 on 13050;
- 1550 W to [33047, 33048](../entities/register-33047-and-33048.md) and 13052, above the run's 1450 W maximum, the
  battery's live ceiling: **the ceiling is enforced on P041**, where P022 and P023 store a step over it;
- 101 % to 13058.

**What it took:** 13059 (5 → 3 %), 13058 (100 → 95 %), 13100 (5 → 7 %) read back as written; 13075, 13011 and
13002, and 33179 took their own words; 13074 600 W and 13052 1400 W were taken. Every readback is the WiNet-S's
answer, which can be a stale cache after a forwarded write.

**Not measured:** the forced discharge, the charge ceiling, the export limit's effect and the discharge windows (the
battery too low), the PV cut (481 W of PV), the import limit, both start thresholds (33149-33150 not on this model).
The restart was skipped as established by an earlier run.

## The restore: why outcome 5

- **Run 1 (08:55)**: 33047 and 33048 held **15000 W and 5000 W**, above the battery's 1450 W ceiling, and writing
  them back was refused five times each; through a WiNet-S neither can be read back, so the document says whether
  they changed is not known. The run's own writes to them, 1550 W, were refused too, and the diagnosis read three
  hours later shows 15000 and 5000: most likely **unchanged**, not verifiable through the dongle.
- **Run 2 (12:24) did not write 33047 or 33048**: "the house's own value is one the device does not take back now,
  so a restore could not return it (the house holds 15000 W, outside 10-1482 W)". Its outcome 5 is
  **`forced_charging_days` (33209) alone**: original 1, its write back refused five times. The diagnosis was read two
  minutes before this run, so nothing here says what 33209 holds now.
- Between the runs the forced command 13051 went from 204 (stop) to 170 and 13052 from 0 to 240 W: another writer,
  evcc by the owner's account, not the test.

The owner reports the *reset these settings* repair never succeeds however often it is pressed
([installation](../entities/installation-omar.md)).
