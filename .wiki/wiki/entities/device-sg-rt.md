---
type: entity
title: SG-RT string inverters
tags: [inverter, sg-rt, beryl-s, three-phase, string-inverter]
created: '2026-11-13'
---

# SG-RT string inverters

The three-phase PV-only inverters, SG10RT and its siblings, on firmware family `BERYL-S`. Three
machines in the corpus, each through its own [WiNet-S](device-winet-s.md) or WiNet-S2: [kev-wegn](installation-kev-wegn.md)'s
SG15RT-P2 (below), an anonymous
SG10RT at dusk ([anon-056315](../sources/sg10rt-3p-anonymous-anon-056315-summary.md)) and
[nicklas-la](installation-nicklas-la.md)'s SG15RT at night
([anon-404658](../sources/sg15rt-3p-nicklas-la-anon-404658-summary.md)), read again after
a [recorded sunny day](../sources/nicklas-la-sg15rt-recording-2026-12-03-summary.md). The map the
integration reads is the protocol document's, `src/sungrow_modbus/string_inverter/registers.py`,
the same as for the [SG-RS](device-sg-rs.md).

## What is established

- **The SG10RT's type code is `0x2433`, the SG15RT's `0x2435`**, both three phase 3P4L, unit 1,
  both on ARM `LCD_BERYL-S_V11_V01_A` and DSP `MDSP_BERYL-S_V11_V01_A`. No inverter firmware string
  was read on either, so no firmware page.
- **The read block answers through the dongle** on both, as on the SG-RS: input 4950-5229 and 7013-7032,
  holding 5000-5049 (holding 5020 unread), with the serial blanked.
- **Two MPPTs carry voltage on the SG10RT**; MPPT3 to MPPT12 read 0, which matches the tracker
  count the integration holds for the model. **So do the SG15RT's**, across a recorded sunny day:
  MPPT1 and MPPT2 produce and MPPT3 to MPPT12 read 0 in every sample, which measures its count of 2
  in `MPPT_COUNTS` ([the recording](../sources/nicklas-la-sg15rt-recording-2026-12-03-summary.md)).
- **Holding 5007 / 5008 read `0xAA` / 100.0 % on the SG10RT**, the power limitation switched on at
  full power, as on the SG-RS. **The SG15RT reads `0xAA` / 110.0 %**: switched on, at the value the
  inverter is said to reset 5008 to while the switch is off.
- **Holding 5006, Start/Stop, reads 0xCF on both**, the SG15RT's while its work state (5038) read
  Standby: the word is the last command, not the state ([SG controls](../sources/protocol-controls-sg-ihomemanager-logger-2026-11-28-summary.md)).
- **The SG15RT's 5039 reads 165**, 16.5 kW: 110 % of its 15 kW, the limit 5008 states in kW. Whether 110 %
  is the overload ceiling (5020, "RT Series") or evcc's reset while off is open
  ([SG controls](../sources/protocol-controls-sg-ihomemanager-logger-2026-11-28-summary.md)).
- **The SG10RT has an export limitation set**: 5010 0xAA, 5011 866, 5015 69.9 %. Read as 1 W, 5011 is
  866 W; Sungrow's V1.1.85 gives 5011 a unit of **0.01 kW**, which makes it 8.66 kW. V1.1.58 prints no
  unit. Nor does 5015 settle it: 69.9 % of 10 kW is 6.99 kW, neither reading of 866. Which is right is open until an
  owner names the setting (devices-wanted row 15), which the [interactive diagnosis step](../concepts/interactive-diagnosis.md)
  `string_inverter_export_limit` asks for; `SgExportLimit` maps the three, unpolled
  ([SG V1.1.58 and V1.1.85](../sources/sg-protocol-v1-1-58-and-v1-1-85-summary.md)).
- **The meter block reads 0**, and says nothing about a meter
  ([zero means absent](../concepts/zero-means-absent.md)). V1.1.85 documents 5083-5100 for the RT and
  RT-P2 only where a smart meter is wired to the inverter, and never through a Logger1000
  ([SG V1.1.58 and V1.1.85](../sources/sg-protocol-v1-1-58-and-v1-1-85-summary.md)).

**Under load** (the SG15RT, up to 1058 W): work state run from 07:39 to 14:01 UTC with starting and
standby alternating around sunrise; three phases at equal current, power factor 1.0; in the
per-string block (7013-7032) three words move, 7013, 7015 and 7016, and the rest stay 0, against four
strings on two MPPTs by the owner. Which string each word is, and its scale, are open.

**The power limitation obeys on the SG15RT**, watched once by the extended test through a WiNet-S: on 2026-12-04 at
09:12 UTC a limit of 2.1 % (315 W) took the output from 627 W to 295 W, and it came back once the limit was put back.
Switch 0xAA and setting 900 read back as written on ten runs, and every run put the setting back to 1100
([the runs](../sources/sg15rt-3p-nicklas-la-anon-404658-6-summary.md)). The test limits to half the output from 600 W here (400 W, or twice its lowest limit of 2 % of the
rating) and keeps a confirmation only if the output rises again once the limit is put back
(`src/sungrow_modbus/string_inverter/capability_test.py`). One model on one firmware, and one transport.

**The integration offers the limit as a number there and nowhere else** (`POWER_LIMITATION_CONFIRMED`,
`src/sungrow_modbus/string_inverter/firmware.py`), by type code, ARM and DSP together: the SG10RT reads the same two
strings and nobody has tried it, and the SG15RT-P2, on the same ARM string, refuses 5007 and 5008. Setting it writes the switch on, then the
setting, as the test did. There is no switch beside it: nothing has watched 0x55 (off), and 110 % limits nothing.

## The P2 models have type codes of their own

[kev-wegn](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786#issuecomment-7569339317)'s
SG15RT-P2, through a WiNet-S2, answers type code **`0x2445`**; it was refused at setup as unrecognized up to 0.1.68.
Read since ([the diagnosis](../sources/sg15rt-p2-3p-kev-wegn-anon-535678-summary.md)): firmware
`LCD_BERYL-S_V11_V01_A`, the live block from 5003 as the RT's map has it, MPPT1 and MPPT2 generating and MPPT3 at 0 V,
and **holding 5007 and 5008 refused with 0x04 on 19 runs in 26 hours**, nothing else polling. Whether the P2 or
the WiNet-S2 refuses them waits for a cable read. Sungrow's SG protocol V1.1.53, Appendix 5
([where it is](../queries/where-are-sungrows-documents.md)), lists the same code, and gives every model below two MPPTs:

| Model | RT | RT-P2 |
| --- | --- | --- |
| SG3.0 | `0x243D` | `0x244D` |
| SG4.0 | `0x243E` | `0x244E` |
| SG5.0 | `0x2430` | `0x2440` |
| SG6.0 | `0x2431` | `0x2441` |
| SG7.0 | `0x243C` | `0x244C` |
| SG8.0 | `0x2432` | `0x2442` |
| SG10 | `0x2433` | `0x2443` |
| SG12 | `0x2434` | `0x2444` |
| SG15 | `0x2435` | `0x2445` |
| SG17 | `0x2436` | `0x2446` |
| SG20 | `0x2437` | `0x2447` |
| SG22 | `0x2438` | not listed |
| SG23 | `0x243B` | `0x244B` |
| SG25 | `0x2439` | `0x2449` |

The integration names every one of them (`MODELS`, `src/sungrow_modbus/string_inverter/registers.py`); up to 0.1.68 it
refused the P2 column and SG17RT, SG22RT, SG23RT and SG25RT. That a P2 answers the same input registers is measured on
one SG15RT-P2; the power limitation's holding registers are not.

V1.1.85 (2026-03-27) lists the codes above also as SG..RT-20, and gives an Australian RT line codes of its own:
SG5.0RT `0x247D`, SG6.0RT `0x247E`, SG8.0RT `0x247F`, SG10RT `0x2480` to SG25RT `0x2485` (SG23RT `0x2486`),
SG7.0RT `0x2487`, SG3.0RT `0x2488`, SG4.0RT `0x2489`; the integration names them "(AU)"
([SG V1.1.58 and V1.1.85](../sources/sg-protocol-v1-1-58-and-v1-1-85-summary.md)).
