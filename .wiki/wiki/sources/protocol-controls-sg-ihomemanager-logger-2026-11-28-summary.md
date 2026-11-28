---
type: source
title: protocol-controls-sg-ihomemanager-logger-2026-11-28.md
source_path: raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md
ingested: '2026-11-28'
created: '2026-11-28'
tags: [specification, string-inverter, ihomemanager, logger, write]
---

# The documented controls of the SG, the iHomeManager and the Logger

`raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`: the holding registers Sungrow's SG protocol
V1.1.58, iHomeManager protocol V1.0.2 and Logger protocol 1.0.2.9 document as writable. **Documented, not
watched**: nothing here has written to any of the three, so every row is the document's claim
([firmware gating](../concepts/firmware-gating.md)). The tests that would watch them are planned
(`plans/inverter/T119-sg-capability-test.md`, `plans/integration/T120-ihomemanager-capability-test.md`,
`plans/integration/T121-logger-capability-test.md`).

| Claim | Evidence | Status |
| --- | --- | --- |
| SG holding 5006 is Start/Stop, 0xCF start and 0xCE stop | V1.1.58 parameter 7 | **every SG diagnosis reads 0xCF**, the SG15RT's in Standby (5038 = 0x1400) too: the last command, not the state |
| SG 5007/5008 are the power limitation switch and setting, 5039 the same limit in 0.1 kW | V1.1.58 parameters 8, 9, 25 | the SG15RT reads 0xAA, 1100 and 165: 110 % of 15 kW |
| SG 5020 is active power overload, valid on the RT series | V1.1.58 parameter 19 | no SG diagnosis reads it |
| SG 5010/5011/5015 are the export limitation | V1.1.58 parameters 11, 12, 16 | the SG10RT reads 0xAA, 866 W, 69.9 %: a site with a limit set |
| SG input 5038 is the work state; 5081-5082 its bits | V1.1.58 appendices 1 and 2 | 5038 decoded by `src/sungrow_modbus/string_inverter/registers.py` |
| iHomeManager 8047 is Start/Stop for the system, 0xCF/0xCE | V1.0.2 table 4 | not read by a diagnosis yet |
| iHomeManager 8028 is 1 on, 0 off | V1.0.2 table 4 | **contradicted**: the unit and evcc's users read 0xAA/0x55 ([iHomeManager](../entities/device-ihomemanager.md)) |
| iHomeManager 8024-8026 run a forced charge or discharge in compulsory mode (5) | V1.0.2 table 4 and section 3.2 | what the 8033 heartbeat does on a lapse is not said |
| The stricter of the feed-in (8031) and active power (8052) limits wins | V1.0.2 section 3.1, note 2 | |
| Logger 8002 switches every inverter behind it, 0 off and 1 on | 1.0.2.9 section 4.2 | no Logger read yet ([Logger](../entities/device-logger.md)) |
| A Logger holding register "supports a single function only" | 1.0.2.9 section 4.2 | whether it reads a command back is unknown |

Where the SG's 110 % comes from is open: evcc's account is that 5008 resets to 110 % while the switch is
off ([evcc cross-reference](cross-reference-evcc-summary.md)), and the SG15RT reads 110 % with the switch on,
which fits the overload ceiling (5020) as well.
