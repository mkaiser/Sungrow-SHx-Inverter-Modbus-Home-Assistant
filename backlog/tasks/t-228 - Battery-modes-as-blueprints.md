---
id: T-228
title: Battery modes as blueprints
status: WIP
assignee:
  - '@claude'
created_date: '2026-12-21T08:45:54Z'
updated_date: '2026-12-21T09:36:30Z'
field_updated_at:
  status: '2026-12-21T08:46:15.570Z'
  assignee: '2026-12-21T08:46:15.570Z'
  content: '2026-12-21T09:36:30.056Z'
labels:
  - integration
  - agent
milestone: m-0
dependencies: []
priority: high
ordinal: 93000
workflow_history:
  - at: '2026-12-21T08:45:55Z'
    status: Ready
  - at: '2026-12-21T08:46:15Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Replace the YAML users copy from scenes.md and integration_help.md by blueprints the integration carries, and offer the scripts made from them on the dashboard's Controls view.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-21 10:35 CET: built. Four blueprints, modes.py (copied only on an administrator's press, refreshed while unchanged), two websocket commands, the Modes section in Controls, docs. Differs from the plan: a write is judged by the integration's acceptance, not by reading back, because a WiNet-S reads old values for minutes. In a browser against the simulator: Add, lock, every mode's values, the timed ends, hold to edit, German on a phone. That run found a folder listed on the event loop and tiles reading Off under No feed-in; hassfest found `blueprint` missing from after_dependencies. All fixed.
Left: each mode once on real hardware, ending in self-consumption; import one blueprint by its link after the push; then drop 'Run on the simulator so far' from doc/scenes.md. Follow-up filed: T-230 (Export scale at zero).

2026-12-21 11:00 CET: `make check` green (13382 passed), hassfest green, committed, not pushed. Next: the push, then what is left above.
<!-- SECTION:NOTES:END -->
