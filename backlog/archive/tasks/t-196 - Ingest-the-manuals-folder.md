---
id: T-196
title: Ingest the manuals folder
status: Done
assignee:
  - '@claude-manuals'
created_date: '2026-12-14T09:54:53Z'
updated_date: '2026-12-19T09:01:41Z'
field_updated_at:
  status: '2026-12-19T09:01:41.727Z'
  content: '2026-12-19T09:01:41.727Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 78000
workflow_history:
  - at: '2026-12-19T09:01:41Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read every document in the maintainer's ~/.claude/sungrow/manuals/ (protocols, manuals, datasheets, integrator guides) against the wiki and ingest what it says that the wiki does not yet hold: a register's behaviour, a default, a port, a setting's range, a device type, a limit. Most were read only for one question when they were found (where-are-sungrows-documents says which), and the user manuals of the SH-RS, SH-T and SH-RT, the WiNet-S/S2, Logger and iHomeManager manuals and the datasheets have not been read through.

Per document: what it adds, cited by its title and version (the PDF is never committed: Sungrow's, and the iHomeManager protocol forbids redistribution), into the matching entity or concept page and log.md; a source page where a document is read whole (.wiki/schema/ingest.md); README.md's Register documentation where a user needs the fact; a task for each difference from the code (a register the map lacks or holds differently: firmware gating and watched-write rules apply). Not here: the SG protocol V1.1.58 (T-193 (SG protocol V1.1.58)) and the newer-documents search (T-195 (Sungrow documents check)).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 12:16 CET: created this session; not started. The folder now holds ~45 documents named after their covers (where-are-sungrows-documents lists each with where it came from); the nine downloaded today are marked there as not yet read through. Start with the WiNet-S/S2 manual Ver12, the EnergyBridge datasheet and guide, AC011E-01 Ver16, SBR and SBH manuals.

2026-12-18 22:22 CET: WiNet-S/S2 manual Ver12 read whole and ingested (raw note, source page, WiNet-S, SH-T, SH-RS, where-are-sungrows-documents). No registers or ports in it; its compatibility table says WiNet-S2 only for SH-T and SH8/10RS. No code difference, no follow-up task. Next: EB80S datasheet and quick guide Ver13, AC011E-01 Ver16, SBR Ver22, SBH Ver15; extract with pdftotext -layout.

2026-12-18 22:40 CET: EB80S/EB80T datasheet V1 and quick guide Ver13 read whole and ingested (raw note, source page, EnergyBridge, where-are-sungrows-documents). No registers. Follow-up: T-202 (Load adjustment beside EnergyBridge). Next: AC011E-01 Ver16, SBR Ver22, SBH Ver15.

2026-12-18 22:56 CET: AC011E-01 manual Ver16 read whole and ingested (raw note, source page, wallbox, where-are-sungrows-documents). No registers, no code difference, no follow-up. T-202 (Load adjustment beside EnergyBridge) done. Next: SBR Ver22, then SBH Ver15 and its datasheet.

2026-12-18 23:14 CET: SBR manual Ver22, SBH manual Ver15 and SBH datasheet V3.1 read and ingested (two raw notes, two source pages, both battery pages, where-are-sungrows-documents). No registers; the SBR page no longer calls the pack low-voltage. Follow-up: T-203 (SBR064 current on SH-RT). Next: the SH5.0-10RT datasheet V17 and SH8.0/10RS datasheet V2, then the SH-RT Ver24, SH-T Ver17 and SH-RS Ver14 manuals read through, the Logger Ver129 and iHomeManager manuals.

2026-12-18 23:16 CET: state: the SBR and SBH manuals' mounting and wiring chapters were skipped, everything else in them read. All work so far is committed (last 61b05bc, not pushed); nothing running. Waiting on the maintainer: T-203 (SBR064 current on SH-RT), and the go for the SH5.0-10RT and SH8.0/10RS datasheets. Extract with pdftotext -layout into /tmp/t196/.

2026-12-18 23:44 CET: SH5.0-10RT datasheet V17 and SH8.0/10RS datasheet V2 read whole and ingested (one raw note, one source page, SH-RT, SH-RS, registers 33047 and 33048, where-are-sungrows-documents). No registers. Follow-up: T-208 (Battery power above 5628). Next: the SH-RT Ver24, SH-T Ver17 and SH-RS Ver14 manuals read through, then the Logger Ver129 and iHomeManager manuals.

2026-12-18 23:58 CET: state: the datasheets are committed, not pushed; nothing running. Waiting on the maintainer: T-203 (SBR064 current on SH-RT), T-208 (Battery power above 5628).

2026-12-19 08:34 CET: the SH-RT Ver24, SH-T Ver17, SH8.0/10RS Ver14, Logger1000 Ver129 and German iHomeManager Ver14 manuals read and ingested (three raw notes, three source pages; SH-RT, SH-T, SH-RS, Logger, iHomeManager, wallbox, registers 33047 and 33048, where-are-sungrows-documents). No registers, no difference from the code. Help page: the SH-RT LAN port off by default from 95.05, and no discharge during an emergency charge. Skimmed only: mounting, wiring, safety, and the Logger's cloud and grid-code chapters.

2026-12-19 08:41 CET: state: the five manuals are committed (e1b4d7b, not pushed); nothing running. Left to read: the AC22E-01, Logger3000, COM100D/E and iSolarCloud manuals, the smaller datasheets, quick guides and integrator guides. Waiting on the maintainer: the go for those, T-203 (SBR064 current on SH-RT; recommended 2160 W), T-208 (Battery power above 5628; recommended keep the cap).

2026-12-19 10:01 CET: the rest read and ingested: iSolarCloud manual V146 (hybrid, iHomeManager and charger settings; plant, report and commercial storage chapters not read) and one note for the AC22E-01, EV Power Guide, Logger3000, Logger1000 guides, COM100, iHomeManager datasheet and transfer guide, integrator guide and meter wiring. No registers, no difference from the code. New lead: a Logger takes Modbus power commands only in Remote power control. The protocol documents in the folder were covered before. Done.
<!-- SECTION:NOTES:END -->
