---
type: source
title: ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502.json
source_path: ../device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502.json
ingested: '2026-12-13'
created: '2026-12-13'
tags:
  - diagnosis
  - ihomemanager
  - kev-wegn
  - capability-test
---

# iHomeManager, SV930.001.00.P023, kev-wegn, port 502, with six extended-test runs

The third iHomeManager read here, and the first on port 502 and the first with a capability test. A Home
Assistant diagnostics download posted on #786 (2026-12-12); its `data.diagnosis` section is committed unchanged
as `device-diagnosis/results/ihomemanager/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502.json`.
Read 2026-12-11 at 12:54 UTC, unit 247, with evcc (its usual poller) switched off. It manages an SH10RT-20 with a
BYD 12.8 kWh battery and an SG15RT-P2 (the owner's comment).

| Reading | Register | Value |
| --- | --- | --- |
| connected devices / in fault | 8005 / 8006 | 2 / 0 |
| total rated power / battery capacity | 8145 / 8147 | 25.0 kW / 12.8 kWh |
| inverters / grid / load / battery | 8155 / 8157 / 8159 / 8161 | 0.98 / 0.27 / 1.25 / -1.78 kW |
| feed-in limitation / ratio | 8028 / 8031 | 0x55 (off) / 0.0 % |
| active power limitation / ratio | 8051 / 8052 | 0 / 0x7FFF |
| EMS mode / command | 8024 / 8025 | 1 / 0xCC |

## What it settles

- **8157 is positive on import on a third unit**: 0.98 kW of inverters and 0.27 kW of grid make the 1.25 kW of
  load. The six runs' before-states agree (2.39 kW of grid for 2.33 kW of load at 06:52 UTC, with the inverters
  at -0.02 kW).
- **8145 counts only the inverters that answer**: 10.0 kW on the runs at 06:52 and 07:23 UTC, 25.0 kW from
  08:24 on, when the SG15RT-P2 had woken (10 + 15 kW).
- **The masked texts are the managed inverters' serials, one slot each**: 8645 (six registers) holds the
  SH10RT-20's and 8658 the SG15RT-P2's, by their stand-ins (`masked_text`), which are the ones the dongles
  announce for the same inverters over mDNS in the [SG's diagnosis](sg15rt-p2-3p-kev-wegn-anon-53567807193-summary.md).
- **8031 refuses writes while 8028 is off**: the readback's write of 1000 (100.0 %) was refused with 0x04 on all
  six runs, and so was the restore's write of its own 0, which then read back unchanged (restored, nothing
  changed). Direct on the iHomeManager's own port, so the refusal is the device's answer. Whether 8031 takes a
  write with 8028 on is the export check's question, which never ran: the house did not export 1 kW in any run.
- **8051 = 0 and 8052 = 0x7FFF on a third unit**, so the active limitation is left out again ("no safe value").

## Against the code

- The extended test is right to refuse nothing more: no value went in, nothing was left changed (code 3).
- **The refused readback was written again on every run** after its third try, because each run was started for
  the export check, still waiting for daylight. Fixed: a run leaves out a check tried `MAX_ATTEMPTS` times in vain
  (`documented_ledger.given_up`, `Options.futile`; `tests/test_sg_capability_test.py`).
- Whether to write 8031 with 8028 lifted, as the hybrid lifts 13087 for 13074, is left to a run that exports.

Installation: [kev-wegn](../entities/installation-kev-wegn.md). Device: [iHomeManager](../entities/device-ihomemanager.md).
