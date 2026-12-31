---
id: T-359
title: Release 1.1.0
status: Done
assignee: []
created_date: '2026-12-31T13:43:08Z'
updated_date: '2026-12-31T14:49:47Z'
field_updated_at:
  content: '2026-12-31T14:49:47.703Z'
  status: '2026-12-31T14:49:47.703Z'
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
  - at: '2026-12-31T14:49:47Z'
    from: WIP
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Release 1.1.0 (skill release) with the forced-charge bracket fix from #786's MG6RL run.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-31 14:43 CET (save): version set to 1.1.0 (make version), bracket fix (forced charge 7, discharge 8) with its test, wiki capability-test and log, T-331 (GitHub news check) note: uncommitted. hassfest failed after the container restart: the core clone is on dev 2027.2, PyPI's newest is 2027.1.0b0; scripts/dev/ha_venv.sh now falls back to the newest pre-release (uncommitted; owed: a line in doc/development.md, Pitfalls; the venv rebuilds every run until 2027.2 is out). Running: make hassfest > /tmp/hassfest.log (background). Next: hassfest clean, then make check, make build, commit 'Release 1.1.0: ...' with the files above plus T-355 (Forced discharge settling), T-356 (Charge ceiling recovery wait), T-357 (WiNet-S2 forced-charging read), T-358 (MG6RL schedule map) and the note on T-028 (Fault words in fault), tag with a note, push only with the maintainer's yes. Resume: make hassfest; then the release skill from step 1.

2026-12-31 15:12 CET (save): maintainer said proceed with the release and wants a push notification when the pypi approval is due. make check green (16135 passed, exit 0) after pip -U requirements_dev. hassfest: the fallback timed out (unpinned --pre install, 20 min); ha_venv.sh now pins the newest pre-release from pip index versions; rerunning: make hassfest > /tmp/hassfest.log (background). Pitfall line added to doc/development.md. Release note drafted in /tmp/release-1.1.0-note.txt (lost on a restart). Commit message to carry Fixes #832, Fixes #836; #839 and #840 stay open. Unpushed before this: 541d7d4, 80aacd7, 19f6357. Next: hassfest clean, make version is already 1.1.0, make build, commit, tag, push with --follow-tags, print the run link, push-notify.

2026-12-31 15:42 CET (save): hassfest clean (0 invalid) after ha_venv.sh keeps the newest pre-release; make check green; make build green. Committed 0d509c0, fb8b96d, 92a4fcc, fe8fb0b (Release 1.1.0, Fixes #832, #836); tagged v1.1.0, pushed with the maintainer's go. Running: release.yml https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/actions/runs/52981788406, watched in the background until waiting. Next: push-notify the maintainer to approve pypi, gh run watch 52981788406 --exit-status, make pin-check, then reply drafts for #832 and #836 (maintainer posts). Uncommitted: this task.

2026-12-31 15:49 CET: release.yml 52981788406 green (pypi approved by the maintainer), GitHub release v1.1.0 not a pre-release, make pin-check green. #832 and #836 closed by the commit; replies drafted in tmp/replies.md for the maintainer.
<!-- SECTION:NOTES:END -->
