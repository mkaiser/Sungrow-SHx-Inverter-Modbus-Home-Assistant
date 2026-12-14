---
id: T-196
title: Ingest the manuals folder
status: Ready
assignee: []
created_date: '2026-12-14T09:54:53Z'
labels:
  - docs
  - agent
milestone: m-0
dependencies: []
ordinal: 78000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read every document in the maintainer's ~/.claude/sungrow/manuals/ (protocols, manuals, datasheets, integrator guides) against the wiki and ingest what it says that the wiki does not yet hold: a register's behaviour, a default, a port, a setting's range, a device type, a limit. Most were read only for one question when they were found (where-are-sungrows-documents says which), and the user manuals of the SH-RS, SH-T and SH-RT, the WiNet-S/S2, Logger and iHomeManager manuals and the datasheets have not been read through.

Per document: what it adds, cited by its title and version (the PDF is never committed: Sungrow's, and the iHomeManager protocol forbids redistribution), into the matching entity or concept page and log.md; a source page where a document is read whole (.wiki/schema/ingest.md); README.md's Register documentation where a user needs the fact; a task for each difference from the code (a register the map lacks or holds differently: firmware gating and watched-write rules apply). Not here: the SG protocol V1.1.58 (T-193 (SG protocol V1.1.58)) and the newer-documents search (T-195 (Sungrow documents check)).
<!-- SECTION:DESCRIPTION:END -->
