---
id: T-157
title: Preview archive notice
status: Ready
assignee: []
created_date: '2026-12-02T11:26:55Z'
updated_date: '2026-12-22T13:43:36Z'
field_updated_at:
  content: '2026-12-22T13:43:36.845Z'
labels:
  - release
  - person
milestone: m-3
dependencies: []
priority: low
ordinal: 43000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Right before T-052 (Preview users handover) archives the preview repository, tell everyone who looks at it where the integration went: its description, topics and README.

Reworded 2026-12-22 with the maintainer: the preview is archived, not advertised. Published under the maintainer's name: the texts below are drafts, set only with their yes.

1. **Description** (Settings → General; plain text, at most 350 characters, so no list):
   'Archived preview channel of the Sungrow Modbus integration. It gets no updates: install mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant instead (five steps, your history is kept).'
2. **Topics** (the gear beside *About*): none.
3. **README**: the Marketplace shows it on the repository's page. `sync.yml` rewrites it on every run, so disable the workflow first (`gh workflow disable sync.yml -R mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant-preview`), then replace it with:

   > # Sungrow Modbus — preview channel (archived)
   >
   > This repository is archived and gets no updates. The integration is released from
   > [mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant).
   > The Marketplace cannot move an installed integration from one repository to another, so the switch takes five steps:
   >
   > - **Settings → Devices & services → Sungrow Modbus (preview)**: note your options, then delete every entry.
   > - **Settings → Marketplace →** this repository **→ ⋮ → Remove**.
   > - **Settings → Marketplace → Add from link**: `https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant`, type *Integration*, then **Download**.
   > - Restart Home Assistant, with internet access.
   > - **Settings → Devices & services → Add integration → Sungrow Modbus**, with the same answers as before.
   >
   > Your entity ids and their history come back: Home Assistant gives a deleted entity's id back when the same entity returns within 30 days.
   > [The guide, with screenshots](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/blob/main/doc/installing.md#coming-from-the-preview-channel).
4. Then T-052 (Preview users handover) archives the repository.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-22 CET: done with the maintainer's yes: description set, no topics, sync.yml disabled in the preview repository, README replaced by the five steps (62206c5, noreply identity).
<!-- SECTION:NOTES:END -->
