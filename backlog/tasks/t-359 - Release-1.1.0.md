---
id: T-359
title: Release 1.1.0
status: WIP
assignee: []
created_date: '2026-12-31T13:43:08Z'
updated_date: '2026-12-31T14:12:35Z'
field_updated_at:
  content: '2026-12-31T14:12:35.096Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: high
type: task
ordinal: 210000
workflow_history:
  - at: '2026-12-31T13:43:09Z'
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Release 1.1.0 (skill release) with the forced-charge bracket fix from #786's MG6RL run.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 14:43 CET (save): version set to 1.1.0 (make version), bracket fix (forced charge 7, discharge 8) with its test, wiki capability-test and log, T-331 (GitHub news check) note: uncommitted. hassfest failed after the container restart: the core clone is on dev 2027.2, PyPI's newest is 2027.1.0b0; scripts/dev/ha_venv.sh now falls back to the newest pre-release (uncommitted; owed: a line in doc/development.md, Pitfalls; the venv rebuilds every run until 2027.2 is out). Running: make hassfest > /tmp/hassfest.log (background). Next: hassfest clean, then make check, make build, commit 'Release 1.1.0: ...' with the files above plus T-355 (Forced discharge settling), T-356 (Charge ceiling recovery wait), T-357 (WiNet-S2 forced-charging read), T-358 (MG6RL schedule map) and the note on T-028 (Fault words in fault), tag with a note, push only with the maintainer's yes. Resume: make hassfest; then the release skill from step 1.

2026-12-31 15:12 CET (save): maintainer said proceed with the release and wants a push notification when the pypi approval is due. make check green (16135 passed, exit 0) after pip -U requirements_dev. hassfest: the fallback timed out (unpinned --pre install, 20 min); ha_venv.sh now pins the newest pre-release from pip index versions; rerunning: make hassfest > /tmp/hassfest.log (background). Pitfall line added to doc/development.md. Release note drafted in /tmp/release-1.1.0-note.txt (lost on a restart). Commit message to carry Fixes #832, Fixes #836; #839 and #840 stay open. Unpushed before this: 541d7d4, 80aacd7, 19f6357. Next: hassfest clean, make version is already 1.1.0, make build, commit, tag, push with --follow-tags, print the run link, push-notify.
<!-- SECTION:NOTES:END -->
