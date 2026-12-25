<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="doc/images/dark_logo.png">
    <img src="doc/images/logo.png" alt="A PV array, an inverter, a battery and a car" width="480">
  </picture>
</p>

An *easy-to-use YAML-based integration* for several Sungrow inverters for Home Assistant. 

[![Discord Chat](https://img.shields.io/discord/1127341524770898062.svg)](https://discord.gg/ZvYBejFkm2)

# 2026-12-22 "The integration is released: version 1.0.0"

The Sungrow Modbus integration is released and replaces this YAML package. The package is retired on this branch: it keeps working, but gets no further changes. Install the integration from [`main`](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant#installing); [moving from the YAML package](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/integration_migration.md) carries your recorder history, statistics and dashboards over.

**With an AI assistant** (Claude Code, Codex, Gemini CLI, …): ask it to follow [the install skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md) to set the integration up, [the migration skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md) to finish the move from this package, or [the InfluxDB skill](https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md) to copy InfluxDB history to new entity ids. It reads first and asks before every change.

# 2026-11-07 "A real Home Assistant integration is coming"

A Home Assistant integration to replace this YAML package is being built on the [`proper-ha-integration`](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/proper-ha-integration) branch, and is targeted for **December 2026**. It keeps your entity ids, so your recorder history, statistics and dashboards carry on across the switch. **Nothing changes for you now:** this package keeps working and is maintained until the integration has everything it has.
The integration will support multiple inverters, meters, wallboxes, logger and iHomeManager units.
A guide for the move comes with the release.
If you are new, you can still install it like described in the README and quickly migrate later.
Own a Sungrow device and want to help? Run the survey ([#786](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786)).

# 2026-10-30 "A proper Home Assistant integration is coming: help with a device survey"

A HACS-based integration that will supersede this YAML package, with a migration path that keeps your entity IDs and history, is in development on the [proper-ha-integration](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/proper-ha-integration) branch. Sungrow publishes no firmware changelogs, so it is built from surveys of real devices. **If you can, run one and attach it to [the survey issue #786](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786)**, which explains how. Nothing changes for this YAML package.

# 2026-01-10 "small breaking change: new parameter in secrets.yaml"

With the newest version you need to add ```sungrow_modbus_wait_milliseconds``` to your secrets.yaml. Choose 5 ms for LAN, 20 or higher for WiNet-S. This hopefully fixes some stability issues with WiNet-S connections. 

Sorry, I forgot to migrate this patch from the old version :/ 

# 2026-01-01 "Version 2 of modbus_sungrow.yaml"

After five years of continuous development with maintained backwards compatibility, this integration reached its limits. With the help of @theunknown86 and several others, this yaml-based integration was rebased on a better and more flexible codebase. It still remains yaml-based and not a "full" Home Assistant integration, but can now support different Sungrow models with their specific features ("quirks"). As long there is no "real integration" available, I will continue to maintain the new yaml file. 

**The migration to the new version requires a few manual steps, see [migration guide](doc/migration_guide.md).**

The old version will be archived in the separate branch [2025-legacy](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/2025-legacy). The "dev"-branch which was tested now by several users is now the "main"-branch.


# Contents
- [1. Overview](#1-overview)
- [2. Documentation](#2-documentation)
    - [Changelog](doc/changelog.md)
    - [Installation / Configuration](doc/installation.md)
    - [Migration guide from 2025er version](doc/migration_guide.md)
    - [Dashboard Setup](doc/dashboard.md)
    - [Usage Instructions](doc/usage.md)
    - [FAQ, Troubleshooting, Known Issues](doc/faq.md)  
- [3. Support](#3-support)
- [4. Visual impressions](#4-visual-impressions)
- [5. Tested configurations](#5-tested-configurations)
- [6. Status and future work](#6-status-and-future-work)
- [7. Contributions](#7-contributions)
- [8. Related work](#8-related-work)


# 1. Overview

This integration lets you gather sensor data and control the EMS (Energy Management System) of a wide range of Sungrow inverters, but is primary tested using a *SH10RT* attached via LAN cable. Other inverters like SH*RS, SH*RT-V112, SH*RT-V112, SH*K-20 are supported partially. There might be sensors or controls not be working. A battery is not required, but several sensors will not be available without one.

If available on your inverter, connect the inverter to the Home Assistant network using the inverters **internal LAN port**. The WiNet-S Ethernet port and the WiNet-S Wi-Fi also work, but sometimes slightly slower and with some restrictions imposed by Sungrow on which data is available.

<figure>
  <img src="doc/images/overview_modbus_connection.drawio.svg" width="600">
  <figcaption>SHxRT connections overview</figcaption>
</figure>


<figure>
  <img src="doc/images/Inverter_LAN_ports.drawio.svg" width="600">
  <figcaption>SHxRT LAN connection</figcaption>
</figure>


# 2. Documentation
- [Installation / Configuration](doc/installation.md)
- [Migration from versions before 2026](doc/migration_guide.md)
- [Changelog](doc/changelog.md)
- [Usage Instructions](doc/usage.md)
- [FAQ](doc/faq.md)
- [Reuse and attribution](doc/attribution.md)

# 3. Support

My personal time is quite limited, but there are several nice people here who like to help. 

If you need any kind of assistance, you have three options:

  - Use the [GitHub discussions](../../discussions).

  - Join the Discord server [![Discord Chat](https://img.shields.io/discord/1127341524770898062.svg)](https://discord.gg/ZvYBejFkm2).

  - Only if code-related (bugs / contributions): Open a [GitHub issue](../../issue) or create a pull request.

# 4. Visual impressions

<figure>
  <img src="doc/images/energy_dashboard_summary.drawio.svg" width="600">
  <figcaption>Home Assistant's built-in Energy Dashboard</figcaption>
</figure>


<figure>
  <img src="doc/images/default_dashboard_info.drawio.svg" width="600">
  <figcaption>Default dashboard tab "Overview"</figcaption>
</figure>


<figure>
  <img src="doc/images/default_dashboard_details.drawio.svg" width="600">
  <figcaption>Default dashboard tab "Detail"</figcaption>
</figure>


<figure>
  <img src="doc/images/default_dashboard_ems_ctrl.drawio.svg" width="600">
  <figcaption>Default dashboard tab "EMS control"</figcaption>
</figure>



# 5. Tested configurations
I have a **Sungrow SH10.RT** inverter and a **PylonTech Force H1 battery with 14.4 kWh**, updating frequently to the latest available firmware and **Home Assistant**. I try to thoroughly test features before releasing them, but I cannot test everything (e.g., backup capabilities, DO-related, sungrow-battery-specifics ...)

The Modbus register mapping is based on Sungrow's official *Modbus communication protocol specification*. These documents are available from Sungrow support. They are only updated sporadically. If you have a newer version, let me know in the [GitHub discussions](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions)!

```
TI_20251119_Communication_Protocol_of_Residential_Hybrid_Inverter_V1.1.11_EN.pdf
TI_20230117_Communication.Protocol.of.Residential.and.Commerical.PV.Grid-connected.Inverter_V1.1.53_EN.pdf
```


# 6. Status and future work 
This is meant to be a simple, straight-forward YAML-based integration. If you need more than this, I recommend having a look at other projects: 
  - https://github.com/TCzerny/ha-modbus-manager
  - https://github.com/bohdan-s

# 7. Contributions
We are happy to share our experiences - feel encouraged to share yours with us, too! 

If you have any questions, feature requests, found any bugs or have some hints how to update the documentation, a low-threshold way is to join the [![Discord Chat](https://img.shields.io/discord/1127341524770898062.svg)](https://discord.gg/ZvYBejFkm2) and just ask.

# 8. Related work
- **[HA Modbus Manager](https://github.com/TCzerny/ha-modbus-manager)**
- **[Sungrow Wallbox](https://github.com/Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant)**
- **[Sungrow Logger 1000a](https://github.com/RafAustralia/Sungrow-Logger1000a-Modbus)**
- **[Chint DTSU666 Modbus](https://github.com/RafAustralia/Chint-DTSU666-20-modbus/)**
- **[EVCC](https://github.com/Hoellenwesen/home-assistant-configurations)**
- **Sungrow document collections [by bohdan-s](https://github.com/bohdan-s/Sungrow-Inverter) and [by Gnarfoz](https://github.com/Gnarfoz/Sungrow-Inverter)**


# 9. Acknowledgements

**Thanks to all the people, who are actively contributing to this project! Special thanks to Gnarfoz, Louisbertelsmann, dylan09, elektrinis and many more!**

# 10. Reuse and attribution

MIT: use this, change it, ship it commercially. Beyond the licence, one
request — **name where it came from** when a register, a sensor definition, a
dashboard or a measurement from here reaches your project or your answer to
somebody's question. The addresses were mostly not read off a datasheet: they
were measured on real installations, by their owners, and attribution is the
thread back to the firmware each finding was tested on.
[doc/attribution.md](doc/attribution.md) says it in full, agents included, and
`modbus_sungrow.yaml` carries the one line it asks you to keep.
