# The inverter's self consumption two ways, mkaiser's SH10RT, 2026-12-24

For #820, where an SH6.0RT-V112 without a battery or a meter of its own showed `inverter_self_consumption` as its whole
PV power: the balance PV + battery − export − load (`Derived.inverter_self_consumption`,
`src/sungrow_modbus/hybrid_inverter/derived.py`) needs the meter, which only the inverter it is wired to has. Tried
here: PV + battery − the inverter's own AC output (13034, total active power), which needs no meter.

From the dev container straight to the inverter's own LAN port, read only, through the library's components
(realtime_input, fast_input, battery_power) every 5 s, 10:44:31-10:47:30 CET; scratch script, not tracked.

- 36 samples. PV 255-405 W, the battery idle (0 W), importing 1910-1982 W, load 2084-2176 W, AC output 148-197 W.
- **A** (PV + battery − export − load): median **198 W**, 86-228 W.
- **B** (PV + battery − AC output): median **200 W**, 79-219 W.
- Sample by sample the two agree within about 15 W; both follow PV steps (269 W to 371 W: A 104 to 209, B 106 to 204).
- So on the meter's own inverter, B equals A, with the battery idle. Not covered: a moving battery, and Standby at
  night (where A is import less load and centres on zero).
