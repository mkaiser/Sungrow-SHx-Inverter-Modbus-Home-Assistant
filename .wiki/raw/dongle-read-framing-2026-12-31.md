# The diagnosis's own comparison of single and block reads: bar12 through its WiNet-S, 2026-12-31

Read only, over a VPN, 22:24-22:34 CET. SH10RT-20, B001.V000.P023, WiNet-S on 502 (WiFi), the stand-in matched
(anon-812576). `probe.py capabilities --dump` from the tree (schema 36, `sungrow_modbus.read_framing`), then the comparison
alone once more against the same dump. No cable reading in this run.

| | the diagnosis | repeated |
| --- | --- | --- |
| Holding words compared | 487 of 487 | 487 of 487 |
| Differ | 9 | the same 9, same words |
| Moved | 5004, 5005, 5038 | 5004, 5005, 5038 |
| Lost | none | none |
| Time | 8 min 35 s, the whole diagnosis | 84 s, the comparison alone |

Differ, block then alone: 31216, 31226, 31227, 33042, 33050 65535/0; 31222 1000/0; 33541 161/0; 33542 2000/0;
33545 160/0. All nine were on the list of 2026-12-19, with the same two words.

The other nine of that day's eighteen agree now. Dump's block and a single read, 2026-12-31: 13080 0, 31204 170, 33145 0,
33146 0, 33210-33214 13, 25, 13, 50, 59. On 2026-12-19 the cable read the same words and the single reads were 300, 85, 300,
4 and five zeros. 33208 and 33209 read 85 and 1 both ways. A block from 33207 and one from 33208 both held the window.

Not measured: the cable at the same time, input registers, a WiNet-S2, what refreshed the nine words in between.
