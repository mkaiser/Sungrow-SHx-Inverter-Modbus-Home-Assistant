---
type: source
title: sg15rt-3p-nicklas-la-anon-40465845536-6.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-6.json
ingested: '2026-12-18'
created: '2026-12-18'
tags: [diagnosis, sg15rt, beryl-s, nicklas-la, winet_lan, capability-test, power-limitation]
---

# SG15RT, anon-40465845536, nicklas-la, the first download with the kept runs

The `data.diagnosis` section of a Home Assistant diagnostics download from 0.1.75, taken 2026-12-16 at 13:58 UTC and
posted to issue #786 ([the post](github-786-808-2026-12-14-to-16-summary.md)), committed unchanged as
`device-diagnosis/results/string_inverter/sg15rt-3p-nicklas-la-anon-40465845536-6.json`. No register dump and no
block read test, as every download. The first of this SG's downloads to carry the kept extended-test runs
(`sg_capability_test`): up to 0.1.68 a download left them out
([the 2026-12-08 recording](nicklas-la-sg15rt-recording-2026-12-08-summary.md)).

| | |
| --- | --- |
| Installation | [nicklas-la](../entities/installation-nicklas-la.md) |
| Model | [SG15RT](../entities/device-sg-rt.md), type code `0x2435`, 15000 W rated |
| Firmware | ARM `LCD_BERYL-S_V11_V01_A`, DSP `MDSP_BERYL-S_V11_V01_A` |
| Transport | a [WiNet-S](../entities/device-winet-s.md) on Ethernet (owner), Modbus TCP 502, unit 1 |

## The power limitation obeyed once: the first watched on an SG

Thirteen runs from 2026-11-30 to 2026-12-16, each with leave for the power limitation (holding 5007 / 5008), none
for start/stop. The one that could judge: **2026-12-04 09:12 UTC, 627 W before, a limit of 2.1 % (315 W), 295 W
after**, the output back once the limit came off: "the inverter did as it was told". That is the effect check
established (`checks.power_limitation_effect.established`), and the readback matched on ten runs (switch 0xAA held,
setting 900 read back as written). Every run put the setting back to 1100; nothing was left changed.

The other runs could not tell: the inverter not running (work state 0x1400 or 0x1600), or making 1 to 83 W, under the
floor of 600 W (`_lowest_output` in `src/sungrow_modbus/string_inverter/capability_test.py`: 400 W, or twice the lowest
limit of 2 % of 15 kW, whichever is more; 600 W is the 4 % the owner names).

## What the owner saw on 2026-12-16

The run of 08:31 UTC found **12 W** and finished: too little to judge, and nothing else open, since the effect was
established on 12-04 and start/stop has no leave. So the test had nothing left to do, which the run itself does not
say: its step reads "could not tell". No code fault; the owner needs the answer, not a fix.
