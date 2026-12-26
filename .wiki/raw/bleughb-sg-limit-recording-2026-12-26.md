# bleughb's SG5.0RS pair: the power limitation under the owner's automation, 2026-12-26

Extracted at ingest from two Home Assistant diagnostics downloads posted to issue #786 on 2026-12-26 by
bleughb (03:53 and 03:56 UTC), whose `data.diagnosis` sections are committed as
`device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-91627862515-2.json` ("North") and
`device-diagnosis/results/string_inverter/sg5-0rs-1p-bleughb-anon-85541281016-2.json` ("South"). The
downloads' `recording` sections are not committed; the rows below are copied from them. The owner's words:
"working in power limiting mode to reduce power being sent to the grid".

## South (anon-85541281016): the integration's recording, 2026-12-17 22:01 to 2026-12-26 03:42 UTC

792 raw dumps, one every 15 minutes, 199 samples. Holding 5007 (register 5008, the setting, 0.1 %) read
1000 in every dump until 2026-12-26 01:42 UTC; holding 5006 (register 5007, the switch) read 170 (0xAA, on)
throughout. Input 5030 is register 5031 (output, W), input 5016 register 5017 (DC, W), input 5037 register
5038 (work state). Rated 5000 W.

| UTC (2026-12-26) | Setting | Its share of 5000 W | Output | DC | Work state |
| --- | --- | --- | --- | --- | --- |
| 01:27 | 100.0 % | 5000 W | 5035 W | 5405 W | 0 (run) |
| 01:42 | 92.0 % | 4600 W | 4788 W | 5167 W | 33280 (0x8200, dispatch run) |
| 01:57 | 100.0 % | 5000 W | 4776 W | 5133 W | 0 |
| 02:57 | 65.0 % | 3250 W | 3246 W | 3543 W | 33280 |
| 03:12 | 60.0 % | 3000 W | 3047 W | 3342 W | 33280 |
| 03:27 | 17.0 % | 850 W | 882 W | 1071 W | 33280 |
| 03:42 | 23.0 % | 1150 W | 1117 W | 1282 W | 33280 |

The South diagnosis itself, 03:55:16 UTC: setting 38.0 %, output 2999 W, DC 3333 W, work state 33280.

## North (anon-91627862515): the SG capability test, 03:47 and 03:49 UTC

Both runs with leave for the power limitation checks only. Snapshot: switch 170, setting 230 (23.0 %).

| Run | Readback | Limit written | Output before | Output after | Verdict |
| --- | --- | --- | --- | --- | --- |
| 03:47:43 | 900 written, 900 read | 11.2 % (560 W) | 1119 W | 1353 W | nothing measurable happened |
| 03:49:10 | 900 written, 900 read | 12.5 % (625 W) | 1250 W | 1073 W | could not tell |

The setting was put back to 230 both times. The North diagnosis, 03:51:39 UTC: setting 26.0 %, output
1334 W, work state 33280.
