---
id: T-346
title: Parallel stacks power limit
status: Verify
assignee: []
created_date: '2026-12-30T13:56:45Z'
updated_date: '2027-01-02T10:01:38Z'
field_updated_at:
  status: '2027-01-02T09:32:32.406Z'
  content: '2027-01-02T10:01:38.012Z'
labels:
  - battery
  - agent
milestone: m-0
dependencies: []
priority: medium
type: bug
ordinal: 197000
workflow_history:
  - at: '2026-12-30T13:56:45Z'
    status: Ready
  - at: '2026-12-30T16:38:43Z'
    from: Ready
    status: Verify
  - at: '2027-01-02T08:34:05Z'
    from: Verify
    status: Ready
  - at: '2027-01-02T09:32:32Z'
    from: Ready
    status: Verify
requires:
  - "event: #839's next diagnosis on a release with the BMS figure for parallel stacks"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give a site with several SBR or SBH stacks in parallel the datasheet power limit, not its BMS's, where 5639 reports their summed capacity (#839).

#839 (apgrieger): SH25T on P071, two SBR192 through a WiNet-S2, 5639 reads 38.4 kWh. `model_for_capacity` (src/sungrow_modbus/battery/power.py) matches one model's rated capacity within 2 %, so nothing matches, and `battery.ceiling` and the options page (options_flow_page.py, text battery_bms) fall back to the BMS figure (~11.9 kW). The wiki records the summed capacity at four houses (device-sbr-battery, "Two packs read as one capacity"): 2x SBR224 = 44.8, 2x SBR192 = 38.4 to 38.6.

Lead: within a family the conservative limit is linear in capacity (SBR 506.25 W per kWh, SBH 594 W per kWh, every row of MODELS), so the split does not matter for the limit: 38.4 kWh of SBR is 19440 W whether 2x SBR192 or 3x SBR128, capped by the inverter's battery rating as now. To settle first: that parallel stacks through a combiner box add their rated current (the SBR manual; device-sbr-battery says up to four in parallel), and that the family (13280) and a capacity that is a whole multiple of a model's are enough evidence of Sungrow stacks. The stack count, where wanted for the text, from the WiNet-S's mDNS record (battery1, battery2), a hint only (identify-by-what-answers). Reply to #839 once released (draft for the maintainer).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-30 17:33 CET: first gate stopped at mypy (getattr Any in _per_kwh), fixed; gate re-running. Uncommitted: power.py, battery/__init__.py, sungrow_modbus/__init__.py, capabilities.py, preflight.py, options_flow_page.py, tests (battery_power, capabilities), wiki device-sbr-battery + log. Next: commit after a green gate, then T-333 (Battery maximum flickers): floor power_from_bms to 100 W.

2026-12-30 17:38 CET: gate green (15987 passed). Verify: the #839 owner, on a release carrying it, sees the options page name parallel SBR stacks and the limit at 19440 W.

2027-01-02 09:55 CET: the lead is contradicted, so back to a decision. Sungrow Australia's SBR and SBH cross-reference chart V2.2 (.wiki/raw/sungrow-au-sbr-sbh-cross-reference-chart-v2-2.md): "SBR Range (Max 30A charge/discharge)" and "Adding stacks increases the capacity only, and the voltage and current remain the same." cited by the #839 owner, whose third reading (sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3, 1.2.0b2) shows the BMS at 30 A each way and 33047/33048 at 12500/12300 W for both stacks, charging about 10.7 kW, while the capability test took 19440 W as its ceiling by this task's linear rule. So the released rule overstates a parallel site's limit by the stack count. Options: (a) a parallel site's limit is one stack's rated power, the model the capacity is a whole multiple of (38.4 kWh = 2x SBR192, so SBR192's); (b) back to the BMS figure (30 A times the voltage, about 12.2 kW here) wherever the capacity matches no single model; (c) the inverter's own 33047/33048 where they read as set. The options page's text (battery_bms) follows the choice. Uncommitted: this note.

2027-01-02 09:58 CET: for (a): MODELS (battery/power.py) rates an SBR192 at 9720 W (506.25 W per kWh), the chart 1.92 kW a module on the T series (11.52 kW for six), and this site charged at about 10.7 kW; so (a) needs the rows checked against the chart first.

2027-01-02 10:14 CET: decided by the maintainer: parallel stacks stay recognised as a Sungrow battery ('SBR (parallel stacks)', SUNGROW_BATTERY granted), and their power limit is the BMS figure, 30 A times the battery voltage, as before this task (about 12.2 kW at the #839 site). Not the family's watts per kWh times the summed capacity. To do: stacks_for_capacity (battery/power.py) and battery.ceiling, the options page text (battery_bms), the docstrings that say the sum takes the family's rate, the wiki paragraph on device-sbr-battery, and tests that fail with the linear limit back. Reply to #839 once released.

2027-01-02 10:32 CET: built. stacks_for_capacity returns the summed capacity only; is_sungrow_capacity (one model, or stacks of one family) grants SUNGROW_BATTERY; ceiling takes a datasheet figure only from model_for_capacity, so parallel stacks fall to power_from_bms (30 A x 406 V = 12100 W at #839's site); rated_for_capacity and _per_kwh removed. The options page says battery_stacks: a Sungrow pack, no datasheet figure, the BMS's. Tests: test_parallel_stacks_get_the_bms_figure_not_a_summed_datasheet (19440 with the linear limit back), test_parallel_stacks_are_told_the_bms_figure_not_a_datasheet. Wiki: device-sbr-battery, installation-adam-grieger, the third reading's source page. Verify: #839's next diagnosis on a release with it.

2027-01-02 10:33 CET: state: built, gate running (make check, log /tmp/gate-t346-388.log, exit code on its last line). Next: green, then commit T-346 (Parallel stacks power limit) and T-388 (K family all-ones readings) apart through commit.py; push only with the maintainer's go. Resume: tail -3 /tmp/gate-t346-388.log. uncommitted: power.py, battery/__init__.py, sungrow_modbus/__init__.py, capabilities.py, hybrid_inverter/device.py, registers.py, options_flow_page.py, strings.json, translations, german_texts.json, doc/text_translation_review.md, tests/test_battery_power.py, tests/test_battery_capacity_option.py, tests/test_k_family_all_ones.py, the wiki pages named, log.md, t-346, t-388.

2027-01-02 11:01 CET (save): gate green (17214 passed), committed c871b03; not pushed, waiting on the maintainer's go. Verify as above. Uncommitted: this note.
<!-- SECTION:NOTES:END -->
