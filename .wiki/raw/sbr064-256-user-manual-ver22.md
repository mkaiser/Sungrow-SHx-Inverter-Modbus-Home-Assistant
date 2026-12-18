# Sungrow's SBR064-256 user manual, Ver22

What *SBR064-256 User Manual*, SBR064-256-UEN-Ver22-202502, says that bears on reading
or limiting the battery, read on 2026-12-18. Facts in this project's words; the PDF
stays outside the repository. It names no register and no unit id; the pack talks to
the inverter over CAN.

## The pack

High-voltage LFP, 2 to 8 modules of 3.2 kWh in series. 30 A continuous, charging and
discharging, **but 20 A for an SBR064 used with an SHRT** (note *** to table 10-1).

| Model | Modules | Usable | Nominal | Operating | Rated | Maximum |
| --- | --- | --- | --- | --- | --- | --- |
| SBR064 | 2 | 6.4 kWh | 128 V | 108-146 V | 3.84 kW | 4.38 kW |
| SBR096 | 3 | 9.6 kWh | 192 V | 162-219 V | 5.76 kW | 6.57 kW |
| SBR128 | 4 | 12.8 kWh | 256 V | 216-292 V | 7.68 kW | 8.76 kW |
| SBR160 | 5 | 16 kWh | 320 V | 270-365 V | 9.60 kW | 10.95 kW |
| SBR192 | 6 | 19.2 kWh | 384 V | 324-438 V | 11.52 kW | 13.14 kW |
| SBR224 | 7 | 22.4 kWh | 448 V | 378-511 V | 13.44 kW | 15.33 kW |
| SBR256 | 8 | 25.6 kWh | 512 V | 432-584 V | 15.36 kW | 17.52 kW |

Charges at 0 to 55 C, discharges at -20 to 55 C.

## With which inverter

- SBR064: only the SH3.0-6.0RS and the SH5.0-10RT/-20.
- The list in section 5.2: SH5.0-10RT, SH15T-25T, SH3.0-6.0RS. It leaves out the SH8.0/10RS.
- The text on faults 741 and 833: 2 to 6 modules on a single-phase inverter, 3 to 8 on a
  three-phase one. That contradicts the SBR064 on an SH-RT above.
- Up to 4 systems in parallel, with a combiner box, which is not sold in the EU.

## Settings

- Upper SoC limit 50 to 100 %, lower SoC limit 5 to 50 %.
- Stored packs are charged to 30 % every 6 months.
- A pack under 3 % with a lasting fault is to be switched off.
- SoC jumping now and then is called normal.
- After an iSolarCloud upgrade, inverter, module and battery firmware go up together.

## Adding modules

Needs the app V2.1.6.20230731 or later, battery version V12 or later, and an SH-RS later
than `Sunstone-H_01011.02.27`. The app first charges or discharges the old pack to the new
modules' SoC, **by itself** once started.

## Fault codes shown by iSolarCloud

| Codes | Meaning, by the remedy given |
| --- | --- |
| 703, 711, 712, 715, 717 | inverter side; clears within 20 min |
| 707, 733, 933 | too hot |
| 708, 734, 934 | too cold |
| 714 | communication cable between battery and inverter |
| 732 | firmware mismatch |
| 735-737, 739, 743-745, 747, 935 | restart after 5 min |
| 740 | a second rack's cable |
| 741, 833 | wrong number of modules, or firmware |
| 742 | power cables reversed or loose |
| 746 | module order |
| 932, 937, 939, 941, 942, 964 | alarms that clear by themselves |
