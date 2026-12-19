---
type: source
title: sh-rt-sh-t-sh-rs-user-manuals.md
source_path: raw/sh-rt-sh-t-sh-rs-user-manuals.md
ingested: '2026-12-19'
created: '2026-12-19'
tags: [sh-rt, sh-t, sh-rs, specification, battery, faults]
---

# Sungrow's SH-RT, SH-T and SH8.0/10RS user manuals

`raw/sh-rt-sh-t-sh-rs-user-manuals.md` records the SH5.0-10RT manual Ver24 (2025-03), the SH5-25T
manual Ver17 (2025-04) and the SH8.0/10RS manual Ver14 (2024-05); mounting, wiring and safety only
skimmed. The PDFs stay local; where they were found is on
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md).

| Fact | Value |
| --- | --- |
| Registers | **none** |
| SH-RT network port | **off by default "starting from version 95.05"**; an update on site does not change it |
| Emergency charge | starts 3 % under the minimum SoC, ends 1 % under it; **no discharge command is obeyed meanwhile** |
| SH-T battery power | charge 15000 W (SH5T-SH12T) or 30000 W (SH15T-SH25T), discharge the AC rating |
| In parallel | SH-RT 2 by the text and 5 by the data table, SH-T 4, SH8.0/10RS 3 |
| SH-RT without its meter | charges, may not discharge; the feed-in limit has no effect |
| Minimum battery and inverter firmware | tables in the raw note |
| Fault codes | the app's numbers, the same in all three |

It touches the [SH-RT](../entities/device-sh-rt.md), [SH-T](../entities/device-sh-t.md),
[SH-RS](../entities/device-sh-rs.md) and
[battery power limit](../entities/register-33047-and-33048.md) pages.
