---
id: T-346
title: Parallel stacks power limit
status: Ready
assignee: []
created_date: '2026-12-30T13:56:45Z'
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
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Give a site with several SBR or SBH stacks in parallel the datasheet power limit, not its BMS's, where 5639 reports their summed capacity (#839).

#839 (apgrieger): SH25T on P071, two SBR192 through a WiNet-S2, 5639 reads 38.4 kWh. `model_for_capacity` (src/sungrow_modbus/battery/power.py) matches one model's rated capacity within 2 %, so nothing matches, and `battery.ceiling` and the options page (options_flow_page.py, text battery_bms) fall back to the BMS figure (~11.9 kW). The wiki records the summed capacity at four houses (device-sbr-battery, "Two packs read as one capacity"): 2x SBR224 = 44.8, 2x SBR192 = 38.4 to 38.6.

Lead: within a family the conservative limit is linear in capacity (SBR 506.25 W per kWh, SBH 594 W per kWh, every row of MODELS), so the split does not matter for the limit: 38.4 kWh of SBR is 19440 W whether 2x SBR192 or 3x SBR128, capped by the inverter's battery rating as now. To settle first: that parallel stacks through a combiner box add their rated current (the SBR manual; device-sbr-battery says up to four in parallel), and that the family (13280) and a capacity that is a whole multiple of a model's are enough evidence of Sungrow stacks. The stack count, where wanted for the text, from the WiNet-S's mDNS record (battery1, battery2), a hint only (identify-by-what-answers). Reply to #839 once released (draft for the maintainer).
<!-- SECTION:DESCRIPTION:END -->
