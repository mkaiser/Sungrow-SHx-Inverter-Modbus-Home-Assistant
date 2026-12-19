# Sungrow's iSolarCloud user manual, V146

What the *iSolarCloud* user manual V146 (Ver28-202610) says about what the cloud sets on a hybrid
inverter, an iHomeManager or a charger, read on 2026-12-19. Read: chargers, parameter settings,
grid limits, digital outputs, common device and iHomeManager settings. Not read, only listed by
their headings: plant and account management, layouts, reports, commercial storage (EMS300CP) and
data logger strategies. Facts in this project's words; the PDF stays outside the repository. It
names no registers.

## Hybrid inverters

- Three energy modes: self-consumption, forced, microgrid (a generator, run by hand or by SoC).
- **While the inverter is in VPP mode or under an external energy manager, the app does not allow
  changing the mode.**
- A forced charge window charges at the most the battery may take, up to its target SoC.
- *Quick charge* and *quick discharge* take a power and a duration; only one at a time. A quick
  discharge can be scheduled.
- A discharge cut-off above 10 % is advised.
- **Winter battery heating**: the battery is said not to charge below 0 C. Automatic heating uses PV, and
  the grid where energy purchase is allowed; scheduled heating has up to 4 windows.
- Feed-in can be limited in total, or per phase where the inverter can.
- A feed-in limit by time of day is for Brazil, from WiNet-S `WINET-SV200.001.00.P036`, WiNet-S2
  `WINET-SV300.001.03.P023` and Logger1000 `LOGGER-SV300.001.00.P056`.
- DO: load, generator or earth fault alarm. The load by hand, by schedule, or ECO (its rated power
  and a window).

## iHomeManager

- Modes: AI, self-consumption, time plan, forced, and from `iHomeManager-SV930.001.00.P021`
  custom: windows at 25, 50 or 100 % of the maximum power with a target SoC of 5 to 95 %, and
  self-consumption outside them.
- European server: peak shaving keeps a reserved SoC; under it the house buys from the grid, up to
  the grid limit, before the battery discharges. It is not available with a per-phase feed-in limit.
- Time plan: no discharge outside the windows, unless self-consumption for the remaining time is on.
- **EnWG 14a** (Germany), from `P008`, by digital input DI4: while it acts, the battery takes at
  most 4.2 kW from the grid, in an emergency charge too, and the charger's and heat pump's own
  strategies are off.
- Heat pump: DO1 to SG1 and DO2 to SG2; with one DO only the power limit works.

## Chargers

- Modes on the European server: ECO, fast, scheduled, customized by time or by tariff; the mode
  applies to every charger of the plant, up to 3. On the Australian one: fast, ECO and fast, ECO
  and economic.
- Switching energy purchase off can end a session; it starts again after replugging (Australian
  server).
