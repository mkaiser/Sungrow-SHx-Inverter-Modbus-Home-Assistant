---
type: concept
title: Interactive diagnosis
tags: [diagnosis, dashboard, ihomemanager, sg, microinverter, export-limit]
created: '2026-12-28'
---

# Interactive diagnosis

Some questions no register answers alone: what unit a register counts in,
which register holds a setting, or whether one register is worked out from another. An **interactive diagnosis step** answers
them with a change whose cause is known: the owner changes one setting in
iSolarCloud and types the value the app shows, while Home Assistant reads the
step's watched registers every 10 s for up to 10 minutes
(`src/sungrow_modbus/interactive_diagnosis.py`,
`custom_components/sungrow_modbus/interactive_diagnosis.py`).

- **Read only**: no leave, no snapshot, no restore. Refused while a diagnosis
  runs or a test holds the entry's writes, since their writes would read as
  the owner's change; each refusal is a key of `strings.json`'s exceptions
  (`REFUSALS`), which the card shows in the reader's language. It never
  pauses polling.
- **One read per register space**: a step's watches in input and holding registers are two reads a tick
  (`Step.spans`). A refused read leaves out only its own fields, never as None, and the run names them
  (`refused_fields`, section schema 2); a timeout in either makes the tick a gap.
- **A timeout is a gap, an exception response is `refused`**
  ([a failed read is not a refusal](failed-read-is-not-refusal.md)); after a
  gap the next read waits by the contention back-off
  ([contention](contention.md)), and four gaps in a row end the run as `lost`.
- **The typed value is the one part from a person**, kept in the run as
  `typed`, beside the readings it explains (`device-diagnosis/reference.md`,
  schema 35).
- **The verdict is the step's judge, the readings decide**: a run keeps
  `before`, `after` and every change with its second, so a judge found wrong
  is corrected at ingest.
- **A single matching reading is not a finding.** The iHomeManager step judges
  "8029 follows the ratio" only when the ratio changed during the run.

## The steps

| Step | Device | Watches | Asks | Answers |
| --- | --- | --- | --- | --- |
| `ihomemanager_feed_in_limit` | [iHomeManager](../entities/device-ihomemanager.md) | 8028, 8029, 8031 | PV array in kWp | whether 8029 is 8031 times the array, and whether 8028 reports the app's switch |
| `string_inverter_export_limit` | [SG-RT](../entities/device-sg-rt.md) | holding 5010, 5011, 5015 | the limit in kW | the unit of 5011 (devices-wanted item 15) |
| `micro_inverter_power_limit` | [S1600S](../entities/device-s1600s.md) | input 5506, 5509; holding 31204, 31206 | the limit in W | whether 5509 and the setting 31206 hold the limit and in what unit, and whether 5506 and the switch 31204 follow the app (devices-wanted item 19) |

A microinverter's entry has no capability test, so its runner reads over the entry's unit and files its runs under the firmware text read at setup (`custom_components/sungrow_modbus/interactive_diagnosis.py`, `async_setup`).

No run on hardware yet.
