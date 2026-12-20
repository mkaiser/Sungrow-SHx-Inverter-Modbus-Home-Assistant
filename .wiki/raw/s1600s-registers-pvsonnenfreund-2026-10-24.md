# S1600S registers, found by an owner

What PVSonnenfreund, an owner of two Sungrow S1600S microinverters, published on 2026-10-24 as a Home Assistant
Modbus YAML (https://github.com/Elric4773/SunGrow-Steuerung/issues/3#issuecomment-6386052363). By their own words not documented by Sungrow: found by
scanning over Modbus and by comparing with iSolarCloud; local Modbus works on both units. The file states no licence.
It is not copied here: below are its facts, in this project's words, read on 2026-12-20. No value was published with it.

Modbus TCP, port 502, unit 1, function 4 (input registers). The file gives protocol addresses; the register numbers
below are one higher. U32 is low word first.

| Register | What | Type and scale |
| --- | --- | --- |
| 2505 | device identifier | text, 6 registers |
| 2516 | model | text, 3 registers |
| 2524 | version | text, 2 registers |
| 2582 | MDSP firmware | text, 10 registers |
| 2597 | a second firmware text | text, 10 registers |
| 5221 | operating state, raw; no codes given | U16 |
| 5228 | total yield | U32, 0.1 kWh |
| 5232 | active power | U16, W |
| 5234 | reactive power | S16, var |
| 5236 | DC power | U16, W |
| 5238 | apparent power | U16, VA |
| 5241 | power factor | S16, 0.001 |
| 5242 | grid frequency | U16, 0.01 Hz |
| 5245 | internal air temperature | S16, 0.1 °C |
| 5246 | insulation resistance | U16, kΩ |
| 5247 | AC voltage | U16, 0.1 V |
| 5250 | AC current | U16, 0.1 A |
| 5333-5340 | voltage and current of PV1, PV2, PV3, PV4, in turn | U16, 0.1 V and 0.1 A |
| 5378 | serial number | text, 6 registers |
| 5506 | power limitation, status, raw; no codes given | U16 |
| 5509 | power limitation, value | U16, W |
| 5623 | rated active power | U16, 0.01 kW |
| 5644, 5646, 5648, 5650 | DC power of MPPT1 to MPPT4 | U32, W |
| 5800 | product text (MDSP) | text, 14 registers |
| 6008, 6010, 6012, 6014 | DC yield of MPPT1 to MPPT4 | U32, 0.01 kWh |

Not in the file: a type code, a daily yield, any holding register.
