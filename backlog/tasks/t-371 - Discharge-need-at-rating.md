---
id: T-371
title: Discharge need at rating
status: Ready
assignee: []
created_date: '2027-01-01T03:58:27Z'
updated_date: '2027-01-01T11:26:22Z'
field_updated_at:
  content: '2027-01-01T11:26:22.074Z'
labels:
  - capability-test
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 220000
workflow_history:
  - at: '2027-01-01T03:58:28Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make auto repeat's need for the forced discharge wait for room under the inverter's rating, as the check itself does since T-332 (Discharge at full PV).

effects._no_room_for skips a forced discharge where PV plus the command exceeds inverter_rated_output (5001). ledger.NEEDS['forced discharge'] (_dischargeable) asks only for charge in the battery, so at full PV on a battery above 30 % auto repeat starts a run for a check that run skips at once; a skip is no try, so it repeats at the 30- and 60-minute spacing through every sunny hour. ledger.NEEDS' docstring says the needs are taken from the checks' guards so that a run started for a check does not refuse it at once.
- ledger.Live has no rating: add one, filled in custom_components/sungrow_modbus/continuous.py (live) from inverter_rated_output, None where unread.
- The need: PV + FORCED_EFFECT_W (or the command under the house's cap) within the rating, where both read; the words in NEEDS and their German in labels.NEEDS_DE change with it.
- Test in tests/test_capability_ledger.py: a house at 9.5 kW PV on a 10 kW rating is not due for the forced discharge; at 3 kW it is.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 12:26 CET: maintainer's decision: build as described, with one change: the room rule (PV plus the discharge within inverter_rated_output) becomes one function that effects._no_room_for and ledger.NEEDS' forced-discharge need both call, so the check and auto repeat cannot drift apart again. Live gets the rating (None where unread: no change to the need). To build later.
<!-- SECTION:NOTES:END -->
