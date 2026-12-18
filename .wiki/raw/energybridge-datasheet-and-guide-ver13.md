# Sungrow's EnergyBridge datasheet and quick installation guide

What *EB80S/EB80T* datasheet Version 1 (2026) and *EnergyBridge Quick Installation
Guide* EB80S/EB80T-QIEN-Ver13-202606 (13 pages) say that bears on reading one, both
read whole on 2026-12-18. Facts in this project's words; the PDFs stay outside the
repository. Neither names a register, a unit id or a device code.

## The two models

| | EB80S | EB80T |
| --- | --- | --- |
| Grid | L-N, 230/240 V | L1/L2/L3-N, 400/415 V |
| Inverter | one SH5.0-10RS | one SH5-25T |
| Poles | 4 | 6 |

Both: 80 A rated and at most 80 A measured, accuracy class I, backup switch within
10 ms, RS485, one digital input and one output on an RJ45, at most 100 m of cable.
Compatible: SH5.0-6.0RS, SH8.0-10RS, SH5.0-25T; the SH-RT is not listed.

An SH3.0-10RS may be wired to an EB80T, on L1; L2 and L3 then carry loads or
single-phase PV inverters.

## What the system allows

- One hybrid inverter, and **no EV charger** (question 5).
- With a Sungrow PV inverter retrofitted, that inverter needs a communication module;
  a third-party one needs an external CT (100 A, 333 mV) on the bridge's CT2, three
  of them on an EB80T. CT2 is for third-party inverters only.
- The PV inverter may not exceed the hybrid's power, and must support frequency-shift
  power control.
- Nothing is wired to the inverter's Backup port.

## How it is wired to the inverter

| Bridge | Inverter |
| --- | --- |
| A, B (RS485) | the **Meter** port's A2, B2 |
| DI+, DI- | COM and NO on an SH5.0-6.0RS; COM2 and NO2 on an SH8.0-10RS and SH5-25T |
| DO+, DO- | RSD-1, RSD-2 |

With the bridge connected, the inverter's DO relay drives the bridge's breaker and
the rapid-shutdown (RSD) input carries its status back. **Each loses its original
function** (notes * and **).

## Firmware asked for

| Device | From |
| --- | --- |
| SH5.0/6.0RS | `SUNSTONE-H_B000.V002.P066` |
| SH8.0/10RS | `SUNSTONE-H_B000.V002.P063` |
| SH5/10T | `PEARL-H_B001.V001.P038` |
| SH15-25T | `PEARL-H_B000.V000.P068` |
| WiNet-S2 | `WINET-SV300.001.03.P031` |
| WiNet-S | `WINET-SV200.001.00.P043` |

The inverter's Backup mode must be on.

## How it behaves

- RUN light: blue blinking, talking to the inverter; blue steady, not talking; red
  steady, a fault; red blinking, an alarm; red or off with grid present, faulty.
- MANUAL light: slow blink, the inverter controls it; steady, manual mode; fast blink,
  tripped by overcurrent, a short or a manual opening; off, tripped because the grid
  is gone.
- After an outage it closes by itself 1 to 10 minutes after the grid returns.
- With the inverter dead or removed and the grid present, it closes by itself.
- It appears on iSolarCloud 5 to 10 minutes after commissioning.
