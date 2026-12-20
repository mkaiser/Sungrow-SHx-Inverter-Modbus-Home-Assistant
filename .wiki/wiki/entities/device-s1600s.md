---
type: entity
title: S1600S microinverter
tags: [inverter, microinverter, s1600s, unmeasured]
created: '2026-12-20'
---

# S1600S microinverter

Sungrow's microinverter with four PV inputs. **Never read by this project, and not supported by the integration**; all that
is known is [an owner's register list](../sources/s1600s-registers-pvsonnenfreund-2026-10-24-summary.md) from two units.

- **It answers Modbus TCP locally**, on port 502 at unit 1, by that owner's report.
- **Its map is its own**: total yield at 5228, AC power at 5232, the PV inputs at 5333-5340, the power limitation at 5506 and
  5509, the serial at 5378. The [SG](device-sg-rt.md)'s block (5003-5148) is not in the list.
- **Sungrow's documents do not name it**: not the hybrid, SG, iHomeManager or Logger protocols
  ([where they are](../queries/where-are-sungrows-documents.md)).

Open, and what a diagnosis has to answer: whether it gives a type code, what it does without PV, how many connections it
takes, and through which holding registers, if any, its power can be limited. The work is T-225 (S1600S microinverter support).
