---
type: entity
title: Installation Daniel J
tags: [installation, daniel-j]
created: '2026-12-10'
---

# Installation Daniel J

An [iHomeManager](device-ihomemanager.md) on `SV930.001.00.P023`, read on port 503 from Home
Assistant. It counts two devices, 10.0 kW of inverter and 12.8 kWh of battery on a three-phase
site; the inverter itself has not been read here
([the diagnosis](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md)).

- **The reading that gives 8157 its sign**: import is positive.
- The battery stood at 10 % after dark, with 0.0 kW allowed for discharge, on both readings an hour apart.
- **No Sungrow wallbox**: a Hager witty share. Ports 502-504 are open at once for several pollers
  (the owner, #786, 2026-12-11).

## Diagnoses

- [iHomeManager, SV930.001.00.P023, Daniel J, port 503](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md)
- [iHomeManager, SV930.001.00.P023, Daniel J, port 503, second reading](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2-summary.md)
