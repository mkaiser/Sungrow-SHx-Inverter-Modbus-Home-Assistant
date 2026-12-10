---
type: entity
title: Sungrow WiFi dongle (RAK-based)
tags:
  - rak-module
  - dongle
  - discovery
created: '2026-11-15'
---
# Sungrow WiFi dongle (RAK-based)

Sungrow's own older WiFi communication dongle, found beside the maintainer's
inverter ([mkaiser](installation-mkaiser.md); [the reading](../sources/mkaiser-network-discovery-2026-11-15-summary.md)).
Its label reads **model `WiFi`, CMIIT ID `2019DP0025`, SUNGROW POWER SUPPLY
CO., LTD.** (the EyeM4 generation that preceded the [WiNet-S](device-winet-s.md),
seen 2026-12-10). It is **built on a RAKwireless module internally**, which is
why it presents a `rak_mini_server` web page, a `rakmodule-` DHCP hostname and
RAKwireless's `AC:1F:09` MAC prefix — all of which earlier readings took for a
third-party stick.

- **Not a Modbus device**: it accepts a connection on port 502, and the
  integration's identification gets no Sungrow answer from it. This generation
  is cloud/iSolarCloud only — unlike the WiNet-S, it serves no Modbus TCP.
- **A web page on port 80**, behind HTTP Basic authentication (realm "RAK
  LOGIN", server `rak_mini_server`). This is the **RAKwireless module's own**
  server, not Sungrow's user interface. Common defaults and the device's own
  serial were all rejected (HTTP 401) over the LAN on 2026-12-10
  (`admin`/`admin`, blank, `pw1111`, `pw8888`, `root`/`root`, the serial);
  the credential is vendor-set and not one of the published defaults.
- **Sungrow's own config UI is not on the LAN.** It is reached by joining the
  dongle's own WiFi hotspot and browsing to `11.11.11.1`, where the EyeM4 WiFi
  generation logs in as `admin` / `pw1111` (the WiNet-S generation uses
  `pw8888`). The maintainer's unit has **no button**, so the documented
  three-press hotspot route does not apply to it.
- **Named to the router** as `rakmodule-` plus the MAC's last three octets,
  with RAKwireless's vendor prefix `AC:1F:09`.
- **It advertises over mDNS**, under a service type of its own: instance
  `rak475_service_` plus the same six hex digits, type `_rak47x._tcp`, port 5000,
  with `VER` `1.9.0.10.12-2.13.4`, a `TEST` field reading `Let's go`, and a
  `MAC` field giving the whole address in clear
  ([the firewall runs](../sources/mkaiser-mdns-firewall-2026-11-16-summary.md)).
  It is **intermittent**: heard in one browse and missed in two others the same
  afternoon, all three of which counted 44 instances
  ([an mDNS browse is a floor](../concepts/mdns-browse-is-a-floor.md)). Two
  earlier readings recorded that it announced nothing
  ([2026-11-15](../sources/mkaiser-network-discovery-2026-11-15-summary.md),
  [the first browse](../sources/mkaiser-mdns-2026-11-16-summary.md)); both were
  browses that missed it, not devices that were silent.
- **The inverter does not report it**: the maintainer's P020 names no
  communication module, so which inverter carries one only its owner can say.

**The integration does not link it.** A short-lived feature matched the
`rakmodule-` DHCP hostname and showed the dongle on an inverter's device page
with a link to its web page; it was removed on 2026-12-10, because the dongle
speaks no Modbus and the only page it could link is a login wall the owner
cannot pass. The `AC:19:9F` DHCP offer for an inverter's **own LAN port** is a
separate thing and stays (`mac.py`, `config_flow.py`).
