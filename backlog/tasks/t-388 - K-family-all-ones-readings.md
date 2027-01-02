---
id: T-388
title: K family all-ones readings
status: Verify
assignee: []
created_date: '2027-01-02T08:33:53Z'
updated_date: '2027-01-02T10:01:38Z'
field_updated_at:
  status: '2027-01-02T09:32:32.872Z'
  content: '2027-01-02T10:01:38.452Z'
labels:
  - inverter
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 224000
workflow_history:
  - at: '2027-01-02T08:33:54Z'
    status: Ready
  - at: '2027-01-02T09:32:32Z'
    from: Ready
    status: Verify
requires:
  - "event: an SH5K-30 reading on a release with ALL_ONES_ON_K, battery power from 13022 and no meter_direct"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Read an SH-K's all-ones answers at 5214, 5242, 5601-5608 and 5631 as absence, not as -1 W, 655.35 Hz and -0.1 A.

From ScotchlineHome's SH5K-30 on 1.2.0b3 (#844, wiki source page sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-3-summary): 5214-5215 read 0xFFFFFFFF (battery power -1 W), 5242 0xFFFF (grid frequency 655.35 Hz), 5601-5608 all ones (meter power -1 W), 5631 0xFFFF (battery current -0.1 A), while 13022 read 41 W and 13001 0x0B (charging). battery_power read -1 in all three readings of that machine and in the other SH5K-30's (anon-246263); the earlier dumps hold 0xFFFF at 5601-5604 and 5631, one of them beside 4411 W of load. What the owner sees: battery power -1 W, charging and discharging power 1 and 0 W ("0-1 W"), meter_direct granted and the grid at -1 W, 655.35 Hz. The fallback to 13022 signed by 13001 (Derived._battery_discharge_w, hybrid_inverter/derived.py) is skipped because 5214 gives a value; ALL_ONES (capabilities.py) keeps -1 W a reading on purpose, for other models.

Options:
(a) Family.K reads all ones at these registers as absent (a family sentinel set beside NAN_BEYOND_YAML, registers.py), so the 13022 fallback runs and meter_direct is not granted. Evidence: three readings, two houses, one model; the SH5K-V13 (Wayne's) reads 0 there without a battery.
(b) As (a), plus 0xFFFF at 5242 declared a sentinel for every model: no grid runs at 655.35 Hz.
(c) Leave the values, and take battery power from 13022 and 13001 on a K whatever 5214 says.
Related: T-046 (Battery power fallback) asks for a house where 5214 is refused; this is the first where it answers nothing usable. T-321 (K family silent block) is the K's silent blocks.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-02 10:16 CET: decided by the maintainer, option (b): on Family.K, all ones at 5214, 5601-5608 and 5631 is no value, so battery power falls back to 13022 signed by 13001 and meter_direct is not granted; and 0xFFFF at 5242 is a sentinel for every model (in NAN_BEYOND_YAML, registers.py, with its evidence). Tests on the three SH5K-30 documents' own words; the SH5K-V13's zeros stay readings. Reply to #844 once released.

2027-01-02 10:32 CET: built. registers.ALL_ONES_ON_K (battery_power, meter_active_power and its three phases, battery_current, by their all-ones decode) read as None through SungrowInverter.field on Family.K; so the entity, Derived._battery_discharge_w (falls back to 13022 signed by 13001) and the METER_DIRECT probe all see no value. grid_frequency declares 65535 in NAN_BEYOND_YAML, every model. Tests: tests/test_k_family_all_ones.py (an SH5K-30 on #844's words; an SH10RT keeps -1 W; fails with the family check off). Wiki: device-sh-k, zero-means-absent, installation-scotchlinehome, the third reading's source page. Verify: ScotchlineHome's next reading on a release with it.

2027-01-02 10:33 CET: state: built, gate running (make check, log /tmp/gate-t346-388.log, exit code on its last line). Next: green, then commit T-346 (Parallel stacks power limit) and T-388 (K family all-ones readings) apart through commit.py; push only with the maintainer's go. Resume: tail -3 /tmp/gate-t346-388.log. uncommitted: power.py, battery/__init__.py, sungrow_modbus/__init__.py, capabilities.py, hybrid_inverter/device.py, registers.py, options_flow_page.py, strings.json, translations, german_texts.json, doc/text_translation_review.md, tests/test_battery_power.py, tests/test_battery_capacity_option.py, tests/test_k_family_all_ones.py, the wiki pages named, log.md, t-346, t-388.

2027-01-02 11:01 CET (save): gate green (17214 passed), committed 71200ec; not pushed, waiting on the maintainer's go. Verify as above. Uncommitted: this note.
<!-- SECTION:NOTES:END -->
