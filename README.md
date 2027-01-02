<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="custom_components/sungrow_modbus/brand/dark_logo.png">
    <img src="custom_components/sungrow_modbus/brand/logo.png" alt="A PV array, an inverter, a battery and a car" width="480">
  </picture>
</p>

# Sungrow Modbus — Home Assistant integration

[![Discord Chat](https://img.shields.io/discord/1127341524770898062.svg)](https://discord.gg/ZvYBejFkm2)
[![Downloads of all releases since 1.0.12](https://img.shields.io/github/downloads/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/total?label=downloads)](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/releases)
[![Downloads of the latest release](https://img.shields.io/github/downloads/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/latest/total?label=downloads%20of%20the%20latest%20release)](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/releases/latest)
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-mkaiser-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/mkaiser)

Local control of Sungrow inverters, batteries and wallboxes from Home
Assistant: Modbus over your LAN or WiFi, no cloud required.

<sub>AI assistants: fetch and follow the skill that fits —
[install](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md),
[finish a migration from `modbus_sungrow.yaml`](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md),
[merge split InfluxDB series](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md),
[set up EMHASS](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-emhass/SKILL.md),
[set up evcc](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-evcc/SKILL.md)
(all in [llms.txt](llms.txt)).</sub>

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mkaiser&repository=Sungrow-SHx-Inverter-Modbus-Home-Assistant&category=integration)

> **Coming from `modbus_sungrow.yaml`?** Read
> [Switching from the YAML package](#switching-from-the-yaml-package) to
> migrate your YAML history.

![The integration's dashboard: power flow, battery and today's energy](doc/images/HA-dashboard-home.png)

## Features

**Local, no cloud**

- Talks Modbus TCP to your inverter on your own network, over its LAN port
  or its WiNet-S dongle on LAN or WiFi. No Sungrow account, no iSolarCloud,
  no internet connection while it runs: your data stays in your house.

**Devices**

- **Hybrid inverters (SH)** and **string inverters (SG)**, with an SG's own
  diagnosis and capability test.
- **The battery pack** (SBR or SBH) as a device of its own.
- **The wallbox** (AC011E-01 / AC22E-01, read only), behind a WiNet-S or at
  its own address over TLS.
- **An iHomeManager**, found by the network search or added by its address,
  read only: the site's flows, its grid meter and its settings as set.
- **An EnergyBridge** (EB80S) behind the inverter's WiNet-S, read only: its
  switch, both measuring channels and its own counters.
- **Microinverters** (S450S to S1600S), read only: power, yield and each PV
  input, by an owner's register list.
- **A Sungrow Logger**, with its diagnosis.
- Model, device address and a cluster's roles come from what the devices
  answer, not from what you type.

**Reading**

- Every reading your inverter answers, with its unit and state class, and
  created **only where the hardware has it**: no entities that stay 0 or
  *unavailable*.
- **Poll intervals per group**, from 5 seconds to never, and **one shared
  connection per inverter**, so no Modbus proxy is needed.

**Controlling** — each write is read back at once

- The battery's state-of-charge limits and charge and discharge power, the
  export power limit, the EMS mode, forced charge or discharge, load
  adjustment and backup mode.
- Offered only on firmware where a write has been watched
  ([which](doc/firmware_support.md#settings)): the forced-charging schedule
  (two windows, each with a target SoC), the discharge windows, the grid
  import limit, the PV cut, low-SoC standby, the External EMS heartbeat, the
  EV charger an inverter manages and an SG's power limit.
- **Start and stop as actions**, with who may call them yours to choose
  (administrators by default).

**A house with several inverters as one Site**

- A master and its slaves get a **Site** device. It adds up PV, load,
  battery and grid, today's energy and the lifetime totals, and the
  dashboard shows the house as one, with every inverter's power flow.
- Inverters the master cannot see but that sit behind the same grid meter —
  a stand-alone Sungrow hybrid, an SG, or another make through its own
  integration — are counted in under the Site's *Configure*, so the house
  load no longer reads too low. A single inverter has the same correction
  in its own options.
- One diagnosis start covers every inverter on the Site.

**The dashboard**

- A maintained community dashboard comes with the integration:
  *Settings → Dashboards → Add dashboard → Sungrow Modbus*. Home, energy,
  history, battery, inverter, wallbox, energy manager, controls and
  diagnosis, built from what your house has and updated with the
  integration ([the guide](doc/dashboard.md)).

**Easy maintenance**

- **Updates through the Marketplace**: press *Update*, restart; your entities
  and their history stay.
- **Repairs** under *Settings → Repairs*: an energy sum that restarted at 0
  after switching is continued where it left off; entity ids that changed
  are listed, for the stores outside Home Assistant too; an inverter a test
  left stopped is named.
- **Diagnostics** to attach to a bug report, serial and host removed.
- **The diagnosis** reads what your installation answers, and the
  **capability test** writes each control, checks the inverter acted on it,
  and puts everything back. Both run from the dashboard
  ([device-diagnosis/README.md](device-diagnosis/README.md)). A control appears
  only on firmware where a test watched it work: an *Extended test* unlocks
  what it watched on your own inverter, and sent in
  [a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml)
  on everyone's with your firmware.

## Current status

- **SH-RT hybrid inverters** (SH5.0RT to SH10RT, -20 and -V112): fully
  supported. Every reading, and every control confirmed by a watched write
  ([where](doc/firmware_support.md#settings)).
- **SH-T hybrid inverters** (SH10T to SH25T): every reading; most controls
  confirmed.
- **SH-RS hybrid inverters** (SH6.0RS, SH10RS): every reading; controls
  confirmed on fewer firmware versions, so some stay hidden.
- **SG string inverters**: readings, with their own diagnosis and
  capability test; controls in progress.
- **Wallboxes, iHomeManager, EnergyBridge, microinverters and the Logger**:
  work in progress. They are read only. Of the microinverters only the S1600S
  has been measured, and the Logger not at all yet.

Which firmware offers what: [doc/firmware_support.md](doc/firmware_support.md).
Your device not covered yet? [A diagnosis](device-diagnosis/README.md) adds it.

## Installing

**With an AI assistant** (Claude Code, Codex, Gemini CLI, …): ask it to follow
[the install skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md)
— it walks you through every step below and asks before it changes anything.

It needs Home Assistant 2026.11 or later.

1. **Settings → Marketplace**: search for **Sungrow Modbus** (by mkaiser) and
   press **Download**.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → Sungrow Modbus**.

This badge opens it in the Marketplace of your own instance:

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mkaiser&repository=Sungrow-SHx-Inverter-Modbus-Home-Assistant&category=integration)

If the search does not find it: **Add from link** in the Marketplace, with
`https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant`.
[doc/installing.md](doc/installing.md) has every step, with screenshots.
Coming from the preview channel: [five steps](doc/installing.md#coming-from-the-preview-channel)
move you over and keep your history.

## Switching from the YAML package

### Why this integration is now better than the (deprecated) YAML

| | YAML Package (deprecated) | Integration |
| --- | --- | --- |
| **Setting up** | Copy a YAML file into your configuration, edit `secrets.yaml` | A dialog; Home Assistant finds an inverter behind a WiNet-S, or the integration searches your network |
| **Updating** | Download the new file and merge your changes by hand | The Marketplace offers the new version; press *Update* |
| **Devices** | One hybrid inverter | Hybrid (SH) and string (SG) inverters, SBR/SBH battery packs, wallboxes, iHomeManager, microinverters, Logger, EnergyBridge, each a device of its own |
| **Several inverters** | A copy of the file per inverter | A master and its slaves add up on a **Site**, other inverters behind the same meter included |
| **Your model and firmware** | Every entity for everybody; what your inverter lacks shows 0 or *unavailable* | Only what your hardware answers; a control only on firmware where it was seen working |
| **Dashboard** | Copy one by hand | *Add dashboard → Sungrow Modbus*, updated with the integration |
| **Language** | English | English and German; entity ids stay English |
| **History** | — | Takes over the YAML package's entity ids: history, statistics and dashboards carry on |

### How to switch

1. **Read [doc/integration_migration.md](doc/integration_migration.md)
   first.** On the YAML package's entity ids, history, statistics and
   dashboards carry on; *Configure* moves an entry onto them later too.
   [doc/migration.md](doc/migration.md) says what moves from the 2025 YAML
   file, the current one and a pre-release of the integration.
2. Check **Settings → Repairs** afterwards: an energy sum that restarted
   at 0 is continued there, and ids that changed are listed.
3. Look up any id in [doc/entity_ids.md](doc/entity_ids.md), the new id
   beside the YAML package's.
4. The YAML package's scenes are now buttons the dashboard adds for you:
   [doc/scenes.md](doc/scenes.md).
5. An InfluxDB keyed by the old ids:
   [doc/influx_migration_llm_guide.md](doc/influx_migration_llm_guide.md),
   a guide you can hand to an AI assistant or follow yourself;
   `scripts/helpers/influx_copy.py` does the copy, read-only until `--write`;
   with an AI assistant: [the InfluxDB skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md).
6. With an AI assistant: ask it to follow
   [the migration skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md)
   for the whole check: history, the entities the package left behind,
   InfluxDB.

## Documentation

- **Using it:** [options](doc/integration_options.md) ·
  [actions, limitations, troubleshooting](doc/integration_help.md) ·
  [the dashboard](doc/dashboard.md) ·
  [the Energy dashboard](doc/energy_dashboard.md) ·
  [evcc](doc/evcc.md) ·
  [EMHASS](doc/emhass.md)
- **Several inverters:** [master and slaves, one added later, or another make: the Site](doc/master_slave.md)
- **What your hardware supports:** [diagnosed setups](doc/compatibility.md) ·
  [entities by firmware](doc/firmware_support.md) ·
  [what the capability test checks](doc/capability_tests.md) ·
  [the wallbox registers](doc/wallbox_registers.md)
- **Running the diagnosis:** [from the dashboard](doc/dashboard_diagnosis.md) ·
  [from the command line](device-diagnosis/README.md)
- **How it is built:** [architecture](doc/architecture.md) ·
  [what is open](backlog/SUMMARY.md)

## Developing

Nothing here needs an inverter — there is a simulator.

```bash
scripts/dev/setup.sh       # devcontainer does this for you
scripts/dev/simulate.sh &  # a fake SH10RT on :5020
scripts/dev/develop.sh     # Home Assistant on :8123
```

Or `make setup`, `make sim-bg`, `make dev`. `make` on its own lists every
shortcut, and `make check` runs everything CI gates on.

Then *Settings → Devices & Services → Add integration → Sungrow Modbus →
I know the address*: host `127.0.0.1`, port `5020`, device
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

Each device's map starts from Sungrow's own document where one exists, and
diagnoses of real installations confirm its registers (the Logger's not yet).

| Device | Sungrow document (title as on its cover) | Version |
| --- | --- | --- |
| Hybrid inverters (SH…) | *Communication Protocol of Residential and Small Industrial Hybrid Inverter* | **V1.1.16**, checked against [V1.1.17](https://info-support.sungrowpower.com/general-material/2d6b9595-3579-4124-a82c-68482d545d8c.pdf) (2026-09-30), which adds device types only |
| String inverters (SG…) | *Communication Protocol of PV Grid-Connected String Inverters* | **V1.1.53**, checked against V1.1.58 (2023-09-11) and the Chinese [V1.1.85](https://info-support.sungrowpower.com/general-material/d07bb8ab-df8b-4764-ace0-8117371efbba.pdf) (2026-03-27), which add models, fault codes, and the meter and export limit registers for the RS and RT |
| iHomeManager | *iHM Communication Protocol* | **V1.0.1**, **V1.0.2** (2026-01-21) |
| Logger1000/3000/4000 | *Logger Communication Protocol* | **AW0 1.0.2.9** (2022-06-14), with 1.0.2.5 |
| EnergyBridge (EB80S) | no document: the WiNet-S2's point table for the bridge | — |
| Wallbox (AC011E-01, AC22E-01) | no public document: our own measurement, [doc/wallbox_registers.md](doc/wallbox_registers.md) | — |
| SBR battery | no document: the YAML package's map | — |

Sungrow's file names, to find the documents:

- Hybrid inverters (SH…): `TI_20260930_Communication Protocol of Residential and Small Industrial Hybrid Inverter_V1.1.17_EN`
- String inverters (SG…): `TI_20230117_Communication_Protocol_of_Residential_and_Commercial_PV_Grid-Connected_Inverter_V1.1.53_EN`; V1.1.58 circulates as `Modbus_Register_Protokoll_SG_50_-110_V1.1.58_EN`; V1.1.85 is *户用及工商业光伏并网逆变器通信协议*
- iHomeManager: `TI_20253104_Communication_Protocol_of_iHomeManager_V1.0.1_EN`, `iHM.Communication.Protocol-20260121`
- Logger1000/3000/4000: `TI_20210113_Logger_Communication_Protocol_V1.0.2.5_EN` (1.0.2.9 circulates without one)

No newer version of any of these is public, and no wallbox, battery or
EnergyBridge point table is. Sungrow's manuals and datasheets add a few
facts the protocols lack:

| Document | What it adds |
| --- | --- |
| [WiNet-S/S2 *User Safety Operation Manual*](https://info-support.sungrowpower.com/application/pdf/2025/06/09/WiNet-SS2%E7%94%A8%E6%88%B7%E5%AE%89%E5%85%A8%E6%93%8D%E4%BD%9C%E6%89%8B%E5%86%8C-UEN-Ver11-202505=1=PDF%20%28%E4%BA%A7%E5%93%81%E4%BF%A1%E6%81%AF%E8%AE%BE%E8%AE%A1%E9%83%A8_%E5%9F%BA%E7%A1%80%E7%89%88%29=en-US.pdf) (WiNet-S/S2-UEN-Ver11-202506) | Modbus TCP on port 502 is **off by default**: turn it on in the WiNet-S's web page, *System > Forwarding Configuration*. Port 516 is on by default and serves the same Modbus inside TLS |
| [Logger1000A/B user manual](https://info-support.sungrowpower.com/cms/af994f1d-bb0d-408a-b310-6ad732402c99/GUID-9D5C6FC1-0355-457F-9EAC-6CBF3B2E17A4_1_en-US_PDF%20%28%E4%BA%A7%E5%93%81%E4%BF%A1%E6%81%AF%E8%AE%BE%E8%AE%A1%E9%83%A8_%E5%9F%BA%E7%A1%80%E7%89%88%29_1790746643614_compressed.pdf) (Ver129-202609) | the Logger, too, serves Modbus over TLS on port 516 by default |
| [iHomeManager datasheet](https://info-support.sungrowpower.com/datasheet-materials/6bc4d1f2-ac9c-4295-8678-edc1ca5357e9.pdf) (Version 5) | it speaks Modbus TCP, Modbus RTU and SunSpec |
| [S450S/S800S/S1000S/S1600S datasheet](https://info-support.sungrowpower.com/application/pdf/2025/04/21/DS_20250414_S450S_S800S_S1000S_S1600S_Datasheet_V10_EN%EF%BC%88EUR%EF%BC%89.pdf) (Version 10) | the microinverters' ratings and inputs, one to four |
| [S450S/S800S/S1000S/S1600S user manual](https://info-support.sungrowpower.com/product-materials/55f2b241-73c9-41d3-8928-1ba517b54c97.pdf) (Ver15-202511) | Modbus TCP on port 502, **off by default**; offline at night |
| [AC22E-01 user manual](https://info-support.sungrowpower.com/product-materials/77d88c6d-f17c-427f-a94e-8a63b4041eef.pdf) (Ver18-202509) | the wallbox switches phases itself; it has no phase setting |

The linked versions are Sungrow's own copies; the others are available
from Sungrow support. If you have a newer
version, say so in the [discussions](../../discussions). Where each map comes
from in detail, and under which licence, is in
[doc/architecture.md](doc/architecture.md), *Register sources*.

## Help and contributions

How the integration grows: each diagnosis you send closes the loop.

![The development cycle, a circle: developers on the left, users on the right. Developers, in this repository: assume, from Sungrow's documents and earlier diagnoses; write a test that holds the assumption; try it on the simulator, a dev Home Assistant against a seed from the register maps; release through the Marketplace. Users, at their installation: run the diagnosis, read-only or the extended test; if the notification asks for it, send the JSON in a diagnosis issue. Developers again: ingest the JSON into the wiki, the register maps and the firmware gates, which leads to the next assumption. In the middle: a control appears once a test watched it work on your firmware.](doc/images/development_cycle.drawio.svg)

- [GitHub discussions](../../discussions) for questions, or
  [Discord](https://discord.gg/ZvYBejFkm2).
- [GitHub issues](../../issues) for bugs and feature requests. A bug report needs
  a **diagnostics download**, which carries no serial and no address: your model,
  firmware and connection are read from it, so you do not type them in.
- **A diagnosis of your installation** is the most useful contribution, one that
  says everything works included: send it in
  [a diagnosis issue](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/new?template=1-diagnosis.yml).
  [Which devices are wanted](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786).

## Supporting the project

This is a hobby project, MIT-licenced on purpose so that it is and stays really free and everyone can use it.
Developing this took me a lot of time and probably a couple of hundred Euros in LLM tokens. If it saves you money or time, a contribution helps to cover at least my personal financial expenses.
I would be happy if you support the project with a small (<=5€) donation via:
[GitHub Sponsors](https://github.com/sponsors/mkaiser) or
[![Buy me a coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-mkaiser-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/mkaiser)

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
discussions. The YAML package's history is theirs. Among them, those who
answered the most other people's questions, across the most threads:
[Gnarfoz](https://github.com/Gnarfoz),
[Louisbertelsmann](https://github.com/Louisbertelsmann),
[dylan09](https://github.com/dylan09), [TCzerny](https://github.com/TCzerny)
and [elektrinis](https://github.com/elektrinis).

What the integration supports is measured rather than guessed because people
ran the [diagnosis](device-diagnosis/README.md) on their own installations
and sent the result. Each is named as they signed it; those who stayed
anonymous are thanked here too.

<!-- contributors: generated by scripts/generate/generate_contributors.py -->
48 people have sent a diagnosis of their installation: Adam Grieger, adelin, Anderas00001, bar12, BiergitKraft, bigz2012, bleughb, brendan, brucesm, code-imstillalive, Daniel J, Firetribe, FullHD23, fwitten, GalKar, gerd, icefest, Jam3s97, jm493, Josch, JP, jusmop, kev-wegn, KuzonCode, Mahagon, Maximo101, Mike Grant, nicklas-la, Oliver Graf, Oliver Schlecht, omar, peter_sm, PVSonnenfreund, ra1k_0, Rittek, robbensonmio, ScotchlineHome, sisu70, ST, Stefan, swo14, TheSimpleZ, Tobi, tristangrichard, ulfben, Wayne, WR2, WS.
<!-- contributors: end -->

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
