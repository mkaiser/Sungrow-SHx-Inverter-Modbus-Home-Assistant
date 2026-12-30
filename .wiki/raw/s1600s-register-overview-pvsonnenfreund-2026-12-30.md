<!-- A frozen copy of S1600S_Register_Overview.md, attached by PVSonnenfreund to
https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions/773#discussioncomment-20908980
(2026-12-30), copied in verbatim on 2026-12-30. The author's leave, in the same comment: "You are welcome to use my
register list and this overview in your project. Please credit me as PVSonnenfreund." -->

# Sungrow S1600S: Modbus register overview

30 December 2026 · by PVSonnenfreund

This is what we know about the registers of two S1600S microinverters. Sungrow has no public list for them, so everything here comes from reading and comparing. It is more recent than the YAML I published on 24 October 2026; where the two differ, please use this one.

## Basics

- **Units:** two S1600S V11, "balcony" with 3 PV inputs used and "garage" with 4. Both run firmware PEARL-S_03001.02.04. Two units with the same firmware are not independent proof.
- **Access:** Modbus TCP, port 502, unit 1. Input registers are read with function code 04, holding registers with 03. **For this overview we only read over Modbus and tested no Modbus writes.** The switching tests were done in the Sungrow app or web portal.
- **Numbering:** "Register no." counts from 1, as in this project. "Address" counts from 0, as sent over Modbus and used in Home Assistant. **Register no. = address + 1.** The notes in the tables use register numbers.
- **32-bit values:** each uses the listed register and the next one. The low word is probably first, but the second word has always been 0, so the order is not proven.
- **0xFFFF** mostly means "no value". In signed registers it can be a real -1.

**Status:** *Confirmed* = compared with the Sungrow app, iSolarCloud or another measured value, or shown by a switching test. *Assumed* = plausible but not proven. *Unknown* = meaning open.

"In the JSON files" shows whether the two diagnosis files contain the register. "No" means it comes only from our own scans. The texts at 2505, 2597, 5378 and 5800 are included but masked, so their content is not readable there.

## Input registers (function code 04)

| Register no. | Address (0-based) | Type | Scale | Meaning | Status | Basis and caveats | In the JSON files |
|---|---|---|---|---|---|---|---|
| 2505-2510 | 2504-2509 | text |  | Serial number | Confirmed | Same as in the app; second copy at 5378. Read the whole field from its start: reading 2506 alone returned 0 | yes |
| 2516-2518 | 2515-2517 | text |  | Model, `S1600S` | Confirmed | App | yes |
| 2524-2525 | 2523-2524 | text |  | Version, `V11` | Confirmed | iSolarCloud | yes |
| 2582-2591 | 2581-2590 | text |  | Firmware (MDSP), `PEARL-S_03001.02.04` | Confirmed | App | yes |
| 2597-2606 | 2596-2605 | text |  | Second firmware text, `PEARL-S_01011.02.04` | Assumed | Text is readable, its role is open. Masked in the JSON files, but it is not a serial | yes |
| 2515, 5373 | 2514, 5372 | U16 |  | Device type code? 0x0904 | Assumed | Same on both units; no other model to compare | yes |
| 5221 | 5220 | U16 | code | Operating status, codes below | Confirmed | iSolarCloud and switching tests | yes |
| 5228 | 5227 | U32 | 0.1 kWh | Total AC yield | Confirmed | App | yes |
| 5232 | 5231 | U32 | 1 W | AC active power, feed-in only | Confirmed | App. Reads 0 while the unit draws power from the grid | yes |
| 5234 | 5233 | S32 | 1 var | Reactive power | Assumed | Never seen other than 0; the app shows 0 too | yes |
| 5236 | 5235 | U32 | 1 W | Total DC power | Confirmed | App; equals the sum of the MPPT powers in both JSON files | yes |
| 5238 | 5237 | U32 | 1 VA | Apparent power | Confirmed | App | yes |
| 5241 | 5240 | S16 | 0.001 | Power factor, signed | Confirmed | App. Negative while drawing from the grid | yes |
| 5242 | 5241 | U16 | 0.01 Hz | Grid frequency | Confirmed | App | yes |
| 5245 | 5244 | S16 | 0.1 °C | Internal temperature | Confirmed | App. 0xFFFF is a valid -0.1 °C here | yes |
| 5246 | 5245 | U16 | 1 kΩ | Insulation resistance | Assumed | The app shows 2 kΩ too, but we have only ever seen the value 2 | yes |
| 5247 | 5246 | U16 | 0.1 V | AC voltage | Confirmed | App | yes |
| 5250 | 5249 | U16 | 0.1 A | AC current | Confirmed | App | yes |
| 5333, 5335, 5337, 5339 | 5332, 5334, 5336, 5338 | U16 | 0.1 V | Voltage PV1 to PV4 | Confirmed | App. The unused PV4 of the balcony unit reads 30.0 V | yes |
| 5334, 5336, 5338, 5340 | 5333, 5335, 5337, 5339 | U16 | 0.1 A | Current PV1 to PV4 | Confirmed | App | yes |
| 5378-5383 | 5377-5382 | text |  | Serial number, second copy | Confirmed | Same as 2505 | yes |
| 5506 | 5505 | U16 | code | State of the active power control: 0 = off, 2 = on, 32 = probably ramp-up | Confirmed | 0 and 2 by switching tests; 32 is assumed. 256 and 8192 were also seen earlier, meaning unexplained | yes |
| 5509 | 5508 | U16 | 1 W | Active power limit | Confirmed | iSolarCloud; only 800 seen | yes |
| 5623 | 5622 | U16 | 0.01 kW | Rated active power (160) | Confirmed | App | yes |
| 5644, 5646, 5648, 5650 | 5643, 5645, 5647, 5649 | U32 | 1 W | DC power MPPT1 to MPPT4 | Confirmed | Matches voltage times current, and the sum matches 5236 | yes |
| 5656 | 5655 | U16 | bit mask? | PV inputs: balcony 7 (3 inputs used), garage 15 (4 inputs used) | Assumed | Fits both units. Open whether it means connected or currently active inputs | yes |
| 5800-5814 | 5799-5813 | text |  | Product name, `MDSP_MICROINVERTER_V1_V01_S` | Confirmed | Plain text. Masked in the JSON files, but it is not a serial | yes |
| 6008, 6010, 6012, 6014 | 6007, 6009, 6011, 6013 | U32 | 0.01 kWh | DC yield MPPT1 to MPPT4 | Assumed | Used in my Home Assistant and plausible against 5228, but not compared with an independent source | yes |
| 30380 | 30379 | U16 | code | Operating state, same codes as holding 9 | Assumed | History of one day | no |

**Codes of register 5221**

| Code | Meaning |
|---|---|
| 0x0000 | Running, no limitation |
| 0x8200 | Running, power limitation on |
| 0x1300 | Stopped |
| 0x1400 | Standby |
| 0x1600 | Starting |

## Holding registers (function code 03)

These include settings and control registers. **Please treat all of them as read-only until writing has been checked separately.**

| Register no. | Address (0-based) | Type | Scale | Meaning | Status | Basis and caveats | In the JSON files |
|---|---|---|---|---|---|---|---|
| 9 | 8 | U16 | code | Operating state: 1 = initialising, 256 = standby, 512/514/517/520 = starting, 768 = running | Confirmed | Changes match input 5221. Does not show the limitation | no |
| 18, 25 | 17, 24 | U16 | code | State of the active power control, like input 5506 | Assumed | Both registers always equal | no |
| 20 | 19 | U16 | 1 V | AC voltage, whole volts | Assumed | Follows input 5247 | no |
| 21 | 20 | U16 | 0.1 A | AC current | Assumed | Follows input 5250 | no |
| 23, 24 | 22, 23 | S16? | 0.1 °C | Two temperatures: 23 like input 5245, 24 like holding 32230 | Assumed | Sign below zero not checked | no |
| 30020-30025 | 30019-30024 | U16 |  | Device clock: year, month, day, hour, minute, second | Confirmed | Compared with the real time | no |
| 30268 | 30267 | U16 | 0.1 V | A voltage setting for active power reduction (253.0 / 250.0 V) | Confirmed | iSolarCloud, different on each unit | no |
| 31204 | 31203 | U16 | 0xAA / 0x55 | **Active power limitation switch:** 0xAA = on, 0x55 = off | Confirmed | Switched in both directions. Once (17 November) it did not follow a change made in the web portal; the unit was in standby or starting, the cause is open | no |
| 31206 | 31205 | U16 | 0.1 W | **Active power limit value** (8000 = 800.0 W) | Assumed | Fits iSolarCloud; only 8000 seen | no |
| 31201, 31202, 31209, 31210 | 31200, 31201, 31208, 31209 | U16 | 1 %/min | Active power gradients (39) | Assumed | Fits iSolarCloud; which one drives the ramp-up is open | no |
| 31225 | 31224 | U16 | 0.01 kWp | Installed PV power (1.26 / 1.76) | Confirmed | iSolarCloud, different on each unit | no |
| 32200 | 32199 | U16 | code | 5 at state 520 and 768, otherwise 0; grid connected? | Assumed | No exception in our histories; the meaning is only a guess | yes |
| 32201 | 32200 | U16 | code | State of the active power control, like input 5506 | Assumed | Same codes in several tests | yes |
| 32214 | 32213 | U16 | W or VA | AC power, never seen negative. Consistent with apparent power or the magnitude of active power | Assumed | Not the same as input 5232: it read 25 to 36 while 5232 was 0 and the unit drew from the grid. With a power factor near ±1 the data do not allow a conclusive identification | yes |
| 32223 | 32222 | U16 |  | Always 2. Insulation resistance was an earlier, unconfirmed hypothesis | Unknown | Several other registers also read 2, so the value proves nothing | yes |
| 32230 | 32229 | S16 | 0.1 °C | Temperature, sensor position unknown | Assumed | Below input 5245 in the JSON files: by 1.4 °C (balcony) and 0.8 °C (garage) | yes |
| 32529 | 32528 | U16 |  | Counter since power-on, +2 every 300 s | Assumed | Purpose unknown | no |
| 32530 | 32529 | U16 | count | Changes to standby since power-on | Confirmed | 50 of 50 observed changes counted. One extra count is unexplained, so it may count other events too | no |

We also found many grid protection settings (roughly 30266 to 32551) whose values fit iSolarCloud. They are left out here to keep the list short.

## Answers to open questions

| Question | What we know |
|---|---|
| Do 4990 and 5000 answer? | No, neither as input nor as holding registers. 2516 (model) and 5378 (serial) do |
| Is 2505 a serial number? | Yes, the same one as at 5378 |
| Which holding registers belong to the power limitation? | 31204 is the switch, 31206 probably the value. Both lie outside the range the diagnosis reads (holding 32100 to 32299) |
| Is there a daily yield? | We found none in the ranges we scanned |
| How many connections at once? | Not tested. My normal Home Assistant polling kept running during both diagnoses without visible problems |

## Notes on the diagnosis files

- Both units were recognised as S1600S. 594.9 / 1491.9 kWh total yield, 38 / 589 W AC and 71 / 632 W DC (balcony / garage).
- Input 4950 to 5215 and holding 5000 to 5159 are listed as `no_answer`. In our own scans the units actively rejected requests in these ranges instead of staying silent. We did not record the exception code.
- An input block read that includes 30339 returned the values from there on shifted by one address, on both units. We therefore suggest not reading across it in one block; we have not proven that this always avoids the shift.

## Good to know for sensors

- The units are offline at night. In the morning they can go back to standby several times before they keep running.
- On 30 December both connected briefly shortly after 8:00 with almost no PV power. For about two minutes 5232 read 0, the power factor was negative, and they very probably drew about 30 W from the grid.
