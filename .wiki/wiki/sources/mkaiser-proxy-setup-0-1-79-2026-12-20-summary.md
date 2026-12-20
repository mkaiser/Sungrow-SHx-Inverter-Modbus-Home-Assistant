---
type: source
title: mkaiser-proxy-setup-0-1-79-2026-12-20.md
source_path: raw/mkaiser-proxy-setup-0-1-79-2026-12-20.md
ingested: '2026-12-20'
created: '2026-12-20'
tags:
  - proxy
  - register-6100
  - mkaiser
---

# An entry of 0.1.79 set up through the maintainer's Modbus proxy, 2026-12-20

A throwaway Home Assistant with one entry on the proxy in front of [mkaiser](../entities/installation-mkaiser.md)'s SH10RT.
Reads only. Source: `raw/mkaiser-proxy-setup-0-1-79-2026-12-20.md`.

| Fact | Evidence |
| --- | --- |
| **The entry's *Connection* reads direct through this proxy**, where earlier versions' stayed unknown | the device page and the sensor |
| **Each unit that is not there costs 20 s**: its own 10 s, then 10 s in which the inverter does not answer either | five times, to the second |
| A house with neither a Sungrow pack, a wallbox nor an EnergyBridge waits 101 s for the look | units 200, 2, 3, 248 and 3 again |

## What it means

- [A Modbus proxy carries 6100](../queries/does-a-modbus-proxy-carry-6100.md) to an entry, at the address that raised the question.
- [Contention](../concepts/contention.md): in those 101 s no other reader gets through the proxy either.
