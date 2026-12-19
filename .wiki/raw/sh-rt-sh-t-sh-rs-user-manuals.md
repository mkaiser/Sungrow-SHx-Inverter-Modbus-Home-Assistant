# Sungrow's SH-RT, SH-T and SH8.0/10RS user manuals

What three user manuals say that bears on reading or controlling the inverter, read on
2026-12-19: *SH5.0-10RT / SH5.0-10RT-20* (UEN-Ver24-202503), *SH5-25T* (EN-Ver17-202504) and
*SH8.0RS/SH10RS* (UEN-Ver14-202405). Facts in this project's words; the PDFs stay outside the
repository. None names a register. The mounting, wiring and safety chapters were skimmed, the
rest read.

## Network and Modbus

- **SH-RT: "starting from version 95.05" the network port is off by default.** Updating an
  inverter on site leaves the port as it was. The manual does not say how to switch it on; it
  sends the reader to Sungrow.
- SH-RT and SH-T: over Modbus TCP/IP a third party's EMS or Logger can fully control on/off,
  derating, charging and discharging.
- SH-T: the network comes from a WiNet-S2; its RJ45 sockets are for the meter and the battery.
- Sungrow advises against using a WiNet-S2's LAN and WLAN at once.
- SH8.0/10RS: device address 1 to 246, set in the app.

## Battery

| | SH-RT | SH-T | SH8.0/10RS |
| --- | --- | --- | --- |
| Current, each way | 30 A; 20 A with an SBR064 | 50 A | 50 A |
| Power, charge / discharge | SH5.0 7500 / 6000 W, SH6.0 9000 / 7200 W, SH8.0 and SH10 10600 / 10600 W | charge 15000 W (SH5T-SH12T), 30000 W (SH15T-SH25T); discharge the AC rating | 10000 / 10000 W |
| No charge or discharge above | - | 950 V of PV | 560 V of PV |
| SBR listed | SBR064, SBR096-256 | SBR096-256 | SBR096-192 |
| SBH listed | SBH150-350 | SBH100-400 | SBH100-250 |
| CAN batteries of others | BYD, Pylontech | - | - |

Minimum firmware:

| Inverter | Battery | Battery firmware | Inverter firmware |
| --- | --- | --- | --- |
| SH-RT | SBR064 | `SBRBCU-S_22011.01.18` | `SAPPHIRE-H_B001.V000.P007-20240223` |
| SH-RT | SBR096-256 | `SBRBCU-S_22011.01.16` | `SAPPHIRE-H_B000.V000.P005` |
| SH-RT | SBH150-350 | `SBHBCU-S_22011.04.02` | `SAPPHIRE-H_B001.V000.P007-20240223` |
| SH-T | SBR096-256 | `SBRBCU-S_22011.01.19` | - |
| SH-T | SBH100-400 | `SBHBCU-S_22011.04.02` | - |
| SH8.0/10RS | SBR096-192 | `SBRBCU-S_22011.01.05` | - |
| SH8.0/10RS | SBH100-250 | `SBHBCU-S_22011.04.02` | - |

**Emergency charge**, the same in all three. It starts at a SoC of the minimum SoC less 3 % (only where
the minimum is 3 % or more), at a battery under-voltage warning, or when the battery asks for it.
It ends at the minimum less 1 %, with the warning and the request gone. **The inverter obeys no
discharge command while it lasts.** SH-T and SH8.0/10RS give the default for a Sungrow battery as
2 % to start and 4 % to end. The normal SoC range is 5 to 100 % by default.

Charging from PV starts once the export passes 70 W (SH-T, SH8.0/10RS); discharging once the
import passes 70 W (SH8.0/10RS).

SH8.0/10RS app settings: a forced charge window charges at the rated AC power up to its target
SoC, from PV first; window 1 goes before window 2 where they overlap. A limit on the power bought
from the grid, for battery charging plus the backup load, is under *Other Parameters*.

## Several inverters

| | In parallel, by the text | By the data table |
| --- | --- | --- |
| SH-RT | **2** | **5**; in Germany 2 without ripple control |
| SH-T | 4 (not in Australia) | no number |
| SH8.0/10RS | 3 | - |

All of one type, by RS485. The master reads the meter and does the feed-in limit, the battery and
the power limit; its PV power is set to the whole system's. SH-RT: with an EV charger on one
hybrid, several in parallel are not possible.

## Meter, charger, inputs and outputs

- SH-RT: without a working meter the battery charges but may not discharge, the feed-in limit has
  no effect and the DO's optimised mode is off.
- SH-RT: a third party's PV inverter needs a meter with a second CT on that inverter.
- SH-RT: an EV charger only with the -20 models, from `AC011E-01` V1.2.469 or `AC22E-01`
  `LE-01.1E1.001.101.32`.
- SH-T meter: DTSU666-20, address 254 by default; a lost meter is fault 514.
- DRM0 alone is supported (SH-RT, SH-T).
- DO: one on the SH-RT (load control or earth fault alarm), not driven while the inverter is off;
  two on the SH-T (the second for a generator) and on the SH8.0/10RS.
- Ripple control, SH-RT: S1 100 %, S2 60 %, S3 30 %, S1 with S2 0 %.
- SH-T grid protection relay (Germany, Austria, Switzerland): when it trips, the backup port stays
  live up to `PEARL-H_B001.V001.P017` (SH5-12T) and `PEARL-H_B000.V000.P049` (SH15-25T), and goes
  dead from P018 and P050.

## Fault codes

Shown in the app, with the same numbers in all three: 2, 3, 14, 15 grid over-voltage; 4, 5
under-voltage; 8, 9 frequency; 10 grid outage; 12 leakage current; 17 phase imbalance; 28, 29 PV
reversed; 37 too hot; 39 insulation; 51 off-grid overload; 106 earth; 514 meter lost; 714 battery
communication. A longer list covers system faults (stop), system alarms such as 502-504 and 507
(keeps running), battery alarms (932-939) and battery faults (703, 711, 832-837 and others). The
SH8.0/10RS adds 75 parallel communication, 84 meter or CT reversed, 88 arc fault, 323 grid on the
output and 716 battery connection.
