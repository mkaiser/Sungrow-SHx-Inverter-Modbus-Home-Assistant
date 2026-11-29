---
type: entity
title: Registers 33047 and 33048 (battery charge and discharge power limits)
tags: [register, holding, write, battery, capability-test, restore]
created: '2026-11-29'
---

# Registers 33047 and 33048 (battery charge and discharge power limits)

Holding registers 33047 and 33048 (protocol 33046 and 33047), the most the battery may charge and discharge at,
10 W per count: the integration's `battery_max_charge_power` and `battery_max_discharge_power`
(`src/sungrow_modbus/hybrid_inverter/registers.py`, `InverterFastHolding`).

## Whether the battery's ceiling is enforced depends on the firmware

| Firmware | A write above the run's maximum | Measured at |
| --- | --- | --- |
| SH-RT [P022](firmware-sapphire-h-b001-v000-p022.md), [P023](firmware-sapphire-h-b001-v000-p023.md) | **stored**: 4960 W over 4860 W | gerd; [firetribe](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-3-summary.md) |
| SH-T [P041](firmware-pearl-h-b001-v001-p041.md) | **refused** with 0x04: 1550 W over 1450 W, the battery's live ceiling at 5-14 % | [Omar](../sources/sh10t-b001v001p041-3p-omar-anon-60905054500-battery-sbh100-direct-lan-summary.md), through a WiNet-S2 |

## A held value a write cannot return

Omar's house held **15000 W and 5000 W**, far above the live 1450-1482 W ceiling; a write of either is refused. The
first run (2026-11-29 08:55) tried to write them back five times each and ended in outcome 5, the state unknowable
through the dongle. Its own writes, 1550 W, had been refused, and the diagnosis three hours later read 15000 and 5000:
most likely the registers never changed. The second run left them alone, as the capability test now does with a held
value the device will not take back (as gerd's 10000 W on [13052](register-13052.md)): "the house's own value is one
the device does not take back now, so a restore could not return it".
