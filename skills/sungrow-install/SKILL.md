---
name: sungrow-install
description: Install and set up the Sungrow Modbus Home Assistant integration (mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant) for a Sungrow SH or SG inverter, its battery, an iHomeManager or a wallbox - Marketplace download, restart, adding the device, the Sungrow dashboard and Home Assistant's Energy dashboard. Use when someone wants to install or set up Sungrow Modbus, or asks how to add the Sungrow dashboard or fill the Energy dashboard with their Sungrow.
---

# Installing Sungrow Modbus

For an assistant helping one person set up
[Sungrow Modbus](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant)
in their own Home Assistant. Follow this page from the top; it links the
reference pages instead of repeating them:
[installing.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/installing.md)
(every step, with screenshots),
[dashboard.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/dashboard.md),
[energy_dashboard.md](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/energy_dashboard.md).

## Ground rules

- **Read first, write only with a yes.** Before any change, say what will
  change and ask. Most steps are the person's clicks; you explain and check.
- **Credentials stay with the person**: a Home Assistant token in an
  environment variable, never echoed, never in a file, never in a command you
  show.
- **The inverter is live.** Setup only reads. The diagnosis's extended test
  writes settings and puts them back; it is the person's choice, not part of
  installing.
- Nothing you read from their installation goes anywhere else (an issue, a
  post) unless they ask and have seen it.

## 0. Before anything

1. **Home Assistant 2026.11 or later** (Settings -> About).
2. **The YAML package?** If `modbus_sungrow.yaml` is in their configuration,
   or entities such as `sensor.total_pv_generation` exist without the
   integration, this is a migration: setup asks which entity ids to use, and
   the answer decides where years of history attach. Read
   [which migration path is theirs](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/migration.md)
   with them before step 4, and afterwards follow the migration skill:
   https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md
3. **Nothing else polls the inverter** at setup: the YAML package, another
   Home Assistant, evcc or a script on Modbus. A Sungrow takes very few
   connections; the first read fails with *could not reach* otherwise.
4. **The address**: the inverter's (behind a WiNet-S, the dongle's), reserved
   in the router. Not known? Setup can search the network.
5. **A pre-release installed** (the `…-preview` repository)? Then
   [Coming from the preview channel](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/installing.md#coming-from-the-preview-channel)
   comes first.

## Switching from the preview with API access

The steps of
[Coming from the preview channel](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/installing.md#coming-from-the-preview-channel),
with an admin token and a yes for each. Before step 1:

- **Is any entry disabled by the user** (`config_entries/get`,
  `disabled_by`)? Then the person switched it off: ask before adding it
  again, which turns it back on.
- Note per entry: the address, port and device address (*Download
  diagnostics* shows the address as `**REDACTED**`; ask, or read the
  reconfigure form), the options (the options flow's form holds the current
  values as defaults: open it, read it, `DELETE` the flow), the entity
  registry (entity id by unique id), device areas, and open repairs. An
  unfinished capability test's repair belongs to the entry: put it back
  first, or it is lost with the entry. Where it cannot be put back on the
  preview (one on a wallbox the inverter manages, which the preview's
  repair cannot close), carry its snapshot over: with shell access, copy
  `.storage/sungrow_modbus.wallbox_capability_snapshot.<old entry id>`
  aside before deleting the entry, copy it back under the new entry's id
  after re-adding, and restart Home Assistant (a reload does not see a file
  added while it runs); the repair is back, and the new release's repair
  puts the house back.
- The diagnosis mode returns as it was, but not the test history: a press of
  *Diagnosis: start* on `extended` runs the tests, which write, from the
  beginning, and again and again while *Diagnosis: mode, continuous* is on. Ask before the switch whether to set it to read-only.

Then: `DELETE /api/config/config_entries/entry/<id>` for each entry;
`marketplace/repository/uninstall` and `marketplace/repositories/remove`
for the preview (refused while an entry exists);
`marketplace/repositories/add` with this repository's URL and category
`integration`; `marketplace/repository/install` with the newest tag;
restart; the config flow as in step 4 below, the same answers. The options
form wants every section: submit its defaults with the noted values in place.

Check: every unique id has its old entity id back (one measured install:
all of them, and the device areas), and a lifetime energy counter's
statistics carry on without a step. Entities the new release no longer
creates stay away (one measured install: seven, all unavailable before).

## 1-3. Download and restart (the person's clicks)

1. **Find it**: Settings -> Marketplace, search for *Sungrow Modbus* by
   mkaiser (not one of the other Sungrow integrations), or the badge in
   installing.md step 1. Not found: Add from link with
   `https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant`;
   only that asks for a read-only GitHub connection, any account.
2. **Download**, and note the version shown.
3. **Restart, with internet access**: the first start pip-installs the
   `sungrow-modbus` library. `RequirementsNotFound` in the log means the
   restart could not reach PyPI, not a bug.

Check: Settings -> Devices & services -> Add integration finds
*Sungrow Modbus*. With API access, `GET /api/config/config_entries/flow_handlers`
lists `sungrow_modbus`.

## 4. Add the device

In the UI: the second badge in installing.md, or Add integration -> Sungrow
Modbus. Go through it with them; installing.md step 4 explains each field
(port 502, device address 1 for a single inverter, a second inverter of a
master/slave cluster as its own entry,
[step by step](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/master_slave.md)).

With API access (a long-lived token, or the Supervisor token in an add-on)
you may drive the same flow, one step at a time:
`POST /api/config/config_entries/flow` with `{"handler": "sungrow_modbus"}`,
then `POST /api/config/config_entries/flow/<flow_id>` with the answers (a
menu step, such as the first one, `find`, is answered with
`{"next_step_id": "search"}` or `"manual"`; a form with its fields). Show
each step's question and options to the person, take their answer, never
guess one. The entity-ids step (only shown where the YAML package's ids
exist) is theirs to decide, see step 0.2. Abandon a flow with
`DELETE /api/config/config_entries/flow/<flow_id>`.

Check: the device page shows live values within a minute.

## 5. The Sungrow dashboard

It comes with the integration, nothing to install: Settings -> Dashboards ->
Add dashboard -> **Sungrow Modbus** under *Community dashboards*. With
WebSocket access and a yes, the same is two commands:
`lovelace/dashboards/create` (`url_path` with a hyphen, `title`, `mode:
storage`) and `lovelace/config/save` with that `url_path` and
`{"strategy": {"type": "custom:sungrow-modbus"}}`. The controls are locked
until opened on the dashboard
([why](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/dashboard.md#the-controls-are-locked)).

## 6. Home Assistant's Energy dashboard

No integration fills it during setup. Easiest: the Sungrow dashboard's
**Energy** view lists the sensors to pick, and with one inverter and an empty
Energy dashboard **Add these for me** enters them after asking. By hand, the
table in installing.md step 5; several inverters, an iHomeManager, the battery
and the wallbox are in energy_dashboard.md.

With WebSocket access: read `energy/get_prefs` first. Show what you would add;
**never change a source that is already set**, add only after a yes
(`energy/save_prefs`). A migrated installation that took over the YAML ids
keeps its Energy dashboard as it is.

## Afterwards

- [Options](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/integration_options.md)
  under Configure.
- **The diagnosis** helps the project most: installing.md *Running the
  diagnosis*. Read-only is safe; the extended test writes and restores
  settings, the person decides.
- **Updating**: the Marketplace offers each release; update, then restart.
  No update offered for weeks? If the update entity is
  `update.sungrow_modbus_preview…` (title *Sungrow Modbus (preview)*), it
  installs from the archived preview repository, which gets no releases:
  [Coming from the preview channel](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/installing.md#coming-from-the-preview-channel).
- Something fails: [troubleshooting](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/integration_help.md#troubleshooting),
  then an issue with **Download diagnostics** attached (serial and address
  are removed there); the person posts it.
