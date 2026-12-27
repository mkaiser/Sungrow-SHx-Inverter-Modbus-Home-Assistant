---
type: source
title: sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485.json
source_path: ../device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485.json
ingested: '2026-12-27'
created: '2026-12-27'
tags:
  - diagnosis
  - sh25t
  - pearl-h-b000-v000-p071
  - rs485
  - sbh400
  - capability-test
  - recording
---

# SH25T on P071, Oliver Graf, over RS485, third reading: the extended test in sunshine, with a recording

Read 2026-12-27 at 13:27 UTC by the integration's own diagnosis (schema 34; integration 1.0.9, the owner says) with this entry's polling
held off, followed by one capability-test run at 13:37 UTC; posted in #786 by oligraf as a gzipped download (6.6 MB of
JSON; the committed file is the decompressed document, byte for byte). The third reading of
[oliver-graf](../entities/installation-oliver-graf.md)'s inverter, and the first whose file name says `rs485`: the
transport question has that answer now. Source:
`device-diagnosis/results/inverter/sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-rs485.json`.

| | |
| --- | --- |
| Model | [SH25T](../entities/device-sh-t.md), type code `0x0E28` |
| Stand-in serial | `anon-11291759090` |
| Firmware | [`PEARL-H_B000.V000.P071`](../entities/firmware-pearl-h-b000-v000-p071.md), version 1 `PEARL-H_01011.01.45`; battery `SBHBCU-S_22011.04.11`; a WiNet-S2 `P033` fitted, not in the path |
| Transport | RS485 through a Waveshare gateway (owner: `rs485`, proxy `yes`); measured: 6100 answered, so the verdict reads *direct*, as RS485 does. The YAML package and a heating-rod controller poll beside it (owner) |
| Battery | [SBH400](../entities/device-sbh-battery.md), 40.55 kWh, at 60.0 %, SoH 99 %, eight modules read at unit 200 |
| At the time | PV 13.8 kW on three trackers, exporting about 9.7 kW, running state `0x8100` |
| Export limit | on (13087 = 0xAA), 17900 W held, bounds 0-29920 W; 13088 reads 59.8 % |
| Battery limits | 33047 = 1500 W, 33048 = 19910 W |
| Backup mode | on, reserve 40 % |

Every block answered, 3 of 3 rounds; 2612-2659 did not answer the register dump, as on every SH-T.

## The capability test

One run, outcome 3, every setting left as found. With the battery at 60 % and the house exporting, it is the run item
14 of `device-diagnosis/devices-wanted.md` asked for.

- **The forced discharge acts over RS485**: 1249 W for 1250 W asked, from a battery charging 1501 W, and back to
  charging 1497 W after. **So does the forced charge**: 1249.5 W for 1250 W, from a battery charging at its 1500 W
  limit, 1498 W after. Neither started from a discharging battery, which is the case that stood at 0 W for 28 s in the
  [second reading](sh25t-b000v000p071-3p-oliver-graf-anon-11291759090-battery-sbh400-meter-direct-lan-2-summary.md).
- **The export limit: export fell from 9740 W to 1253 W under a 1250 W cap**, and was 6972 W after. *Could not tell*,
  because the house was 2768 W different afterwards; the cap itself sat within 3 W.
- **The feed-in ratio write works on P071**: [13088](../entities/register-13074.md) held 59.8 %, took 69.8 % and read
  it back, and 13074 followed from 17900 W to 20890 W (20884 W is 69.8 % of its 29920 W maximum); both put back.
- **The PV cut**: 4454 W, 3 W, 2828 W. **The global MPP scan**: tracker 2 from 656 V to 323 V after
  [30230](../entities/register-30230.md) = 0xAA; P071 joins `CONFIRMED_ON_FIRMWARE` for the scan
  (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).
- Stored as written and read over the cable: 13059, 13058, 13100, 33047, 33048, 13074 (600 for 600 W, the held 17900
  accepted written back) and 13052.
- Upper bounds: 13059 refused 51 %, 13058 101 %, and 33048 refused 29660 W over 29560 W; **33047 stored 13697 W over
  its 13597 W maximum, and 13052 took 13697 W and stored 13690 W**, as in the second reading.
- **The charge window refuses**: 33209 by 0x06 and 0x10, and 33215-33219, as before.
- Not run: the site import limit (PV covered the forced charge, so nothing was drawn from the grid), the EMS heartbeat
  (the battery was charging already), the export cap under a discharge (PV alone exported 9.9 kW), the discharge
  windows (not discharging), a restart (not asked for).

## The recording and the plausibility checks

The download carries a recording from 2026-12-25 07:50 UTC to 2026-12-27 13:26 UTC: 3164 samples a minute apart and
57 hourly dumps. The running state is `0x8100` in every full record. The plausibility checks over the same days match
on 20 of 26; the **power balance reads *could not tell*, median ratio 0.790**, which is this house's wiring: the large
loads are not on the backup output (owner's comment), and a heating rod draws beside it.

## What it settles

- The forced charge and discharge at the power asked on P071 without a dongle; the export limit held to the watt but
  is not judged on a day this changeable.
- 13088 as a write path on a second firmware, the first SH-T (item 20 of the wanted list).
- A global MPP scan watched on P071.
