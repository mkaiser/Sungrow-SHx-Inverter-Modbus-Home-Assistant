---
type: source
title: isolarcloud-user-manual-v146.md
source_path: raw/isolarcloud-user-manual-v146.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [isolarcloud, ihomemanager, specification, ems, wallbox]
---

# Sungrow's iSolarCloud user manual, V146

`raw/isolarcloud-user-manual-v146.md` records what the manual (Ver28-202610) says the cloud sets on a
hybrid, an iHomeManager or a charger. The account, report and commercial storage chapters were not
read. The PDF stays local; where it was found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers | **none** |
| Mode under VPP or an external manager | cannot be changed in the app |
| Battery under 0 C | does not charge; heating may use the grid |
| EnWG 14a on an iHomeManager | at most 4.2 kW from the grid into the battery, emergency charge included |
| iHomeManager custom mode | from P021; 25, 50 or 100 % of the maximum power |
| Feed-in limit by time of day | Brazil only |

It touches the [iHomeManager](../entities/device-ihomemanager.md),
[SBR](../entities/device-sbr-battery.md) and
[managed wallbox](../concepts/managed-wallbox-phases.md) pages.
