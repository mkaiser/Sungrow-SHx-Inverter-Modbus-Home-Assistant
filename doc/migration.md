# Which migration path is yours

What moves to the integration, from each version you can come from. The steps
themselves, and the way back, are in [integration_migration.md](integration_migration.md).

![Upgrade paths: a pre-release is updated and keeps its IDs. From either YAML file you remove the file, restart and add the integration, then choose Move to new IDs, Keep the old IDs or Start fresh. The standard path, highlighted, goes from the current YAML file through Move to new IDs, with their history, to device-scoped IDs, which are recommended; the YAML package's IDs are marked legacy. Two dashed frames mark what you choose: the three answers in the setup wizard, and switching later under Settings, Devices & services, Sungrow Modbus, Configure, Entity IDs, in either direction. To device-scoped IDs all history moves along; to the YAML package's IDs, old history there continues and the newer stays behind, and where there is none all of it moves along.](images/migration_paths.drawio.svg)

Where a YAML package was here, setup asks what to do with its sensors:

| Your answer | Entity IDs | History and statistics | Dashboards and automations |
| --- | --- | --- | --- |
| *Move to new IDs, with their history*, **the standard path**, filled in | device-scoped | move to the new IDs | need the new IDs, and so does the Energy dashboard |
| *Keep the old IDs, with their history* | the YAML package's | carry on | carry on |
| *Start fresh* | device-scoped | stay behind under the old IDs | need the new IDs |

| You run now | What has a counterpart in the integration |
| --- | --- |
| [The 2025 YAML file](#from-the-2025-yaml-file) | 110 of its 126 sensors; none of its 17 input helpers |
| [The current YAML file](#from-the-current-yaml-file) | everything but two buttons, a switch and the scenes |
| [A pre-release of the integration](#from-a-pre-release-of-the-integration) | everything: an update changes no ID, and leaving the preview channel keeps them |

**Which YAML file is it?** The 2025 file reads the device address from
`sungrow_modbus_slave` in `secrets.yaml` and has sliders named `input_number.…`.
The current one uses `sungrow_modbus_device_address` and `number.…`. There is
no need to update the YAML package first: both move directly.

An entity is created only where your inverter has the register, so a sensor
your inverter never filled is not there afterwards. Its history stays under its
old ID.

## From the 2025 YAML file

That is `modbus_sungrow.yaml` as kept on the branch
[archive/2025-legacy](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/archive/2025-legacy).

| Your setup | Choose | What happens |
| --- | --- | --- |
| One inverter | *Move to new IDs*, or *Keep the old IDs* | 110 sensors take their history and statistics along, all daily and lifetime energy counters among them |
| One inverter, set up with *Start fresh* before | **Configure** → *Entity IDs* → the YAML package's | the same 110, later |
| Two inverters, the second on `modbus_sungrow_second_inverter_experimental.yaml` | the same, for each | each inverter takes its own history; the second one's old IDs end in `_2` |
| Two inverters, the package gone for more than ten days | *Start fresh* is all that is offered | the recorder no longer has the serial numbers that tell them apart; [how to bring them back](integration_migration.md#more-than-one-inverter) |

### Sensors that had another name in 2025

Most sensors have the same ID in both YAML files. These were renamed in between.
With *Keep the old IDs* they keep the ID you have, so your dashboards go on
working; the name shown is the integration's.

| Your sensor | In the integration |
| --- | --- |
| `sensor.min_soc` | Battery min SoC |
| `sensor.max_soc` | Battery max SoC |
| `sensor.reserved_soc_for_backup` | Battery reserved SoC for backup |
| `sensor.battery_capacity` | Battery capacity high precision |
| `sensor.signed_battery_power` | Battery power (charging positive) |
| `sensor.system_state` | Running state code |
| `sensor.running_state` | Power flow bitmask, which is what that register holds |
| `sensor.load_adjustment_mode_on_off_selection_raw` | Load control mode enable code |

If you move to device-scoped IDs and back later, these come back under the
current YAML file's ID, with their history.

### What does not move

Their history stays under the old ID. Dashboards and automations that use one
need the replacement.

| Your sensor | Why | Use instead |
| --- | --- | --- |
| `sensor.battery_power_raw` | some firmware reports it without the sign, so it is not the same reading | *Battery power* |
| `sensor.meter_active_power_raw`, `sensor.meter_phase_a_active_power_raw`, `sensor.meter_phase_b_active_power_raw`, `sensor.meter_phase_c_active_power_raw` | a second copy of the sensor without `_raw`, which moves | the one without `_raw` |
| `sensor.ems_mode_selection` | a text made from the code, which moves | the dropdown *EMS mode* |
| `sensor.battery_forced_charge_discharge_cmd` | as above | the dropdown *Battery forced charge/discharge* |
| `sensor.load_adjustment_mode_selection` | as above | the dropdown *Load control mode* |
| `sensor.load_adjustment_mode_on_off_selection` | as above | the switch *Load control* |
| `sensor.backup_mode` | as above | the switch *Backup mode* |
| `sensor.export_power_limit_mode` | as above | the switch *Feed-in limit mode* |
| `sensor.monthly_pv_generation_current`, `sensor.yearly_pv_generation_current`, `sensor.monthly_export_current`, `sensor.yearly_export_current` | copies of the sensor of the running month or year | the sensor of that month or year |
| `sensor.global_mpp_scan_manual_raw` | never worked | nothing |

### The input helpers

The 2025 file set the inverter through helpers and automations of its own. The
integration's controls write to the inverter directly. The helpers go with the
file, so automations that set one need the new control.

| Your helper | Use instead |
| --- | --- |
| `input_number.set_sg_min_soc` | the number *Battery min SoC* |
| `input_number.set_sg_max_soc` | the number *Battery max SoC* |
| `input_number.set_sg_reserved_soc_for_backup` | the number *Battery reserved SoC for backup* |
| `input_number.set_sg_forced_charge_discharge_power` | the number *Battery forced charge/discharge power* |
| `input_number.set_sg_battery_max_charge_power` | the number *Battery max charging power* |
| `input_number.set_sg_battery_max_discharge_power` | the number *Battery max discharging power* |
| `input_number.set_sg_battery_charging_start_power` | the number *Battery charging start power* |
| `input_number.set_sg_battery_discharging_start_power` | the number *Battery discharging start power* |
| `input_number.set_sg_export_power_limit` | the number *Feed-in limit* |
| `input_select.set_sg_ems_mode` | the dropdown *EMS mode* |
| `input_select.set_sg_battery_forced_charge_discharge_cmd` | the dropdown *Battery forced charge/discharge* |
| `input_select.set_sg_load_adjustment_mode` | the dropdown *Load control mode* |
| `input_select.set_sg_load_adjustment_mode_on_off` | the switch *Load control* |
| `input_select.set_sg_backup_mode` | the switch *Backup mode* |
| `input_select.set_sg_export_power_limit_mode` | the switch *Feed-in limit mode* |
| `input_select.set_sg_inverter_run_mode` | the actions `sungrow_modbus.start_inverter` and `sungrow_modbus.stop_inverter` |
| `input_select.set_sg_global_mpp_scan_manual` | nothing: it never worked |

A dropdown's values are short codes in the integration, not the texts of the
helper: [scenes.md](scenes.md#if-you-kept-the-old-scenes) shows them.

## From the current YAML file

| Your setup | Choose | What happens |
| --- | --- | --- |
| Any, **the standard path** | *Move to new IDs* | the old sensors move to device-scoped IDs, and their history and statistics move with them. A repair lists each old and new ID, for your dashboards, automations and the Energy dashboard |
| Any | *Keep the old IDs* | every entity the integration also has keeps its ID, history and statistics |
| Any | *Start fresh* | new sensors on device-scoped IDs; the old history stays behind under the old IDs |
| One inverter, set up with *Start fresh* before | **Configure** → *Entity IDs* → the YAML package's | the old IDs and their history, later; from there, the same page moves both to device-scoped IDs |
| Several inverters on `modbus_sungrow_multiple_inverters_<n>.yaml` | *Move to new IDs* or *Keep the old IDs*, for each | each inverter finds its own `_inv_<n>` IDs by its serial number |
| The package removed, its old entities deleted | *Move to new IDs* or *Keep the old IDs* | the same: the recorder still has the history |
| The package gone for more than ten days | *Move to new IDs* or *Keep the old IDs* | long-term statistics carry on; Home Assistant has deleted the detailed history by then, and an energy counter's sum may need [the repair](integration_migration.md#the-energy-dashboard-if-the-gap-was-long) |

| What does not move | Use instead |
| --- | --- |
| The buttons `button.start_inverter` and `button.stop_inverter` | the actions `sungrow_modbus.start_inverter` and `sungrow_modbus.stop_inverter` |
| The switch `switch.sungrow_dashboard_enable_danger_mode` | [the dashboard's own lock](integration_migration.md) |
| The scenes | the modes on the dashboard's **Controls**: [scenes.md](scenes.md) |
| With *Move to new IDs* only: the raw register codes (`Running state raw` and friends) | the sensor without `raw`; the old history stays under the old ID |

[entity_ids.md](entity_ids.md) has every entity with both IDs.

## From a pre-release of the integration

Installed from the preview channel (the `…-preview` repository)? It is
archived: move over with [the five steps](installing.md#coming-from-the-preview-channel),
which bring your entity IDs and their history back. From then on, update as
usual. Entity IDs never change by an update, whichever release the entry was
made with.

| Your entry is on | You want | What happens |
| --- | --- | --- |
| the YAML package's IDs | to stay | nothing to do |
| the YAML package's IDs | device-scoped IDs | **Configure** → *Entity IDs*; history and statistics move with them |
| device-scoped IDs | to stay | nothing to do |
| device-scoped IDs | the YAML package's | **Configure** → *Entity IDs*; works from any pre-release, also if you renamed the device or gave it an area. Where the YAML package's ID still has old history, that continues and the newer history stays under the device-scoped ID; where it has none, the newer history moves along |
| any | to delete the entry and add it again | works too: choose *Keep the old IDs* for the YAML package's IDs, or *Move to new IDs*. The options you set are lost, so **Configure** is the better way |

Two kinds of entity stay where they are when you switch, and the page names them
before anything moves: one whose ID you typed yourself, and one whose new ID
another integration's entity holds.

**On 0.1.80 or older, update before you switch.** Those leave entities behind
whose name has changed since your entry was made.
