# Sungrow's smaller wallbox, Logger, iHomeManager and integrator documents

What the rest of the manuals folder says that the wiki lacked, read on 2026-12-19. Facts in this
project's words; the PDFs stay outside the repository. None names a register.

## AC22E-01 user manual Ver18-202509 and datasheet V6 (mounting skimmed)

- Under EMS without an iHomeManager the charger must be on the inverter's RS485; with one it needs
  WLAN or LAN. The charging modes work in direct connection with an SH-RT only; the SH-T and
  other Sungrow inverters need an iHomeManager.
- RS485 on its RJ45: pin 4 (blue) is B, pin 5 (blue-white) is A.
- Derates above 40 C. Stops at: over-voltage 276 V (back under 264 V), under-voltage 184 V (back
  over 195 V), 63 Hz (back under 61), 47 Hz (back over 49), 35 A of output, 6 mA DC leakage.
- 22 or 11 kW on three phases, 7.4 kW on one. Adaptive load management needs a meter of its own.
- Owner accounts charge; installer accounts cannot start or stop in iEnergyCharge.

## Sungrow EV Power Guide, 2023 (AC011E-01)

- One AC011E-01 per three-phase system. It reaches the inverter by RS485 only; iSolarCloud then
  needs a WiNet-S.
- Only the owner's iSolarCloud account selects modes and starts or stops, not the installer's.
- Green power adds power beyond 4.14 kW only from surplus; a one-phase car charges on one phase,
  up to 3.7 kW.
- Customized mode: 6 to 16 A, at least 10 minutes.

## Logger3000 user manual Ver20-202002 (grid codes and mounting skimmed)

- **Commands by Modbus TCP or IEC104 need the active control mode set to *Remote power control***
  (Power control > Active power); reactive power has a mode of its own. The Logger1000 manual Ver129 says the
  same. Open loop passes the command on, closed loop regulates on a meter.
- While communication is abnormal, a set output percentage applies.
- Modbus has the same client white list as IEC104.
- ETH2 is 13.13.13.13 by default; 6 RS485 ports, 9600 8N1.

## Logger1000 guides

- Datasheet 1.2.1, brochure, COM100D/E manual Ver11, commissioning guides V1.2 and V1.4 and the
  third-party meter note TI_20201127: at most 30 devices; the COM100 is a Logger1000 in a cabinet;
  a meter's point table takes up to 21 points. Nothing on reading the Logger.
- Sungrow Europe's compatibility list (2024-01): the inverters listed are SG only (SG3-20RT,
  SG25-125CX, SGxxKTL); no hybrid. Its meters answer a feed-in limit in 400 to 800 ms or more.

## iHomeManager datasheet V5 and *Modbus Transfer User Guide* (2025-06)

- Up to 50 kW of inverters; or 15 SG microinverters. Built-in meter sampled every 50 ms.
- Modbus forwarding exists on RS485 too: basic settings, the port's forwarding mode. On TCP 502,
  503 and 504 TLS is optional.

## Others

- *Sungrow Inverter Integration Guide* V2.2 (Combined Energy, 2025-06): the SH-K and the SH-RT have
  an Ethernet socket of their own; SG-RS, SG-RT and SH-RS need a WiNet-S or S2; the SG-K cannot be
  connected. A Sungrow meter is needed even under full control by another manager.
- *3-Phase Hybrid Energy Meter Wiring* TD_202008: the DTSU666 on A2/B2, its terminals 24 (A) and 25 (B).
