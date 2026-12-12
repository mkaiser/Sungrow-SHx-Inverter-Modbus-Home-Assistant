---
id: T-179
title: SG options page
status: Done
assignee:
  - '@claude'
created_date: '2026-12-12T18:47:08Z'
updated_date: '2026-12-12T20:09:26Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
ordinal: 63000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make an SG entry's Configure page describe an SG: its own poll tiers, and none of the hybrid-only sections.

Found in the code review of Integration: setup and flows. `options_flow.SungrowOptionsFlow._async_tier_table` counts fields from the hybrid's `COMPONENTS` and `TIER_COMPONENTS` and words each tier with the hybrid's sentences (`tier_realtime`: 'house load, power flow and running state', `tier_fast`: 'battery power ... EMS settings'), whatever the entry is; an SG polls `string_inverter.TIER_COMPONENTS` (`sg_realtime`, `sg_meter`, `sg_trackers`, `sg_precision` + `sg_power_limit`). The same page offers an SG the battery ceiling and capacity override (`_advanced_section`) and the external-generator section, none of which an SG entry reads.

Steps: count and word the tiers from the entry's own map (new `tier_*_sg` texts through `scripts/generate/`, German included); leave `SECTION_ADVANCED` and `SECTION_EXTERNAL` off for `KIND_STRING_INVERTER` and make `async_step_init` read them with `.get`; a test in `tests/` on an SG entry's options form.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-12 CET: done. _async_tier_table counts and words an SG's own tiers (new tier_*_sg texts, German in german_texts.json, make gen); SECTION_ADVANCED and SECTION_EXTERNAL are left off an SG's page and async_step_init reads them as optional. doc/integration_options.md says so. Test: test_an_sg_page_describes_an_sg.
<!-- SECTION:NOTES:END -->
