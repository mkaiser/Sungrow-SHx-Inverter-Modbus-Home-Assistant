---
id: T-262
title: Announce user skills
status: Event
assignee: []
created_date: '2026-12-25T12:40:00Z'
labels:
  - release
  - agent
milestone: m-4
dependencies: []
priority: medium
requires:
  - "event: the next release after 1.0.6"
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

Done when the release note carries it; archive then.
<!-- SECTION:DESCRIPTION:END -->
