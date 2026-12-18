# Sungrow's AC011E-01 user manual, Ver16

What *AC Charger AC011E-01 / AC011E-01 L1 User Manual*, AC011E-01-UEN-Ver16-202509,
says that bears on reading or controlling the wallbox, read whole on 2026-12-18. Facts
in this project's words; the PDF stays outside the repository.

## What it does not say

No register, no Modbus, no port, no unit id. The interfaces it lists are WLAN, RS485
and OCPP 1.6 J. It names no Ethernet port for the network.

## Two versions

| | AC011E-01 ("advanced") | AC011E-01 L1 ("standard") |
| --- | --- | --- |
| Meant for | a SH5.0-10RT with its battery and meter | standing alone |
| RS485 | to the Sungrow inverter | to an external DTSU666 meter, optional |
| App | iSolarCloud | iEnergyCharge |
| Card or app to authorize | RFID card, iSolarCloud | RFID card, iEnergyCharge |
| Charging modes named | eco, fast, scheduled, customized | none named |

The nameplate carries the version. Both: 11 kW, 16 A a phase, 400 V +/-20 %, 50/60 Hz,
automatic phase switching "yes", load management "yes", integrated 6 mA DC fault
current detection, under 5 W on standby. The charger starts by card, by app, or by
itself on plugging in.

## RS485

RJ45, the blue wire (pin 4) to 485B and the blue-white wire (pin 5) to 485A.

## Faults and their thresholds

| Fault | Trips at | Clears at | Red blinks |
| --- | --- | --- | --- |
| Overvoltage | above 276 V | 265 V or less | 12 |
| Undervoltage | below 184 V | 196 V or more | 11 |
| Overfrequency | above 64 Hz | 61 Hz or less | 13 |
| Underfrequency | below 47 Hz | 49 Hz or more | 14 |
| Leakage current | above 6 mA DC | on restart of the charge | 4 |
| CP failure | | | 5 |
| Overcurrent | 2 A over the offered current | | 6 |
| Stuck relay | | | 7 |
| Leakage detection circuit | | | 8 |
| Input terminal overtemperature | | | 9 |
| Relay overtemperature | | | 10 |
| Meter CT error | CT total below the charger's own current | | 15 |
| Meter communication | no meter for 1 minute, load balancing on | | 16 |
| Reverse polarity | | | red steady |

## Blue light

Slow blink (1 s on, 4 s off) standby; 1 s on, 1 s off charging; steady, charging ended;
quick blink, plugged in. 2 s on, 2 s off: standby under an energy manager **with no
RS485 communication**.
