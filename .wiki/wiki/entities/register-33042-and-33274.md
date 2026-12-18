---
type: entity
title: Registers 33042 and 33274 (unread specification registers)
tags: [register, holding, specification, unread]
created: '2026-11-04'
---

# Registers 33042 and 33274 (unread specification registers)

Two holding registers in V1.1.16 that the integration does not read: 33042, the charge cutoff
voltage (wide range), and 33274, the load rated power. ha-modbus-manager carries both commented
out ([cross-reference](../sources/cross-reference-modbus-manager-summary.md)). The diagnosis's register dump reads both
(`src/sungrow_modbus/dump.py`).

## What the corpus shows

- **33042 reads 0xFFFF, the unavailable value, in all 82 inverter diagnoses whose dump has it**:
  SH-RT, SH-RS and SH-T, on every firmware dumped, cable and dongle alike
  (`device-diagnosis/results/inverter/`, `register_dump.holding`, protocol address 33041).
- **33274 reads 0 in 58 of the 59 diagnoses whose dump answered it**, the same spread of models
  (protocol address 33273). A zero is not evidence of a capability
  ([zero means absent](../concepts/zero-means-absent.md)).
- **One reads 200**, 2.00 kW by [V1.1.17](../sources/hybrid-protocol-v1-1-17-summary.md)'s 0.01 kW:
  [an anonymous SH10RT-20 on P023](../sources/sh10rt-20-b001v000p023-3p-anonymous-anon-81973857567-battery-unknown-module-summary.md),
  through a WiNet-S, under an external EMS. Who set it, and whether it does anything, is not on record.

So neither is an entity: 33042 is absent on every machine measured, and 33274 is a rating somebody
enters, set at one house. A second house with a value there reopens this.
