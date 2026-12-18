# Sungrow's SBH100-400 user manual, Ver15, and datasheet V3.1

What *SBH100-400 User Manual*, SBH100-400-UEN-Ver15-202509, and the German datasheet
Version 3.1 (2024) say that bears on reading or limiting the battery, read on
2026-12-18. Facts in this project's words; the PDFs stay outside the repository.
Neither names a register or a unit id; the pack talks to the inverter over CAN.

## The pack

High-voltage LFP, 2 to 8 modules of 5.0 kWh (72 Ah) in series, 50 A continuous,
charging and discharging; the switch gear measures -65 to 65 A.

| Model | Modules | Usable | Nominal | Operating | Nominal power |
| --- | --- | --- | --- | --- | --- |
| SBH100 | 2 | 10 kWh | 140.8 V | 118.8-160.6 V | 7.04 kW |
| SBH150 | 3 | 15 kWh | 211.2 V | 178.2-240.9 V | 10.56 kW |
| SBH200 | 4 | 20 kWh | 281.6 V | 237.6-321.2 V | 14.08 kW |
| SBH250 | 5 | 25 kWh | 352.0 V | 297.0-401.5 V | 17.60 kW |
| SBH300 | 6 | 30 kWh | 422.4 V | 356.4-481.8 V | 21.12 kW |
| SBH350 | 7 | 35 kWh | 492.8 V | 415.8-562.1 V | 24.64 kW |
| SBH400 | 8 | 40 kWh | 563.2 V | 475.2-642.4 V | 28.16 kW |

In Australia the current and power derate with temperature and SoC (note 3).

## Two versions

| | V11, standard | V12, heating |
| --- | --- | --- |
| Charges at | 0 to 50 C | -20 to 50 C |
| In parallel | up to 4 racks of the same energy | one rack only |
| Sold | everywhere | Europe only, so far |

Their parts cannot be mixed. Below 0 C for long, a V12 goes into a low-power mode.
Heating can draw on the grid, with a switch of its own. Discharge is -20 to 50 C on both.
The combiner box for parallel racks is not sold in the EU. A termination resistor sits
on the COM IN port.

## With which inverter

In Europe the SBH is for the SH-T alone; elsewhere also the SH3.0-6.0RS and SH8.0-10RS.
The fault text gives 2 to 6 modules on a single-phase inverter, 3 to 8 on a three-phase.

## Settings

- Upper SoC limit 50 to 100 %, lower SoC limit 5 to 50 %.
- Adding modules: battery version V02 or later, an SH-RS later than
  `SUNSTONE-H_01011.02.43` or `.02.40`, an SH-T later than `PEARL-H_01011.01.21`.

## Fault codes shown by iSolarCloud

The SBR's codes, and four for the heating: 2727 (fault: turn heating off), 2728 (too cold
or too windy, or too little energy for heating), 2729 (the inverter, or too little energy
for heating), 2730 (goes on working).
