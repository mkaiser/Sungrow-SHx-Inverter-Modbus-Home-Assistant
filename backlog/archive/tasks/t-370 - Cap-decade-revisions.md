---
id: T-370
title: Cap decade revisions
status: WIP
assignee:
  - '@build-t370'
created_date: '2027-01-01T03:57:48Z'
updated_date: '2027-01-01T09:50:00Z'
field_updated_at:
  status: '2027-01-01T09:40:12.593Z'
  assignee: '2027-01-01T09:40:12.593Z'
  content: '2027-01-01T09:50:00.471Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 219000
workflow_history:
  - at: '2027-01-01T03:57:49Z'
    status: Ready
  - at: '2027-01-01T09:40:12Z'
    from: Ready
    status: WIP
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the export limit and site import limit checks go up one revision for the narrower decade window of T-332 (Discharge at full PV).

T-332 (Discharge at full PV) set BracketSteps.DECADE_TOLERANCE from 0.35 to 0.25 (capability_test/effects_bracket.py). The forced charge and discharge were raised the next day for another reason (0d509c0), but the caps share _decade too (the setpoint=False branch of _verdict) and kept their numbers: 'export power limit' 4, 'export power limit under a discharge' 4, 'site import limit' 3 (coverage.CHECK_REVISIONS). A kept run of theirs that measured 6.5-7.5 %, 12.5-13.5 %, 650-750 % or 1250-1350 % of the cap still holds EFFECT_SCALED, a finding that outranks every later match, and outcome 4 (ledger.fold); the current logic says 'something changed, but not to the value that was commanded'. T-332 (Discharge at full PV) re-judged the committed diagnoses and found none in those bands; kept runs in Home Assistant are not visible.

Options:
- A: raise all three by one. Kept runs stop counting for these checks and are measured once more; the site import limit control, where the device's own run unlocked it (capability_test/unlock.py, current revision only), is read-only again until a run with the current revision confirms it; the export checks unlock nothing.
- B: leave the numbers, and say in coverage.py why: the bands are narrow, no committed run is in them, and A costs every house a re-measure and a relock.
Recommendation: B, unless a house reports a cap judged off by a decade.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 10:03 CET: maintainer's decision: option A. Raise 'export power limit' 4->5, 'export power limit under a discharge' 4->5 and 'site import limit' 3->4 in coverage.CHECK_REVISIONS, each with its reason (the decade window of T-332 (Discharge at full PV)); kept runs are measured again, and the site import limit control unlocked by a device's own run is read-only until a run at the new revision confirms it. Say so in the release notes; a test that a run at the old revision no longer counts.

2027-01-01 10:50 CET: built option A. coverage.CHECK_REVISIONS: 'export power limit' 5, 'export power limit under a discharge' 5, 'site import limit' 4, each with its reason (the decade window of T-332 (Discharge at full PV)). Tests: tests/test_capability_ledger.py (a run kept at 4/4/3 is outdated and not established, whether it held CONFIRMED or EFFECT_SCALED) and tests/test_capability_unlock.py (a site import limit CONFIRMED at revision 3 unlocks nothing); both fail with the numbers reverted. make gen changes no generated file: firmware_support.md's site import limit column comes from CONFIRMED_ON_FIRMWARE, not from revisions. Wiki: capability-test.md. FOR THE RELEASE NOTE: owners whose own capability test unlocked the site import limit control (32998) will find it read-only again after the update, until auto repeat or a new extended test confirms it at the new revision; kept runs of the export power limit (both checks) and the site import limit are measured once more, so auto repeat runs them again and the dashboard counts them as not run yet until then.
<!-- SECTION:NOTES:END -->
