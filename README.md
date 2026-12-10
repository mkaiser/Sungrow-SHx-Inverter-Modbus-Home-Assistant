<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/sungrow_modbus/brand/dark_logo.png">
    <img src="custom_components/sungrow_modbus/brand/logo.png" alt="A PV array, an inverter, a battery and a car" width="480">
  </picture>
</p>

# Sungrow Modbus — Home Assistant integration

[![Discord Chat](https://img.shields.io/discord/1127341524770898062.svg)](https://discord.gg/ZvYBejFkm2)

Local control of Sungrow inverters, batteries and wallboxes from Home
Assistant: Modbus over your LAN or WiFi, no cloud required.

> ## ⚠️ Preview. Do not use this branch on a system you care about.
>
> This is the `proper-ha-integration` branch: a rewrite of this project as a
> real Home Assistant integration, released only as previews (`0.1.0aN`).
> Registers can move, entity IDs can change, and nothing here promises
> backwards compatibility yet.
>
> **If you are a normal user, you want [`main`](../../tree/main)** — the YAML
> package, evolved over five years, in use by thousands of people, and the only thing
> that is finished.

## What's new compared with the YAML package

- **All your Sungrow devices, not only a hybrid inverter.** Hybrid inverters
  (SH) with their battery packs, string inverters (SG) and wallboxes each
  become a device of their own. An iHomeManager and a Sungrow Logger are found
  and set up too, with more of their readings to come.
- **Updates arrive through the Marketplace.** No YAML file to copy into your
  configuration and merge by hand: Home Assistant offers the new version, and
  you press *Update*.
- **Set up from a dialog, not a file.** Home Assistant finds an inverter
  behind a WiNet-S by itself, or the integration searches your network; model,
  device address and a cluster's roles come from what the devices answer.
- **Fitted to your model and firmware.** Sungrow changed behaviour between
  firmware versions, and the integration knows which version does what: a
  sensor your inverter does not have is not created at all, rather than
  showing 0 or *unavailable*, and a control such as the PV cut is offered only
  on firmware where it has been seen working.
- **A dashboard in one click.** *Settings → Dashboards → Add dashboard →
  Sungrow Modbus* gives you power flow, battery, inverter and history views,
  and it updates with the integration ([doc/dashboard.md](doc/dashboard.md)).
- **Repairs for broken readings.** If your Energy dashboard shows one hour with
  a huge negative amount after switching, because an energy sum restarted at 0
  after a long gap, the integration notices it and offers under *Settings →
  Repairs* to continue the sum where it left off
  ([doc/integration_migration.md](doc/integration_migration.md)).
- **Your history stays.** It takes over the YAML package's entity ids, so
  recorder history, long-term statistics and dashboards carry on.

The YAML package's [changelog](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/changelog.md)
stays as its history.

## Trying it

It needs Home Assistant 2026.11 or later. This badge opens your own instance
at the preview channel:

[![Open your Home Assistant instance and open the preview channel in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mkaiser&repository=Sungrow-SHx-Inverter-Modbus-Home-Assistant-preview&category=integration)

If your browser does not know your instance, add the channel by hand instead:
**Settings → Marketplace → Add from link**,
`https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant-preview`,
type *Integration*. The Marketplace reads a repository's default branch, and
this one's is the YAML package.
[doc/installing_a_preview.md](doc/installing_a_preview.md) has the steps;
[doc/integration_options.md](doc/integration_options.md) lists every option
under *Configure*, and [doc/integration_help.md](doc/integration_help.md) the
actions, the known limitations and what to try when something fails.

## What this is

A Home Assistant integration on core's Modbus connection, meant to
**replace** the YAML package. The hard requirement is that existing users keep their recorder history, long-term statistics and
dashboards when they switch ([doc/integration_migration.md](doc/integration_migration.md)).

**What it does:**

- All 180 read entities of the YAML package (166 sensors, 14 binary
  sensors), held to it by tests, with the unit and state class of every entry
  they replace; created **only where the hardware has them**.
- **Writes**, each read back at once: the battery's state-of-charge limits and
  charge and discharge power, the export power limit, the EMS mode, forced
  charge or discharge, load adjustment, backup mode, and the forced-charging
  schedule (two windows as times, with a target SoC each). The grid import
  limit, the PV cut, the discharge windows, low-SoC standby and the EV charger
  an inverter manages are offered only on firmware where a write has been
  watched. Start and stop are **actions**, with who may call them yours to
  choose (administrators by default).
- **The battery pack** (SBR or SBH) and **the wallbox** (AC011E-01 /
  AC22E-01, read-only) as devices of their own, behind a WiNet-S or, for the
  wallbox, at its own address over TLS.
- **One shared connection per inverter**, so no external Modbus proxy.
- **Discovered by Home Assistant** behind a WiNet-S, and a wallbox at its
  own address; otherwise set up by **searching the network** or typing the
  address. Model, unit id
  and a cluster slave's role come from what the devices answer.
- **Configurable poll intervals**, per group, from 5 seconds to never.
- **A generator the Sungrow cannot see**: a non-Sungrow inverter behind the
  same meter, added back into the house load.
- **English and German**: names, dialogs and messages follow Home
  Assistant's language; entity ids stay English on every system, so one id
  means the same entity everywhere.
- **Diagnostics** to attach to a bug report, serial and host removed.
- **The diagnosis**, which reads what your installation answers, and the
  **capability test**, which writes each control, checks the inverter acted on
  it and puts everything back
  ([device-diagnosis/README.md](device-diagnosis/README.md)).

An **iHomeManager**, found by the network search or added by its address, gets
an entry of its own, read only: the site's flows, its grid meter and its
settings as set. A **Sungrow Logger** gets one with its diagnosis and nothing
else.

**Not yet:** the Logger's readings (never measured; see
[devices-wanted.md](device-diagnosis/devices-wanted.md)) and writing to the
wallbox's own settings.

[doc/dashboard.md](doc/dashboard.md) is the integration's own dashboard,
with the controls behind a hold-to-unlock lock,
[doc/dashboard_diagnosis.md](doc/dashboard_diagnosis.md) adds it and runs the
diagnosis from it, step by step with screenshots,
[doc/master_slave.md](doc/master_slave.md) sets up a master and its slaves,
[doc/energy_dashboard.md](doc/energy_dashboard.md) says which sensors to pick
for Home Assistant's Energy dashboard,
[doc/evcc.md](doc/evcc.md) connects evcc through Home Assistant,
[doc/architecture.md](doc/architecture.md) is how it is built and why,
[the backlog](backlog/SUMMARY.md) what is open, and
[doc/compatibility.md](doc/compatibility.md) which setups have been diagnosed.

## Developing

Nothing here needs an inverter — there is a simulator.

```bash
scripts/dev/setup.sh       # devcontainer does this for you
scripts/dev/simulate.sh &  # a fake SH10RT on :5020
scripts/dev/develop.sh     # Home Assistant on :8123
```

Or `make setup`, `make sim-bg`, `make dev`. `make` on its own lists every
shortcut, and `make check` runs everything CI gates on.

Then *Settings → Devices & Services → Add integration → Sungrow Modbus
(preview) → I know the address*: host `127.0.0.1`, port `5020`, device
address `1`.

[doc/development.yaml](doc/development.yaml) is the copy-paste runbook:
commands, the dev login, talking to real hardware, and getting the web UI onto
your LAN. [doc/development.md](doc/development.md) explains why things are the
way they are.

## The YAML package

It lives on the [`archive/2026-legacy`](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/archive/2026-legacy) branch,
which is where users should get it.

- [Installation / Configuration](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/installation.md)
- [Migration from versions before 2026](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/migration_guide.md)
- [Usage](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/usage.md) · [FAQ](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/faq.md) ·
  [Help / Troubleshooting](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/help.md)
- [Changelog](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/archive/2026-legacy/doc/changelog.md)

## Register documentation

The mapping follows Sungrow's *Communication Protocol of Residential and Small
Industrial Hybrid Inverter*, **V1.1.16**, available from Sungrow support. If you
have a newer version, say so in the [discussions](../../discussions).

## Help and contributions

- [GitHub discussions](../../discussions) for questions, or
  [Discord](https://discord.gg/ZvYBejFkm2).
- [GitHub issues](../../issues) for bugs; attach a **diagnostics download**,
  which carries no serial and no address.
- **A diagnosis of your installation** is the most useful contribution, one that
  says everything works included: send it to
  [the diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786).

## Related work

- **[HA Modbus Manager](https://github.com/TCzerny/ha-modbus-manager)**
- **[Sungrow Wallbox](https://github.com/Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant)**
- **[Sungrow Logger 1000a](https://github.com/RafAustralia/Sungrow-Logger1000a-Modbus)**
- **[Chint DTSU666 Modbus](https://github.com/RafAustralia/Chint-DTSU666-20-modbus/)**
- **[EVCC](https://github.com/Hoellenwesen/home-assistant-configurations)**
- Sungrow document collections
  [by bohdan-s](https://github.com/bohdan-s/Sungrow-Inverter) and
  [by Gnarfoz](https://github.com/Gnarfoz/Sungrow-Inverter)

## Reuse and attribution

MIT: use this, change it, ship it commercially. Beyond the licence, one
request — **name where it came from** when code, a register map, a wiki page
or a measurement from here reaches your project or your answer to somebody's
question. The addresses were measured on real installations, and attribution
is the thread back to the firmware each finding holds on.
[doc/attribution.md](doc/attribution.md) says it in full, agents included.

## Acknowledgements

Five years of this project is the work of many people — everyone who filed a
register correction, tested a firmware, or answered a question in the
discussions. The YAML package's history is theirs.

The wallbox registers are nobody's official document, and two projects worked
theirs out by measurement:

- **[Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant](https://github.com/Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant)**,
  used here with its author's permission. Its charging-status enum is the one
  thing a single session cannot yield: watching a car finish charging shows
  the status settle on `6`, and only that table says `6` is *Completed*
  rather than idle.
- **[KevinD987/sungrow-ac011e](https://github.com/KevinD987/sungrow-ac011e)**
  (MIT), which publishes its register map with confidence marks and says
  plainly that nothing in it is manufacturer-confirmed. Its VERIFIED entry
  for the control-pilot voltage turned a hypothesis here into a second,
  independent measurement — on a different model.

[`doc/wallbox_registers.md`](doc/wallbox_registers.md) compares all three,
register by register, and says which of them holds each line.

The dashboard's power flow and the day's energy flow are drawn by two cards
from one author, published under the MIT licence:

- **[Power Flow Card Plus](https://github.com/flixlix/power-flow-card-plus)** and
  **[Energy Flow Card Plus](https://github.com/flixlix/energy-flow-card-plus)**
  by flixlix, from the [flixlix-cards](https://github.com/flixlix/flixlix-cards)
  collection. They come with the integration, under names of their own, so a
  copy you installed yourself is left alone.
