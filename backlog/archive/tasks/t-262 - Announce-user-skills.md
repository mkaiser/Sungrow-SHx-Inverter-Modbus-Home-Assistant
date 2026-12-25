---
id: T-262
title: Announce user skills
status: Done
assignee: []
created_date: '2026-12-25T12:40:00Z'
labels:
  - release
  - agent
milestone: m-4
dependencies: []
priority: medium
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make users aware of the three skills for their AI assistants (`skills/`), which nothing announces yet: the README and
`llms.txt` link them, but nobody rereads those.

At the next release, the release note (the tag message) gets an *Added* bullet, in substance:

- AI assistants can now walk you through it: ask yours (Claude Code, Codex, Gemini CLI, …) to follow one of these, and
  it reads first and asks before every change.
  Installing and the dashboards: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md
  Finishing a move from `modbus_sungrow.yaml`: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md
  InfluxDB history split by the new ids: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md
  (`scripts/helpers/influx_copy.py` does that copy: dry run first, copy only, resumable.)

Also, decided by the maintainer:

1. **In the integration**, where the people who need it are: the Repairs issue about changed ids and the options'
   Entity IDs step get one line linking the migration and the InfluxDB skill (strings and translations; ships with
   the same release).
2. **The `archive/2026-legacy` branch README**, where YAML users still land: a pointer to the install and the
   migration skill at the top.
3. **Announcements the maintainer posts** (never posted in the maintainer's name): with the release, in the diagnosis
   thread #786 and on the Discord server. Drafts:

   #786 / Discord: "New with this release: if you use an AI assistant (Claude Code, Codex, Gemini CLI, …), it can walk
   you through installing the integration, finishing the move from `modbus_sungrow.yaml`, or copying your InfluxDB
   history to the new entity ids. Ask it to follow the matching skill; it reads first and asks before every change.
   Install: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-install/SKILL.md ·
   Migration: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-migration/SKILL.md ·
   InfluxDB: https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/main/skills/sungrow-influx-migration/SKILL.md"

Done when the release note carries the bullet, 1 and 2 are released, and the maintainer has the drafts; archive then.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-25 CET. Released with 1.0.7: its note carries the bullet; the ids-changed repair links the InfluxDB and the
migration skill, the entity-id question of setup and options the migration skill (`MIGRATION_SKILL_URL`,
`INFLUX_SKILL_URL` in `const.py`); the `archive/2026-legacy` README points to all three. The #786 and Discord drafts
are with the maintainer.
<!-- SECTION:NOTES:END -->
