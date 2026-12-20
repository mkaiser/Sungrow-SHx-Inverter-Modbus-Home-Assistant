---
type: entity
title: S1600S microinverter
tags: [inverter, microinverter, s1600s, unmeasured]
created: '2026-12-20'
---

# S1600S microinverter

Sungrow's microinverter with four PV inputs, 1600 W, single phase; the S450S (one input), S800S and S1000S (two) are its
siblings. **Never read by this project, and not supported by the integration.** What is known comes from
[an owner's register list](../sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md), from two units, and
[Sungrow's datasheet and manual](../sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md).

- **It answers Modbus TCP locally**, on port 502 at unit 1, by that owner's report. The manual documents the port for
  third-party systems and says it is **disabled by default**, not how to enable it.
- **It is offline at night**, which the manual calls normal: silence after dark is no fault and no missing device.
- **Its map is its own**: total yield at 5228, AC power at 5232, the PV inputs at 5333-5340, the power limitation at 5506 and
  5509, the serial at 5378. The [SG](device-sg-rt.md)'s block (5003-5148) is not in the list.
- **No Sungrow document names its registers**: not its manual, nor the hybrid, SG, iHomeManager or Logger protocols
  ([where they are](../queries/where-are-sungrows-documents.md)).

Open, and what a diagnosis has to answer: whether it gives a type code, how its port 502 is enabled,
how many connections it takes, and through which holding registers, if any, its power can be limited. The work is T-225 (S1600S microinverter support).
