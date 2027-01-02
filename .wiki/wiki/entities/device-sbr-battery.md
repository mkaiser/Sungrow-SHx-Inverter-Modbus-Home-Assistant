---
type: entity
title: SBR battery
tags: [battery, sbr, sub-device]
created: '2026-10-29'
---

# SBR battery

Sungrow's modular high-voltage pack (108-584 V) for the [SH-RT](device-sh-rt.md), the [SH-RS](device-sh-rs.md) and the
[SH-T](device-sh-t.md): SBR064 to SBR256 in this corpus, two to eight modules. In the integration it is a **device of its
own**, with 40 fields in three components (`src/sungrow_modbus/battery/`).
It is hung off the inverter with `via_device` and identified by the
inverter's serial, because it reports no usable serial of its own.

## How it is reached

| Path | Unit |
| --- | --- |
| the inverter's own LAN port | **200** |
| through a [WiNet-S](device-winet-s.md) | **2** |

Sub-devices are found again whenever an entry's endpoint changes, so moving
between cable and dongle keeps the pack. See
[identify by what answers](../concepts/identify-by-what-answers.md).

A diagnosis asks both units for the module block, with the
[contention](../concepts/contention.md) back-off. A file is named
`battery-thirdparty` only when both **refused**; a unit that got no answer leaves it
`battery-unknown` ([a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md)),
because silence there named an SBR160 third-party once
([peter-sm](installation-peter-sm.md)). Documents before schema 30 could not record a
refusal there, so their `battery-thirdparty` cannot tell the two apart
(`device-diagnosis/reference.md`, *The battery word*).

## Its write bounds

Once a pack answers on its own unit and register 5639's capacity names a
model, the inverter is granted `Capability.SUNGROW_BATTERY`
(`hybrid_inverter.capabilities.with_sungrow_battery`, held by
`tests/test_capabilities.py`). The battery's power controls then take the
datasheet's conservative power for that model (`battery/power.py`) instead of
BMS current times voltage. The integration and the capability test grant it the
same way.

Which family to look in is the battery's firmware string's word, register 13280: `SBRBCU-S_...` or
`SBHBCU-S_...`, read on a cable and through a dongle alike (`family_of`, `battery/power.py`). It keeps
two SBRs whose sum is an SBH's capacity from being taken for one -- an SBR160 beside an SBR192 reads 35.2 kWh,
within an SBH350's tolerance -- in the power limit, the battery device's name (`SungrowBattery.model`) and `doc/firmware_support.md`'s
pack columns, and, from diagnosis schema 37, a diagnosis's file name (`document_label.battery_word`; older files keep the
capacity-only word, `device-diagnosis/reference.md`, *The battery word*). An [SBH](device-sbh-battery.md) is
granted only with it.

**An SBR064 on an SH-RT is the exception**: Sungrow's manual Ver22 ([summary](../sources/sbr064-256-user-manual-ver22-summary.md)) allows it 20 A there, not the 30 A every
other SBR gets, and the [SH-RT manual](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md) agrees. The integration offers 2160 W there, 20 A at 108 V
(`SBR064_ON_SH_RT_W`, `src/sungrow_modbus/battery/power.py`), and 3240 W on any other inverter; a power the owner typed wins. The one read, on an
[SH6.0RT-20](../sources/sh60rt-20-b001v000p023-3p-anonymous-anon-430531-battery-sbr064-meter-direct-lan-summary.md),
had its BMS allow 30 A both ways and both power limits at 2700 W, so the pack itself doesn't announce the 20 A.
The other models' voltages and powers in the manual are the table's.

## A second pack has units of its own

A [WiNet-S2](device-winet-s.md)'s mDNS record at [bigz2012](installation-bigz2012.md), a house
with two SBR224, names **both** packs, each with its own serial: `battery1` at unit **2 through
the dongle and 200 over the cable**, `battery2` at **3 and 201**
([the reading](../sources/sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)).

The integration's sweep finds a second pack at 3 or 201 (`src/sungrow_modbus/sweep.py`) and makes it a device of its own,
*Battery 2* (`custom_components/sungrow_modbus/entry_subdevices.py`). At [Adam Grieger](installation-adam-grieger.md)'s two SBR192
on 1.2.0b2, by the owner, "all the data for the second stack appears correct" (`.wiki/raw/github-786-839-844-2027-01-02.md`),
and the diagnosis reads it at unit 3 ([the third reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)). The diagnosis asks 3 or 201 for a second pack behind a
first at 2 or 200 and reads its registers into `battery_pack.further_packs` (`document_probes.FURTHER_PACK_PROBES`),
and so does Home Assistant's diagnosis for each pack its sweep found (`diagnosis_document._async_battery_pack`).
**The second pack's map is the first's**, read at bigz2012 through the dongle: unit 2 at 3.6 A, 50.6 % and 11,526.4 kWh
charged, unit 3 at 3.3 A, 51.4 % and 11,401.1 kWh, the currents adding up to the inverter's 6.7 A
([the reading](../sources/sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-2-summary.md)). Over a cable, at 201, none has been read. Nothing
is lost from the inverter's own view -- 5639 already sums the two, below -- and the second device adds
that stack's state of health, its totals and, over a cable, its cell extremes.

**Unit 3 behind a dongle is where a [wallbox](device-wallbox.md) answers** at every house
measured. At this one it is the second battery. Nothing was misidentified, because a device is
identified by [what answers](../concepts/identify-by-what-answers.md) rather than by its unit
number -- the wallbox serial probe at unit 3 gets no answer or a refusal here -- and this is a house where
trusting the number would have been wrong.

## Two packs read as one capacity

Register 5639 reports the **sum of the packs**, while the voltage is one stack's. Two houses with
two packs each show it: [brendan](installation-brendan.md)'s two SBR224 read 44.8 kWh, exactly
2 x 22.4
([the reading](../sources/sh10rs-b000v002p067-1p-brendan-anon-013621-battery-sungrow-winet-lan-summary.md)),
and [Maximo101](installation-maximo101.md)'s two SBR192 read **38.6 kWh** against 2 x 19.2 = 38.4
([the reading](../sources/sh10rs-b000v002p067-1p-maximo101-anon-096514-battery-sungrow-direct-lan-summary.md)).
[bigz2012](installation-bigz2012.md)'s two SBR224 read 44.8 kWh as well, a third house and a
second pair of SBR224.
An [anonymous SH20T](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md)'s two SBR224 read 44.8 kWh too.
The 0.2 kWh over is unexplained and small enough to be the pack's own accounting rather than the
model's nameplate. This is what makes 5639 an unreliable way to name a model where two packs are
fitted: the sum of two can land on another model's figure.

So a sum names no pack. Each stack is rated 30 A at a voltage set by its module count
([the manual](../sources/sbr064-256-user-manual-ver22-summary.md)), and every SBR row of `MODELS`
(`src/sungrow_modbus/battery/power.py`) is 506.25 W per kWh conservatively. **Stacks in parallel do not add their
current**: "Adding stacks increases the capacity only, and the voltage and current remain the same", with the SBR
range at "Max 30A charge/discharge", by Sungrow Australia's cross-reference chart V2.2
(`.wiki/raw/sungrow-au-sbr-sbh-cross-reference-chart-v2-2.md`). Adam Grieger's two SBR192 agree: the BMS reads 30 A
each way and 33047/33048 12500 and 12300 W for both stacks, charging about 10.7 kW
([the third reading](../sources/sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3-summary.md)).
**The integration contradicts this**: it takes 506.25 W per kWh times the sum, 38.4 kWh as 19440 W, which overstates a
parallel site's limit by the number of stacks; T-346 (Parallel stacks power limit) decides what replaces it.
The inverter caps its own battery current (50 A on an SH-T, [its manual](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md)),
and the integration still takes the lower of this and 5628. Where 13280 names the family, a capacity above its largest model, up to four of it, on a whole
number of modules, is read as parallel stacks (`stacks_for_capacity`): that grants `SUNGROW_BATTERY` and the
datasheet limit, where it used to fall back to the BMS (#839,
[Adam Grieger](installation-adam-grieger.md)'s two SBR192 got about 11.9 kW).

## The lifetime totals come with the pack

The inverter's total battery charge and discharge are not counted from its own first day: an
[SH20T](../sources/sh20t-b000v000p073-3p-anonymous-anon-502300-battery-sungrow-module-summary.md) with 867.4 kWh of PV ever generated read 17637.0 kWh charged and 17065.8 discharged, while its
*charge from PV* total, 181.7 kWh, was its own. So a replaced inverter with the old packs goes on from their totals.

## Its state of charge and the inverter's battery level

The pack's own state of charge is the absolute charge iSolarCloud shows. The inverter's battery
level ([register 13023](register-13023.md)) is the charge within the minimum-maximum SoC window,
so it reads lower, and 0 % at the minimum
([gerd, 2026-11-14](../sources/gerd-battery-level-2026-11-14-summary.md)).

## What a dongle does not forward

Through a WiNet-S, the **cells** and **modules** components
(`sbr_battery_cells`, `sbr_battery_modules`) are refused with
`IllegalDataAddressError`. The summary block (current, state of charge,
health, temperature, totals, voltage) answers. Every SBR diagnosis shows
this. The cable path to the same pack reads all three, for example
[gerd](installation-gerd.md) on both paths.

**Not withdrawn by Sungrow, on a cable, on the firmware read so far.** A user reports that Sungrow disabled the
per-module registers before BCU firmware `SBHBCU-S_22011.04.10` (code-imstillalive, issue #786, 2026-12-12 and
2026-12-14, no register named; [the post](../sources/github-786-808-2026-12-14-to-16-summary.md)). No diagnosis has
read that firmware. The cable readings answer on every BCU firmware read so far: they read the per-module cell
extremes, the latest on 2026-12-16 at [ulfben](installation-ulfben.md)'s SBR256, all eight modules, with
`SBRBCU-S_22011.01.30` ([the diagnosis](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan-summary.md)),
as at [firetribe](installation-firetribe.md) and [gerd](installation-gerd.md). A refusal through a dongle is the
dongle's (above).

The battery firmware string (input 2628) is not forwarded either; see
[transport detection](../concepts/transport-detection.md).

## Position words

The four position fields pack a module and a cell into one word,
`(module << 8) | cell` (`src/sungrow_modbus/battery/registers.py`): high bytes
1 to 3 on gerd's three-module SBR096, and up to 4 (`0x401`) on
[sisu70's four-module SBR128](../sources/sh10rt-20-b001v000p023-3p-sisu70-anon-201014-battery-sbr128-meter-direct-lan-summary.md), and up to 7 (`0x703`) on
[a seven-module SBR224](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-403155-battery-sbr224-meter-direct-lan-summary.md),
and all eight on [robbensonmio's SBR256](installation-robbensonmio.md), all over the cable.
`cell_type_module_n` is non-zero for each fitted module and 0 for an empty slot (three at [mahagon](installation-mahagon.md), four at sisu70
and on [an anonymous SBR128](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-376457-battery-sbr128-meter-direct-lan-summary.md),
five on peter-sm's SBR160, seven on the SBR224, eight on the SBR256). The value itself varies:
66, 68, 75 or 76 on most packs, 1 on the SBR256 (BCU `SBRBCU-S_22011.01.27`) and on mahagon's SBR096 (BCU `SBRBCU-S_22011.01.21`), so it is not a
presence flag with one meaning.

## Per-module cell extremes

Registers 10765-10772 are each module's **highest** cell and 10773-10780 each module's
**lowest**, not sixteen single cells (`max_cell_voltage_module_n`, `min_cell_voltage_module_n`).
The owner of the SBR256 showed it in 7 of 7 samples
([issue #788](../sources/robbensonmio-sbr-cell-registers-788-summary.md)), an SBR096 owner in 12 of 12
block reads ([an SBR096 on BCU `.01.30`](../sources/pvsonnenfreund-sbr096-cell-registers-788-summary.md)), and every cable SBR
reading in the corpus agrees: the pack's highest cell equals the module word of the module its
position names, and likewise the lowest (the cable SBR readings in `device-diagnosis/results/inverter/`). So the
pack-wide spread is the pack's highest cell less its lowest, which the integration shows as **Cell
voltage spread** in mV (`SbrBatteryCells.cell_voltage_spread`). Each fitted module's own highest
and lowest cell are diagnostic entities, enabled, created only for the modules
`SbrBatteryModules.fitted_modules` names: those whose cell type is non-zero, which on every cable
reading are exactly the modules that read a voltage (the same readings), and only where the
cell block answered. The block is polled while one of them is enabled or yet to be created
(`custom_components/sungrow_modbus/entry_subdevices.py`, #827); an entry made before that has the ones the
integration had disabled enabled by its minor version 5 (`custom_components/sungrow_modbus/entry_migration.py`). Per-module serials at 10822-10885 read NUL bytes on the SBR256
(BCU `.01.27`) and carry data on [an SBR096 on BCU `.01.30`](../sources/pvsonnenfreund-sbr096-cell-registers-788-summary.md).

## What Sungrow's manual adds

From the user manual Ver22 ([summary](../sources/sbr064-256-user-manual-ver22-summary.md)), not measured here:

- It charges at 0 to 55 C and discharges at -20 to 55 C. Up to four systems go in parallel through a combiner box, which
  is not sold in the EU.
- The manual asks for a lower SoC limit of 5 to 50 % and an upper one of 50 to 100 %. The integration's *Battery min SoC*
  goes down to 0 (`scripts/generate/tables/writes.py`).
- Its fault text allows 2 to 6 modules on a single-phase inverter and its list leaves out the SH8.0/10RS, yet SH10RS
  houses here run an SBR224 of seven ([brendan](installation-brendan.md), [bigz2012](installation-bigz2012.md)).
- The app can heat the battery in winter, from the grid too where purchase is allowed ([iSolarCloud manual](../sources/isolarcloud-user-manual-v146-summary.md)): grid
  import without a charge in the cold can be this.
- *Battery augmentation* in the app charges or discharges the pack by itself to match new modules: a forced charge
  nobody's automation started.
- The app's numeric fault codes are in the raw note. They are iSolarCloud's, not the bits of the inverter's fault words
  (`src/sungrow_modbus/hybrid_inverter/faults.py`).
