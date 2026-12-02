---
type: source
title: sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan.json
source_path: ../device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan.json
ingested: '2026-12-02'
created: '2026-12-02'
tags:
  - diagnosis
  - sh15t
  - pearl-h-b000-v000-p067
  - mike-grant
  - winet
  - capability-test
  - plausibility
---

# SH15T, B000.V000.P067, Mike Grant, through a WiNet-S2 on Ethernet

Read 2026-12-01 at 21:25 UTC from Home Assistant (schema 29), with 31 capability test runs between 2026-11-29 and
2026-12-01 and a plausibility block over the same days, posted to issue #786.
Source: `device-diagnosis/results/inverter/sh15t-b000v000p067-3p-mike-grant-anon-88083037350-battery-sbh200-winet-lan.json`.

| | |
| --- | --- |
| Installation | [Mike Grant](../entities/installation-mike-grant.md) |
| Model | [SH15T](../entities/device-sh-t.md), type code `0x0E25`, three phase 3P4L |
| Stand-in serial | `anon-88083037350` |
| Inverter firmware | [`PEARL-H_B000.V000.P067`](../entities/firmware-pearl-h-b000-v000-p067.md), version 1 / 2 `PEARL-H_01011.01.41` / `PEARL-H_03011.01.41`, ARM and DSP `*_PEARL-H_V11_V01_A` |
| Battery | [SBH200](../entities/device-sbh-battery.md) (`SBH200-V11`) at unit 2, BCU `SBHBCU-S_22011.04.09`, 20.27 kWh, SoH 100 % |
| Communication module | WiNet-S2, `WINET-SV300.001.03.P030` |
| Transport (owner) | `winet_lan`, no proxy |
| Transport (measured) | through a communication module: [6100](../entities/register-6100.md) refused |
| Other pollers (owner) | none |
| Other generation (owner) | an APsystems micro-inverter limited to 800 W export, with its own panels and an AC-side battery |
| Cluster mode | 33500 reads 0x55, 33501 reads 160: a lone inverter |
| EV charger block | [33539](../entities/register-33539.md) to 33541 read 0xFFFF: no charger port reported |
| At the time | night, SoC 5.0 %, EMS mode 0, backup mode 0xAA with 1417 W on the backup side, export limit 15000 W with its mode off, 13000 `0x8200` |

**Did not answer:** the battery and sub-controller firmware blocks (2629, 2613) and the PV and export-from-PV
history (6227, 6596), refused with exception 0x02 in every round; the pack's SBR cell and module blocks; the meter
phase probes (5741, 5744). Every other block answered in all three rounds, none intermittently, with no reconnect.
MPPT3 and MPPT4 read 0 V in 128 daylight polls: no string on them.

## Export limit scale

`export_write_scale`: the held 15000 W written back to [13074](../entities/register-13074.md) was **accepted**, where
ten times it, 150000 W, would be above the 15000 W maximum: **stored as handed**, by the no-op probe, in every run.
The limit's effect was not watched: the battery was at its 5 % floor, with nothing to export.

## Capability test (outcome 5 once, then outcome 3)

| Runs (UTC) | Count | Outcome | PV | SoC | Battery ceiling |
| --- | --- | --- | --- | --- | --- |
| 2026-11-29 12:33 | 1 | 5 | 1880 W | 8.1 % | 2013 W |
| 2026-11-30 22:05 to 2026-12-01 21:26 | 30 | 3 each | 0-584 W | 5.0-44.2 % | 1978-2066 W |

The owner reports the first run on 0.1.58, the next on 0.1.59 and 0.1.61; no run was asked for the restart after the
first.

**What the inverter did, watched** (behaviour, which a dongle cannot spoil):

| Check | Commanded | Before | During | After | Run |
| --- | --- | --- | --- | --- | --- |
| forced charge | 1250 W | 249 W | 1250 W | 298 W | 2026-11-29, by day |
| forced charge | 1250 W | 0 W | 1250 W | 0 W | 2026-11-30 22:05, at night |
| forced discharge | 1250 W | 1524 W | 1250 W | 1516 W | 2026-12-01 03:41, at night |
| PV cut ([31211](../entities/register-31211.md)) | 0xAA | 1828 W | 2 W | 1762 W | 2026-11-29 |
| discharge windows away from now | | 1889 W | 0 W | 1996 W | 2026-11-29 |
| site import limit ([32998](../entities/register-32998.md)) | 2470 W cap | 3075 W | 3114.5 W | 3091.5 W | 2026-11-29: nothing measurable |

The import limit's result is no refusal of the cap: with 1880 W of PV the 1250 W forced charge drew nothing from the
grid, so import was house load, which the cap does not limit (as [32998](../entities/register-32998.md) records at
P020). The words 0 was refused with 0x04, 5000 and 5001 taken.

**Restart** (2026-11-29): 13000 read `0x1300` (Key stop) 2.0 s after the stop and Running 142.5 s after the start;
no poll lost the connection; "settings survived". The owner writes that backup power "didn't appear to be lost"
during the stop (`user_inputs.comment`); backup mode was on (13075 `0xAA`).

**Taken through the dongle**: 13059 (5 → 3 %), 13058 (100 → 95 %), 13100 (5 → 7 %), 13074 (15000 → 600 W), 13052
(0 → 200 W) and 33047 (2000 → 200 W) read back as written, which through a [WiNet-S](../entities/device-winet-s.md)
is its cache; 13075, 13011, 13002 and 33179 took their own words; EMS modes 2, 3 and 4 were taken. Writes **above the
battery's live ceiling were taken**, not refused: 2101-2166 W to [33047](../entities/register-33047-and-33048.md), 2113 W
to 33048 and 2078-2113 W to [13052](../entities/register-13052.md), each 100 W over the run's ceiling; whether they
were stored a dongle cannot say. 101 % to 13058 was refused.

**Refused with 0x04**: the forced-charging window's days word, [33209](../entities/register-33209.md) (protocol 33208),
in all 31 runs.

**Not measured:** the export limit's effect and the charge ceiling (the battery at its floor), the forced-charging
window, both start thresholds (33149-33150 read 0xFFFF), forced startup (13017 read, not written).

## The restore: why outcome 5

The first run (0.1.58) wrote the upper-bound check's **2113 W to 33047 and 33048**, which held **30000 W and 15000
W**, far above the 2013 W ceiling; writing them back was refused five times each, and so was 33209's original 1. Its
own notes say the two would be left alone ("not written: the house's own value is one the device does not take back
now"), but the upper-bound check wrote them regardless. Through the dongle none of the three can be read back.

What the later runs read before writing: **33047 at 2000 W**, not 30000 W and not the 2113 W written; 33048 at
15000 W; 33209 at 1. Something wrote 33047 between 2026-11-29 and 2026-11-30, and this document does not say what;
the owner kept the original values by hand. From the second run on, neither register's upper bound was tried while it
held a value outside the ceiling, and no run after the first left anything unrestored. The owner reports that the
repair raised by the first run could not finish until 0.1.61 let them accept the state.

## Plausibility

3413 observations from 2026-11-29 to 2026-12-01: the power balance (0.992), battery and tracker V×I, the meter's
phases and its export, the daily counters against power and the lifetime counters against the daily ones all
**matched**; no lifetime counter fell, the daily ones reset at midnight. Phase V×I matched at a median ratio of 1.134.
Running states: `0x8200` (Dispatch Running) 3135 times, `0x4000` (Running in External EMS mode) 278.
