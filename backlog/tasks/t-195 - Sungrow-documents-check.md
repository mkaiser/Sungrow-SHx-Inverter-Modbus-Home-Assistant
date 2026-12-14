---
id: T-195
title: Sungrow documents check
status: Recurring
assignee: []
created_date: '2026-12-14T09:54:52Z'
updated_date: '2026-12-14T11:16:21Z'
due_date: '2027-03-15'
labels:
  - docs
  - agent
  - recurring
milestone: m-5
dependencies: []
ordinal: 77000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Search the internet for Sungrow protocol documents, manuals and datasheets newer than those the wiki's where-are-sungrows-documents page lists, quarterly, and ingest what they add.

The method is T-194 (Find more Sungrow documents)'s: the wanted list (hybrid protocol past the newest held, SG protocol, iHomeManager, Logger, any wallbox protocol, SBH/SBR battery and EnergyBridge point tables, WiNet-S/S2), web searches on info-support.sungrowpower.com, installers' file servers, GitHub attachments and community repositories; never a script against Sungrow's support portal's API, whose pages render only in a browser: ask the maintainer to read those. Each find goes to the maintainer's ~/.claude/sungrow/manuals/ named after its cover, TI_<release date>_<title>_<version>_<language>.pdf (Sungrow's downloads often carry no version: read the cover, compare with the copies held, rename or delete a duplicate; never into the repository), a row in where-are-sungrows-documents, the facts it adds to their wiki pages and log.md, README.md's Register documentation where a user needs them, and, for a newer register document, a task to audit the map against it. Record what found nothing under the page's searches that found nothing. Then move due_date on three months.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-14 12:16 CET: created; first run due 2027-03-15. The naming rule (cover's version in the file name) and the portal rule (a browser, not a script) are in the description.
<!-- SECTION:NOTES:END -->
