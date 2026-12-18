---
type: source
title: sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan.json
source_path: ../device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan.json
ingested: '2026-12-18'
created: '2026-12-18'
tags:
  - diagnosis
  - sh10rt-v112
  - sapphire-h-b001-v000-p023
  - ulfben
  - direct_lan
  - cluster
  - capability-test
  - register-32998
---

# SH10RT-V112, B001.V000.P023, ulfben, cluster master over the cable

Read 2026-12-16 at 15:00 UTC with the standalone diagnosis (schema 33), with a capability test ended at 15:25 UTC,
posted to issue #786 ([the post](github-786-808-2026-12-14-to-16-summary.md)). Source:
`device-diagnosis/results/inverter/sh10rt-v112-b001v000p023-3p-ulfben-anon-35703533520-battery-sbr256-meter-direct-lan.json`.
The owner also attached the run on its own (`20261216-151835-capability_test.json`, schema 2): it is the same run as
the document's `capability_test.runs[0]`, conditions, readbacks and effects equal, so it is not committed twice.

| | |
| --- | --- |
| Installation | [ulfben](../entities/installation-ulfben.md) |
| Model | [SH10RT-V112](../entities/device-sh-rt.md), type code `0x0E0F`, 10000 W rated |
| Stand-in serial | `anon-35703533520` |
| Inverter firmware | [`SAPPHIRE-H_B001.V000.P023`](../entities/firmware-sapphire-h-b001-v000-p023.md); the owner reports version 1 `01011.95.14` on both inverters |
| Battery | [SBR256](../entities/device-sbr-battery.md), eight modules at unit 200, 25.6 kWh, SoH 97 %, BCU `SBRBCU-S_22011.01.30` |
| Communication module | `WINET-SV200.001.00.P045`, fitted but not in the path |
| Transport (owner) | unsure |
| Transport (measured) | direct to the inverter's LAN port; register 6100 answered |
| Other pollers (owner) | none: evcc and the YAML package stopped for the run |
| Cluster mode | [33500](../entities/register-33500.md) reads 0xAA, 33501 reads 160 (master), 33502 reads 2: **the master of a two-inverter cluster**; the slave at unit 2 has no battery and no meter, by the owner |
| At the time | after dark: PV 0 W, 873 W of load, SoC 56.9 %, backup mode on (13075 0xAA) with a 15 % reserve, feed-in limitation on (13087 0xAA) at 11000 W |

Every component answered; all 39 blocks answered in the block read test, none intermittent and no reconnects. All
eight modules' cells read over the cable, spread 6.3 mV.

## The site import limit is ignored, a third cluster master

The `--import-limit` check, the charge commanded through 13050 and 13051 by the test itself: a **1330 W cap left
import at 1958.5 → 1965.5 → 1962 W**, "nothing measurable happened", the word read back. The range words answered
as everywhere: 0 and 5001 refused with 0x04, 5000 taken ([register 32998](../entities/register-32998.md)). The
forced charge itself obeyed (below), and the battery sat at 56.9 % against a 3 % floor. This settles what the
[query](../queries/does-the-import-limit-hold-during-a-forced-charge.md) asked of ulfben's plant: the firmware is
P023, the charge was the test's own through 13050 and 13051, and nothing else polled.

## The export limit did not move export either

Feed-in limitation on, a 1250 W cap against 2539.5 W of export made by a manufactured 3320 W discharge: 2539.5 →
2540.5 → 2531.5 W. The third cluster master where it fails under a manufactured discharge, after fwitten's on
P023 and swo14's ([register 13074](../entities/register-13074.md)). 13074's write scale was probed: **×10** (the held 11000 written
back refused 0x04 three times), as on every B001 firmware; the readback at 600 W matched.

## Capability test (outcome 3)

- **Nine of nine readbacks matched**: 13059, 13058, 13100, 33047, 33048, 13074, 13052, 33149, 33150.
- **Forced charge** at 1250 W: battery charge power -713.5 → 1249 → -824.5 W (it was discharging before and after).
  **Forced discharge** at 1250 W: 736 → 1250 → 650 W. Both "the inverter did as it was told".
- **Site import limit** and **export limit**: nothing measurable (above).
- **EMS modes** 2, 3 and 4 taken; backup mode (13075), load control (13011, 13002) took their own words.
- **Upper bounds**: 13059 refuses 51 % and 13058 refuses 101 % with 0x04; 33047, 33048 and 13052 store 10100 W and
  33149, 33150 store 1010 W, above the run's maxima, as at firetribe.
- **Restored**: everything already original (17 fields), nothing written back.
- **Not measured**: the charge ceiling (not charging), the PV cut (no leave), both start thresholds (3319 W through
  the battery), the weekend discharge enable and the second charge window (no leave), and no restart (not asked).
