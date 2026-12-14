# Sungrow's SG protocol V1.1.58 and V1.1.85

What Sungrow's string inverter protocol says past V1.1.53, the version the SG
map (`src/sungrow_modbus/string_inverter/registers.py`) was built from, read on
2026-12-14 for T-193 (SG protocol V1.1.58). Every number is a register number,
as the documents print them.

- **V1.1.58** (2023-09-11), *Communication Protocol of PV Grid-Connected String
  Inverters*, English. The maintainer's copy is named
  `Modbus_Register_Protokoll_SG_50_-110_V1.1.58_EN.pdf`; where it came from is
  not recorded, and no public copy was found under that name.
- **V1.1.85** (2026-03-27), *户用及工商业光伏并网逆变器通信协议* (communication
  protocol of residential and C&I PV grid-connected inverters), Chinese, 35
  pages, classification public. Served by Sungrow at
  `info-support.sungrowpower.com/general-material/d07bb8ab-df8b-4764-ace0-8117371efbba.pdf`.
  Its cover forbids spreading, copying or uploading it to public platforms.

Both stay in the maintainer's `~/.claude/sungrow/manuals/`, never in this
repository; this is the record of what they say.

## Change log since V1.1.53

| Version | Date | Change |
| --- | --- | --- |
| V1.1.54 | 2023-02-22 | fault codes 1200-1295; 087 renamed Electric Arc Fault |
| V1.1.55 | 2023-05-05 | SG3.0/4.0/5.0/6.0/8.0/9.0/10RS-L |
| V1.1.56 | 2023-05-15 | SG15/20/25CX-P2-LV |
| V1.1.57 | 2023-06-27 | SG320HX-20, SG350HX-20 |
| V1.1.58 | 2023-09-11 | SG200HX-US |
| V1.1.59-77 | — | not in V1.1.85's log, which starts at V1.1.78 |
| V1.1.78 | 2024-09-14 | the utility (ground-mount) string products and their points deleted; power-regulation usage notes added |
| V1.1.79 | 2025-02-05 | SG150CX limit ranges |
| V1.1.80 | 2025-02-27 | system requirements |
| V1.1.81 | 2025-06-27 | SG100CX-P2-CN |
| V1.1.82 | 2025-09-03 | SG125CX-P3; fault codes 681, 1328 |
| V1.1.83 | 2025-09-10 | SG-RS-L2 series; meter points (phase A/B/C power, daily and total export, daily and total import) and the export limit (switch, value, ratio) |
| V1.1.84 | 2025-12-10 | SG-RS-L2 models updated |
| V1.1.85 | 2026-03-27 | SG110CX-P3-CN (and an "A" variant), SG100CX-P3-CN (and "A"), SG80CX-P3, SG110CX-P3 |

## Registers

V1.1.58 differs from V1.1.53 in its validity notes only: the new models are
added to the lists under 5011-5020, 5035, 5041-5043, the Q(P) and Q(U)
curves, 5150 and the string currents. No register is added or removed.

V1.1.85 against V1.1.58: 7037-7044 (strings 25-32), 5194-5199 and holding
32569/32570 (quick and swift grid dispatch, HX only) are gone with the
utility models; nothing else is added or removed. Two points matter to the map:

- **Input 5083-5100, the meter block** (meter power 5083 S32 1 W; phase A, B,
  C power 5085, 5087, 5089 S32; load power 5091 S32; daily and total export
  5093, 5095 U32 0.1 kWh; daily and total import 5097, 5099 U32 0.1 kWh) is
  documented for SG2.0-10RS, SG-RS-L2, SG3.0-25RT and SG3.0-25RT-P2, "only
  where a smart meter is wired to the inverter for the export limit", and
  "not supported by Logger1000". Every address, type and scale matches the map.
- **Holding 5010 (export limit switch, 0xAA enable, 0x55 disable), 5011
  (export limit value, 0 to rated active power, 0.01 kW) and 5015 (export
  limit ratio, 0-1000, 0.1 %)**, for the same models and with the same meter
  condition; 5011 and 5015 can be set only with 5010 enabled, which is the
  default. V1.1.58 documents 5010-5015 for the KTL-M series, with 5011 in
  "0-rated active power" and no unit printed. The map reads none of them.
  Section 3.1 tells the export limit (at the grid connection point, needs the
  meter) apart from the power limitation 5008/5039 (at the inverter's output).

## Type codes

V1.1.58's Appendix 5 and V1.1.85's Appendix 1 give 139 codes the map lacked,
now in `MODELS` and `MPPT_COUNTS`. Naming that differs between them:

- 0x2430-0x243D, the RT codes, are listed in V1.1.85 both as SG..RT and as
  SG..RT-20; a separate table, "SG3.0~25RT (Australian)", gives the same
  models new codes 0x247D-0x2489.
- 0x2607-0x2609 are listed both as SG6.0/8.0/10RS and as SG6.0/8.0/10RS-CN.
- 0x2C12 is SG100CX and SG100CX-JP in V1.1.58; V1.1.85 calls it SG100CX-JP
  and gives SG100CX 0x2C05.
- 0x0138 is SG80KTL and SG80KTL-20.
- SG333HX and SG350HX-US are listed twice, with 12 and with 16 trackers; the
  map has 12.
