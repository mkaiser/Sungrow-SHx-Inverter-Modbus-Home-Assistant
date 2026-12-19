---
type: source
title: logger1000-user-manual-ver129.md
source_path: raw/logger1000-user-manual-ver129.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [logger, port-516, specification, wallbox]
---

# Sungrow's Logger1000A/B user manual, Ver129

`raw/logger1000-user-manual-ver129.md` records the manual of 2026-09; mounting, cloud and grid-code
chapters only skimmed. The PDF stays local; where it was found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers | **none** |
| Ports | 502 to 516 forward Modbus; 516 on with TLS, the rest off |
| Client white list | by IP address, optional |
| Silent client | the Logger can set the inverters to a set output percentage |
| Forwarding address | 1 to 246, from firmware P043 |
| Modbus TCP links | up to 15 |
| Energy management | only with remote power control off |
| Charger behind it | EMS mode first; OCPP is the default |

It touches the [Logger](../entities/device-logger.md) and [wallbox](../entities/device-wallbox.md) pages.
