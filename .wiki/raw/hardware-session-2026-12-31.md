# Hardware session, 2026-12-31

Integration 1.1.0b1 (PyPI and the Marketplace pre-release), installed through
each site's Marketplace, Home Assistant restarted, then Home Assistant's own
extended diagnosis (*Diagnosis: start*, mode extended) with every *Allowed
tests* switch on, the clock's included. Owners allow any test, writes
included.

## bar12: SH10RT-20, SBR096, the inverter's LAN port (192.168.22.33:502, unit 1)

- Was on 1.0.13b2. After the update to 1.1.0b1 the kept results were gone
  (0 of 29 run), as a minor release discards them.
- Firmware: 13250 `SAPPHIRE-H_B001.V000.P023` (the site was on P020 in its
  earlier readings), ARM `ARM_SAPPHIRE-H_V11_V01_B`, DSP
  `MDSP_SAPPHIRE-H_V11_V01_B`, versions 1/2 `SAPPHIRE-H_01011.95.14` and
  `SAPPHIRE-H_03011.95.14`.
- Run 08:57 to 09:09 CET. Outcome 3, "ran, but checks were skipped or
  inconclusive": 20 passed, 5 not supported, 0 failed, 40 waiting
  (the battery near its 5 % floor, PV exporting 0 W in the morning).
- **Inverter clock: the inverter did as it was told: the clock moved 59 s
  and ran on for 12 s from there.** P023 is not in
  `CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]` (95.03 and P020 are).
- Also did as told: forced charge at 1250 W (1249 W), global MPP scan (MPPT2
  312 V to 535 V after 0xAA), forced-charging window, site import limit, EMS
  heartbeat (charge ended by itself between 38 and 40 s with 40 s written,
  EMS mode set to 0), backup mode, load control and weekend discharge write
  paths, forced-charging window 2 encoding, EMS mode options 2/3/4 taken,
  feed-in ratio (13088 99 %, 13074 read 9900 W).
- Upper bounds: 13057 refused 101 % with exception 0x04; the battery power
  settings took and stored 4960 W above 4860 W, and the start powers
  1010 W above 1000 W (bound not enforced).
- Restart: stopped after 2.0 s, running after 188 s, settings survived.
- Restore: all five forced-charging words restored at the first attempt; 43
  already at their original.

## gerd: SH8.0RT-V112, SBR096, through the site's modbus-proxy on the inverter's cable

- Was on 1.0.13b2; the Marketplace still offered 1.0.13b2 as newest, so
  1.1.0b1 was installed by its version. Kept results gone after the update.
- *Allowed tests*: restart and clock were off; switched on for this run
  (owner allows any test). Diagnosis mode read-only with continuous on;
  set to extended with continuous off for one run, then put back.
- Firmware: 13250 `SAPPHIRE-H_B001.V000.P022`, ARM
  `ARM_SAPPHIRE-H_V11_V01_B`, DSP `MDSP_SAPPHIRE-H_V11_V01_B`, WiNet-S
  `WINET-SV200.001.00.P043`, BCU `SBRBCU-S_22011.01.30`.
- Run 09:17 to 09:30 CET. Outcome 3: 20 passed, 5 not supported, 0 failed,
  40 waiting.
- **Inverter clock: the inverter did as it was told: the clock moved 59 s
  and ran on for 12 s from there.** P022 is not in
  `CONFIRMED_ON_FIRMWARE[CLOCK_CONTROL]`.
- Also as told: forced charge, global MPP scan (MPPT1 551 V to 258 V after
  0xAA), forced-charging window, site import limit, EMS heartbeat (ended by
  itself between 41 and 43 s with 40 s written), the write paths, window 2
  encoding, EMS modes 2/3/4, feed-in ratio (13074 8000 W read 7920 W).
- Upper bounds as at bar12: 13057 refuses 101 % (0x04); the power settings
  take 4960 W over 4860 W and the start powers 1010 W over 1000 W.
- Restart: running after 181 s, settings survived. Restore: all six words at
  the first attempt.
