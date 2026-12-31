---
type: query
title: "Where are Sungrow's documents?"
tags: [specification, logger, ihomemanager, wallbox, answered]
created: '2026-11-06'
query: "Where can each Sungrow protocol document and community register map be read, and which searches came up empty?"
results_count: 47
---

# Where are Sungrow's documents?

**Answered for every device this project reads, as searched on 2026-11-05,
2026-11-06, 2026-12-14 and, for the microinverters, 2026-12-20.** Look here before searching again. Copies are kept in the
maintainer's `~/.claude/sungrow/manuals/` (the host's `~/.claude`, bound into
the container by `.devcontainer/devcontainer.json`), outside the repository and
never committed: the iHomeManager protocol forbids redistribution, and the rest
are Sungrow's. Each is named after its cover, as Sungrow's own TI files are:
`TI_<release date>_<title>_<version>_<language>.pdf`; a download whose name
carries no version is read, compared with the copies held, and renamed or
deleted as a duplicate.

## Protocol documents

| Document | Where | How it was read |
| --- | --- | --- |
| Logger protocol AW0 **1.0.2.9** (Logger1000/3000/4000) | an installer's open file server: `hg-technical.herholdts.co.za/Technical/05. Sungrow/Technical/Sungrow Modbus Table.pdf`. The folder was renamed once (`05 Sungrow` to `05. Sungrow`): list `/Technical/` if the path breaks | PDF; [summary](../sources/logger-communication-protocol-summary.md) |
| Logger protocol AW0 1.0.2.5 | pdfcoffee.com, "TI - 20210113 - Logger - Communication Protocol - V1.0.2.5 - EN" | the page's text layer; its download is behind a captcha |
| Logger protocol 1.0.2.7 | Scribd (login), Studocu (garbled), an sps-forum.de attachment (403 to scripts) | **not read**, and not needed: 1.0.2.5 and 1.0.2.9 bracket it |
| *Logger Modbus Protocol Data Forwarding Guide* | **found nowhere**; the Logger manuals cover it | — |
| iHomeManager protocol V1.0.1 and *Modbus Transfer User Guide* | GitHub attachments `files/22764216` and `files/22764134` under `github.com/user-attachments/files/`; also in Jam3s97/sungrow_ihomemanager's `Modbus Information` folder | PDF |
| iHomeManager protocol V1.0.2 (2026-01-21, marked test) | GitHub attachment `files/26009392`, `iHM.Communication.Protocol-20260121-test.1.pdf`; also TCzerny/ha-modbus-manager's `docs/` folder. The copy posted in discussion #795 as `iHM.Communication.Protocol-20260121-v1.0.2.pdf` (`files/34941375`) is the same file, byte for byte | PDF; no redistribution |
| Hybrid protocol **V1.1.17** (2026-09-30), the newest; V1.1.16 itself was not found and differs from it in device types only | `info-support.sungrowpower.com/general-material/2d6b9595-3579-4124-a82c-68482d545d8c.pdf`, found through episensor.com/devices/sungrow-sh10rt; "no distribution" on its cover | PDF; [summary](../sources/hybrid-protocol-v1-1-17-summary.md) |
| Hybrid protocol V1.1.4 (2024-08-20; its cover still says V1.1.2) | GitHub attachment `files/34941367`, posted in discussion #795. Older than V1.1.11, the base here: V1.1.3 makes 5726 S32, V1.1.4 adds MPPT4 voltage and current | PDF; nothing V1.1.11 lacks |
| Hybrid protocol V1.1.9 | openHAB's forum upload (community-openhab-org S3); bohdan-s/Sungrow-Inverter's `Modbus Information` folder | PDF |
| SG protocol V1.1.53 (2023-01-13) | shop.kpenergy.fi, `ti_20230117_communication-protocol-of--residential-and-commerical-pv-grid-connected-inverter_v1.1.53_en.pdf` | PDF; Appendix 5 is the type code table, the RT-P2 models included ([SG-RT](../entities/device-sg-rt.md)) |
| SG protocol **V1.1.85** (2026-03-27), Chinese, *户用及工商业光伏并网逆变器通信协议*, the newest | `info-support.sungrowpower.com/general-material/d07bb8ab-df8b-4764-ace0-8117371efbba.pdf`; "no spreading" on its cover | PDF; [summary](../sources/sg-protocol-v1-1-58-and-v1-1-85-summary.md) |
| SG protocol V1.1.58 (2023-09-11), English | the maintainer's copy, `Modbus_Register_Protokoll_SG_50_-110_V1.1.58_EN.pdf`; where it came from is not recorded, and no public copy turned up under that name | PDF; [summary](../sources/sg-protocol-v1-1-58-and-v1-1-85-summary.md) |
| SG protocol V1.1.2 | photovoltaicsolar.in, `Sungrow_Manual/Modbus RS485 RTU Protocol.pdf` | PDF |
| **Wallbox protocol** `AC011E-01_Modbus_Protocol_V1.0.16_EN_Confidential.pdf` | **not public**: named in evcc discussion #7104 | owners report Sungrow support refusing it; the wallbox's names stay this project's own |

## Manuals with facts the protocols lack

| Document | Where | What it adds |
| --- | --- | --- |
| Logger1000A/B user manual Ver129-202609 | info-support.sungrowpower.com, `/cms/af994f1d-bb0d-408a-b310-6ad732402c99/GUID-9D5C6FC1-0355-457F-9EAC-6CBF3B2E17A4_1_en-US_PDF ..._1790746643614_compressed.pdf` (full address in `README.md`) | port 516 with TLS by default, forwarding addresses, 10 s cadence, the client white list: [summary](../sources/logger1000-user-manual-ver129-summary.md) |
| Logger3000 user manual Ver20-202002 | ManualsLib, manual 1904222 | forwarding addresses, commands only in *Remote power control*: [summary](../sources/wallbox-logger-and-integrator-guides-summary.md) |
| Logger1000 quick guides TD_202002 V1.2 and TD_202006 V1.4 | service.sungrowpower.com.au, `files/Web_Files/FAQ/` | commissioning only |
| Third-party meter via Logger1000, TI_20201127 | sungrowpowerservice.com, `Files/KnowledgeBase/Monitoring/TechDoc/` | meter point tables |
| COM100D/E user manual Ver11 | info-support.sungrowpower.com, linked from discussion #262 | **no registers**: a cabinet around a Logger |
| iHomeManager user manual Ver14-202501 (German) | ger.sungrowpower.com | port 516 towards the WiNet-S2, the modes, the 1.38-4.14 kW one-phase rule; no registers: [summary](../sources/ihomemanager-user-manual-ver14-summary.md) |
| AC22E-01 user manual Ver18-202509, datasheet V6 | info-support.sungrowpower.com, `/product-materials/77d88c6d-f17c-427f-a94e-8a63b4041eef.pdf` and `/application/pdf/2025/08/04/DS_20250722_AC22E-01_Datasheet_V6_EN.pdf` | automatic phase switching, no phase setting; EMS mode needs the inverter's RS485 or an iHomeManager: [phase sources](../sources/wallbox-phase-switching-sources-2026-11-14-summary.md) |
| SH5.0-10RT user manual Ver24-202503 | info-support.sungrowpower.com, `/application/pdf/2025/07/17/SHRT User Manual.pdf` | the network port off by default from 95.05, emergency charge, minimum firmware; no registers: [summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md) |
| iSolarCloud user manual V146 Ver28-202610 | info-support.sungrowpower.com (`/cms/...` path) | what the cloud sets on a hybrid, iHomeManager and charger; no phase setting, no registers: [summary](../sources/isolarcloud-user-manual-v146-summary.md) |
| Sungrow EV Power Guide (2023) | a dealer's site, cleanpowersweden.com | the AC011E-01's modes, 4.14 kW minimum: [summary](../sources/wallbox-logger-and-integrator-guides-summary.md) |
| iHomeManager user manual (English) | ManualsLib, manual 3715764 | **not read**: a bot check; the German one above holds the same rule |
| iHomeManager datasheet, Version 5 (2025) | info-support.sungrowpower.com, `/datasheet-materials/6bc4d1f2-ac9c-4295-8678-edc1ca5357e9.pdf` | supported protocols Modbus TCP, Modbus RTU and SunSpec; at most five inverters, one charger, one heat pump |
| WiNet-S/S2 *User Safety Operation Manual* UEN-Ver11-202506 | info-support.sungrowpower.com, `/application/pdf/2025/06/09/WiNet-SS2...-UEN-Ver11-202505...en-US.pdf` | the port matrix, 502 off and 516 on with TLS by default, and the replaceable certificates: [WiNet-S](../entities/device-winet-s.md) |
| WiNet-S/S2 user manual Ver12-202512 | info-support.sungrowpower.com, `/product-materials/ef25502d-fc34-4349-a794-12d16a19accf.pdf` | which module fits which inverter, the button, the cloud switches; no registers, no ports: [summary](../sources/winet-s-s2-user-manual-ver12-summary.md) |
| MG5/6/8/10/12RL user manual UEN-Ver13-202604, MG datasheets | info-support.sungrowpower.com, `/product-material/26f6549c-5133-4cfe-b7fc-08efefda5cbd.pdf` (88 MB) and `/datasheet-materials/2dfe8668-ec2d-42b0-9ef9-9ecde7f0b981.pdf` | no LAN port on the inverter, the WiNet-S2 at COM1 is the only Modbus TCP path, no RS485 for a third party; no registers: [summary](../sources/mg5-12rl-user-manual-ver13-summary.md) |
| S450S/S800S/S1000S/S1600S datasheet, Version 10 (2025, EUR) | info-support.sungrowpower.com, `/application/pdf/2025/04/21/DS_20250414_S450S_S800S_S1000S_S1600S_Datasheet_V10_EN（EUR）.pdf` | MPP inputs and ratings; no registers: [summary](../sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md) |
| S450S/S800S/S1000S/S1600S user manual UEN-Ver15-202511 | info-support.sungrowpower.com, `/product-materials/55f2b241-73c9-41d3-8928-1ba517b54c97.pdf` | port 502 for Modbus TCP, off by default; no registers: [summary](../sources/s1600s-datasheet-v10-and-user-manual-ver15-summary.md) |
| EnergyBridge EB80S/EB80T datasheet, Version 1 (2026) | info-support.sungrowpower.com, `/datasheet-material/817a8895-fd07-493f-9997-3928a593a519.pdf` | the two models, 80 A, backup switch within 10 ms; no registers: [summary](../sources/energybridge-datasheet-and-guide-ver13-summary.md) |
| EnergyBridge quick installation guide EB80S/EB80T-QIEN-Ver13-202606 | info-support.sungrowpower.com, `/product-material/22fc35b0-a398-45da-8aae-b7bc2aaec411.pdf` | wiring to the inverter's Meter, DO and RSD ports, minimum firmware, no EV charger beside it; no registers: [summary](../sources/energybridge-datasheet-and-guide-ver13-summary.md) |
| AC011E-01 user manual Ver16-202509 | info-support.sungrowpower.com, `/product-materials/af59f3db-48e1-4275-bdbb-3ccfeb15a76a.pdf` | the inverter's version and the standalone L1, fault thresholds, light codes; no registers: [summary](../sources/ac011e-01-user-manual-ver16-summary.md) |
| SBR064-256 user manual Ver22-202502 | info-support.sungrowpower.com, `/application/pdf/2025/03/04/SBR064-256-UEN-Ver22-202502.pdf` | 20 A for an SBR064 on an SH-RT, SoC ranges, app fault codes; no registers: [summary](../sources/sbr064-256-user-manual-ver22-summary.md) |
| SBH100-400 user manual Ver15-202509 | info-support.sungrowpower.com, `/product-materials/7121dcb1-efca-4f83-83b2-02f59ce4a319.pdf` | the standard V11 and the heating V12, 50 A, parallel racks; no registers: [summary](../sources/sbh100-400-user-manual-ver15-summary.md) |
| SBH100-400 datasheet, Version 3.1 (2024, German) | ger.sungrowpower.com, `/upload/file/20240308/` | the same voltages and powers; no registers: [summary](../sources/sbh100-400-user-manual-ver15-summary.md) |
| SH5.0-10RT datasheet, Version 17 (2022) | uk.sungrowpower.com, `/upload/file/20230123/` | battery power above the AC rating, five in parallel; no registers: [summary](../sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md) |
| SH8.0/10RS datasheet V2 (2023-08-24, AU) | info-support.sungrowpower.com, `/application/pdf/2023/11/03/` | battery 10000 W, 80-460 V; no registers: [summary](../sources/sh-rt-v17-and-sh8-10rs-v2-datasheets-summary.md) |
| SH8.0RS/SH10RS user manual Ver14-202405 | info-support.sungrowpower.com, `/application/pdf/2024/08/15/SH8.0-10RS-UEN-Ver14-202405.pdf` | battery limits, emergency charge, fault codes; no registers: [summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md) |
| SH5-25T user manual Ver17-202504 | info-support.sungrowpower.com, `/application/pdf/2025/07/17/SH5-25T-EN-Ver17-202504.pdf` | battery limits, emergency charge, fault codes; no registers: [summary](../sources/sh-rt-sh-t-sh-rs-user-manuals-summary.md) |
| *Sungrow Inverter Integration Guide* V2.2 (2025-06), Combined Energy Technologies | solahart.combined.energy, `docs/` | an integrator's steps: port 502 enabled under System > Forwarding Configuration, the inverter's forwarding Modbus ID read from the device list (3 for an SH10RS behind a WiNet-S2) |

## Community register maps

| Map | Licence | Status |
| --- | --- | --- |
| evcc's Sungrow templates; `charger/sungrow.go` | MIT; **the Go driver reserves all rights** | read: [evcc](../sources/cross-reference-evcc-summary.md) |
| TCzerny/ha-modbus-manager | MIT | read: [ha-modbus-manager](../sources/cross-reference-modbus-manager-summary.md) |
| KevinD987/sungrow-ac011e | MIT | read, in `doc/wallbox_registers.md` |
| Louisbertelsmann/Sungrow-Wallbox-Modbus-HomeAssistant | none; used with permission | read, in `doc/wallbox_registers.md` |
| shcshc76/sungrow and its fork Eisbaeeer/sungrow | none | read: [shcshc76](../sources/cross-reference-shcshc76-summary.md) |
| Voyanti/ha-sungrow (Logger module) | GPL-3.0 | read for what exists; superseded by the Logger protocol |
| RafAustralia/Sungrow-Logger1000a-Modbus | none | read; agrees with the Logger protocol |
| Jam3s97/sungrow_ihomemanager | GPL-3.0 | read for what exists |
| KRoperUK/sungrow-hass (its modbus_registers.py) | MIT | **not read**: a cloud-first integration with a local Modbus mode; its AC22E-01 issue asks for a verified map |
| hjsmoostrong-beep/sungrow-modbus-analysis | MIT | a traffic capture of a plant behind a Logger; it calls unit 247 a weather station, but polls the Logger's own 8061-8085 |
| photovoltaikforum.com thread 236114 (S450S/S800S/S1600S) | forum posts | read, all 25 pages: [microinverters](../sources/microinverter-registers-forum-and-openwb-2026-12-20-summary.md) |
| openWB's `sungrow_micro` | GPL-3.0 | read for what exists, one register: the same page |

## Searches that found nothing

- GitHub code search for the Logger protocol's title, "Sub Inverter Array",
  `Logger3000`: no hits beyond the maps above. The `gh search code` limit is
  10 requests a minute.
- No public copy of any wallbox protocol, on any site.
- No Wayback Machine copy of the Logger protocol.
- 2026-12-14: no hybrid protocol past V1.1.17 nor V1.1.16 itself, no English SG
  past V1.1.58 (the Chinese V1.1.85 is above), no iHomeManager past V1.0.2, no Logger past AW0 1.0.2.9, no wallbox
  protocol, and no SBH, SBR or EnergyBridge point table, on any public site.
  The other copies found (hybrid V1.0.20 at devicelib.my-gekko.com, V1.1.2 on
  community.symcon.de, SG V1.1.37 in bohdan-s/Sungrow-Inverter) are older than
  those held. Sungrow's support portal (support.sungrowpower.com) lists the
  hybrid protocol as Ver11, updated 2026-11-05: read in a browser by the
  maintainer, it is V1.1.17, byte for byte the copy held. "Ver11" is the
  portal's own revision, not the protocol's; the portal's file name carries
  no version, so a download is named after its cover.
- 2026-12-20: no register document for the microinverters, in German, English or Chinese; the Chinese SG V1.1.85 names none of
  them. Sungrow's product team said in the forum on 2025-11-10 that it had asked its headquarters; no answer followed there.
