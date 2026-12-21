---
type: source
title: gerd-wallbox-detach-2026-12-21.md
source_path: raw/gerd-wallbox-detach-2026-12-21.md
ingested: '2026-12-21'
created: '2026-12-21'
tags:
  - wallbox
  - gerd
  - ems
  - standalone
---

# gerd's wallbox, 2026-12-21: detached and attached again over Modbus

At [gerd](../entities/installation-gerd.md)'s over VPN, no car, nobody on site, his Home Assistant's entries disabled.
[Register 33539](../entities/register-33539.md) written over the inverter's cable (P022). Source: `raw/gerd-wallbox-detach-2026-12-21.md`.

| Fact | Evidence |
| --- | --- |
| **33539 takes 161 and 85 over Modbus** (FC 6, one word), read back on a fresh session | 17:53:45, 17:54:01, 17:57:06 |
| **85 detaches the wallbox**: unit 3 through the WiNet-S silent, twice, two minutes apart, while its unit 1 answers | 17:54-17:56 |
| **161 attaches it again**: unit 3 silent 19 s after the write, answering 66 s after it | 17:57-17:58 |
| Nothing else changed, in 33501-33600 or in the wallbox | the diffs at 17:56:30 and 17:58:13 |

## What it means

- The refusal of 2026-11-14 was of the value 160, not of the write
  ([the session](gerd-wallbox-inverter-control-2026-11-14-summary.md)).
- A control in Home Assistant can detach and attach a wallbox, no installer's account needed. Detached, 33539 reads Off
  and unit 3 is silent, the two signs of a wallbox there, so such a control cannot depend on them.
- Not shown: a write with a car charging, 162, a write through the WiNet-S, whether 85 survives a restart, and what
  iSolarCloud shows. Whether a detached wallbox can be controlled is
  [still open](../queries/what-does-a-wallbox-do-without-its-inverter.md).
