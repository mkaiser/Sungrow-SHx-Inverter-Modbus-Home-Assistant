---
type: source
title: sg15rt-p2-3p-kev-wegn-anon-53567807193.json
source_path: ../device-diagnosis/results/string_inverter/sg15rt-p2-3p-kev-wegn-anon-53567807193.json
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - diagnosis
  - string-inverter
  - sg15rt-p2
  - beryl-s
  - kev-wegn
  - winet
  - capability-test
---

# SG15RT-P2, kev-wegn, through a WiNet-S2, with 19 extended-test runs

The first P2 model read here. A Home Assistant diagnostics download posted on #786 (2026-12-12); its
`data.diagnosis` section is committed unchanged as
`device-diagnosis/results/string_inverter/sg15rt-p2-3p-kev-wegn-anon-53567807193.json`. Read 2026-12-12 at
09:36 UTC through a **WiNet-S2** (the owner corrected *WiNet-S*), port 502, unit 1, with nothing else polling. The
download's 26-hour recording is not part of the committed section.

- **Type code `0x2445`**, firmware `LCD_BERYL-S_V11_V01_A` / `MDSP_BERYL-S_V11_V01_A`, the same family words
  as the SG15RT's ([SG-RT](../entities/device-sg-rt.md)). The live block from 5003 answered as the RT's map has it:
  2910 kWh total, 1255 W of DC on MPPT1 and MPPT2, MPPT3 at 0 V, three phases at 233-235 V.
- **Holding 5007 and 5008, the power limitation's switch and setting, are refused with 0x04**, on all 19 runs
  of the extended test from 2026-12-11 07:51 to 2026-12-12 08:41 UTC, and so the integration showed the
  limitation and start/stop unavailable (`reported_unavailable`). Through a dongle a 0x04 alone settles nothing
  ([busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md)), but nothing else polled, and 19 of 19
  is not a busy moment: a refusal of this model or of the WiNet-S2, which a cable read would tell apart.
- **Nothing was written**: both consented checks were *not run* for want of a snapshot, and start/stop was
  not consented. The owner read it as "refused the writes"; none was sent.
- **Auto repeat started a run every hour or so for 26 hours** for checks that could not run: a skipped check
  counted as no try (`tried: false`), so `documented_ledger.MAX_ATTEMPTS` never ended the wait. Fixed: a
  control whose read the device refused now makes the check a try (`capability_test/documented.py`,
  `_check`; `tests/test_sg_capability_test.py`).
- mDNS heard the WiNet-S2 announce this SG (port 516 in its record), a WiNet-S with an SH10RT-20, and an
  iHomeManager on port 502, which the owner names as the site's EMS
  ([its diagnosis](ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).

Installation: [kev-wegn](../entities/installation-kev-wegn.md).
