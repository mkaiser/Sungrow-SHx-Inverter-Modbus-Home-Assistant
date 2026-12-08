---
type: source
title: sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2.json
source_path: ../device-diagnosis/results/inverter/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2.json
ingested: '2026-12-08'
created: '2026-12-08'
tags:
  - diagnosis
  - sh10t
  - pearl-h-b001-v001-p038
  - biergitkraft
  - winet_lan
  - capability-test
  - plausibility
---

# SH10T, B001.V001.P038, BiergitKraft, second reading, 40 capability test runs

A Home Assistant diagnostics download from 0.1.65, read 2026-12-07 at 20:59 UTC and posted in #786.
The file is its `data.diagnosis` section, unchanged (schema 31): no register dump and no block read
test, which a download does not carry. It holds a capability test of **40 runs between 2026-11-21 and
2026-12-03** and 16 days of readings checks. **The first SH-T firmware in the B001 numbering with
watched controls.** Source:
`device-diagnosis/results/inverter/sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-2.json`.

| | |
| --- | --- |
| Installation | [BiergitKraft](../entities/installation-biergitkraft.md), the device of the [first reading](sh10t-b001v001p038-3p-biergitkraft-anon-38431301666-battery-sbh100-winet-lan-summary.md) |
| Model | [SH10T](../entities/device-sh-t.md), type code `0x0E23`, three phase 3P4L |
| Inverter firmware | [`PEARL-H_B001.V001.P038`](../entities/firmware-pearl-h-b001-v001-p038.md), unchanged |
| Communication module | `WINET-SV300.001.03.P031`, the path |
| Battery | [SBH100](../entities/device-sbh-battery.md) at unit 2, `SBHBCU-S_22011.04.09`; cells and modules refused with 0x02 |
| Transport | through a [WiNet-S](../entities/device-winet-s.md)2, by the owner on Ethernet; no Modbus proxy, no other poller |

## Settings read

Export limit **0 W with feed-in limitation on** (13087 = 0xAA), where the first reading held
10000 W. EMS mode 0 (self-consumption). Site import limit 43.47 kW ([32998](../entities/register-32998.md)),
the value [ra1k-0](../entities/installation-ra1k-0.md)'s SH20T reads.

## Capability test

Run 0 on 2026-11-21 (block schema 2), then 39 runs from 2026-11-30, each skipping what an earlier
one established. The final outcome is **4, a scale finding**, carried from run 0. **Every run put back
everything it wrote** (44 settings in the full runs); through the dongle the restore is not read back,
because its readback is a stale cache.

Watched, the behavioural leg, which a dongle cannot spoil:

| Check | Run | Before | During | After |
| --- | --- | --- | --- | --- |
| [PV generation cut](../entities/register-31211.md) | 0, 2026-11-21 | 1344 W | 1 W | 1338 W |
| Forced startup at a low battery (13017) | 1, 2026-11-30 | Standby | out of Standby after 52 s, running after 166 s | Standby 12 s after 0x55 |
| [Site import limit](../entities/register-32998.md), 1190 W | 2, 2026-12-01 | 1787 W | 1021 W | 1798 W |
| Forced charge, 1250 W | 6, 2026-12-01 | 0 W | 1250 W | 0 W |
| Discharge windows away from now | 27, 2026-12-02 | 549.5 W | 0 W | 628 W |

- **Forced discharge did not act** in the two runs that measured it with the current check. On
  2026-12-02 at 09:13 (SoC 21.8 %, PV 2331 W) the battery kept **charging** 2299 W under a 1250 W
  discharge command, and at 11:06 it stayed at 0 W, in a run whose SoC (100 %) and ceiling
  (15000 W) read like a dongle's placeholders. The forced charge acted in the same family of runs.
  Whether P038 ignores a forced discharge, or the dongle did not forward it, is
  [open](../queries/does-p038-ignore-a-forced-discharge.md). Run 0's older check called the same
  pattern "wrong direction"; that revision is retired.
- **Write paths taken**: backup mode (13075), load control (13011, 13002), weekend discharge enable
  (33179), EMS modes 2, 3 and 4.
- **Upper bounds refused with 0x04**: 13059 at 51 % (minimum SoC, whose maximum is 50 %), 13058 at 101 %, 33047
  and 33048 at 15100 W, and [13052](../entities/register-13052.md) at 15100 W, each over the test's
  15000 W bound. Read in run 0 and run 19.
- **The forced-charging window**: [33209](../entities/register-33209.md), the days (protocol 33208),
  refused a write of 1 with 0x04 in all 27 attempts. Through a dongle 0x04 settles nothing
  ([a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md)).
- **Charge ceiling**: could not tell, the battery too low to put the ceiling under it.
- **Export limit** effect: not run, no export to cap at 9.4 %.

### The scale finding is the run's own arithmetic

Leg B on [13074](../entities/register-13074.md) reads "two points, wrong slope", implicating the
device: 900 W written, the raw word 90 read back where the specification expects 900. But the
export-scale probe was **not determined** (13074 held 0 W, and every word that would tell the
firmwares apart is a new limit to one of them), so the run wrote the word **divided by ten**: 90.
Reading 90 back through a WiNet-S2 is the dongle's echo or a 1:1 register, and neither is a decade
error in the device. The same artifact as swo14's export check ([13074](../entities/register-13074.md)).
P038's write scale stays **unmeasured**. The test now records such a readback as *could not tell*,
and folding this document again gives outcome 3 (`tests/test_capability_ledger.py`).

## Readings checks

23483 observations from 2026-11-21 to 2026-12-07, every check matched where it could be judged:
power balance 0.924, battery V×I 0.997, the meter's phases add up, daily counters reset at midnight,
lifetime counters never fall. The export counters could not be judged (no kWh exported). 13000 read
0x1400 Standby, 0x1600 Starting and 0x8100, the dongle's code for 0x0080
([register 13000](../entities/register-13000.md)). MPPT3 and MPPT4 carry no string.

## What the owner reports

- Writes of the forced-charging schedule "go through only partially", sometimes with "Modbus
  Exception 0x04 for function code 0x06". On 0.1.65 those controls were offered on every firmware;
  from 0.1.66 they are offered only where a window was watched, which no SH-T firmware has
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`, `CONFIRMED_ON_FIRMWARE`).
- EMS mode "External EMS" falls back to self-consumption after a while. Not measured here; see
  [the V1.1.17 registers](../queries/what-do-the-v1-1-17-only-registers-read.md), where 13080 is
  documented as an external-EMS heartbeat.
