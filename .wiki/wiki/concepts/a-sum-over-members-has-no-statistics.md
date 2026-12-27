---
type: concept
title: A sum over members has no statistics
tags: [site, statistics, energy]
created: '2026-12-28'
---

# A sum over members has no statistics

A Site's energy sensors add up the counters of whoever the Site names now
(`custom_components/sungrow_modbus/site.py`). None of them carries a state
class, the lifetime totals included
(`custom_components/sungrow_modbus/site_descriptions.py`,
`tests/test_site.py`), so Home Assistant keeps no long-term statistics for
them. The members' own counters carry the statistics, and the Energy dashboard
adds several sources itself.

Why, as Home Assistant's sensor statistics behave
(`homeassistant/components/sensor/recorder.py`):

- **A total without `last_reset` books every step as energy.** An inverter
  added, removed or swapped steps the sum by a whole lifetime counter. On the
  two-inverter house of `tests/test_site.py`, a total at 1900 kWh with another
  inverter's 1 MWh named reads 2900 kWh, and the statistics book 1000 kWh in
  that interval. A swap books a negative amount.
- **A moved `last_reset` is no way out.** It is taken as a counter that began
  again at 0 ("Force a new cycle for an existing sensor to start at 0"), so the
  whole new value is booked: the same step with `last_reset` moved gave a
  5-minute row with sum 2900. Measured in a throwaway test that was not kept.
- **The daily sums** had none before: two inverters reset at midnight by their
  own clocks (`doc/architecture.md`).

An offset kept per Site would hold the series level, and the entity would then
no longer show the sum of its members; it was not built.
