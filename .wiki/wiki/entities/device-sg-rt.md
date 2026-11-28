---
type: entity
title: SG-RT string inverters
tags: [inverter, sg-rt, beryl-s, three-phase, string-inverter]
created: '2026-11-13'
---

# SG-RT string inverters

The three-phase PV-only inverters, SG10RT and its siblings, on firmware family `BERYL-S`. Two
diagnoses in the corpus, both through the inverter's own [WiNet-S](device-winet-s.md): an anonymous
SG10RT at dusk ([anon-05631532143](../sources/sg10rt-3p-anonymous-anon-05631532143-summary.md)) and
[nicklas-la](installation-nicklas-la.md)'s SG15RT at night
([anon-40465845536](../sources/sg15rt-3p-nicklas-la-anon-40465845536-summary.md)). The map the
integration reads is the protocol document's, `src/sungrow_modbus/string_inverter/registers.py`,
the same as for the [SG-RS](device-sg-rs.md).

## What is established

- **The SG10RT's type code is `0x2433`, the SG15RT's `0x2435`**, both three phase 3P4L, unit 1,
  both on ARM `LCD_BERYL-S_V11_V01_A` and DSP `MDSP_BERYL-S_V11_V01_A`. No inverter firmware string
  was read on either, so no firmware page.
- **The read block answers through the dongle** on both, as on the SG-RS: input 4950-5229 and 7013-7032,
  holding 5000-5049 (holding 5020 unread), with the serial blanked.
- **Two MPPTs carry voltage on the SG10RT**; MPPT3 to MPPT12 read 0, which matches the tracker
  count the integration holds for the model. The SG15RT, read at night, shows nothing: every
  tracker read 0, so its count of 2 in `MPPT_COUNTS` is unmeasured.
- **Holding 5007 / 5008 read `0xAA` / 100.0 % on the SG10RT**, the power limitation switched on at
  full power, as on the SG-RS. **The SG15RT reads `0xAA` / 110.0 %**: switched on, at the value the
  inverter is said to reset 5008 to while the switch is off.
- **The meter block reads 0**, and says nothing about a meter
  ([zero means absent](../concepts/zero-means-absent.md)).

Both read with 0 A on every MPPT and phase, one at dusk and one at night: nothing yet shows how
the currents or the per-string block (7013-7032) read under load.
