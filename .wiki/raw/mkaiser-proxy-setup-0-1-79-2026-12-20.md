# An entry of 0.1.79 set up through the maintainer's Modbus proxy, 2026-12-20

Raw note, written right after the session, for T-218 (Setup behind proxy). A throwaway Home Assistant 2026.12.2 in the
devcontainer, the integration and library at 0.1.79, one entry added by its typed address: the modbus-proxy in front of the
SH10RT (P020, third-party battery, no wallbox, no EnergyBridge). Reads only. Times are CET, from the instance's debug log.

- 12:15:44 entry created, 12:15:49 capabilities known. Connection: **direct**, and "direct, no dongle" on the device page.
- 267 entities, one unavailable.
- Five questions to units that are not there, each with the same course: the question times out after 10.0 s, the inverter's
  next answer times out after 10.0 s, the one after loses the connection in 0.1 s, the next is answered.

| Asked | Link back |
| --- | --- |
| unit 200, the pack | 12:16:09 |
| unit 2, the pack | 12:16:29 |
| unit 3, the wallbox | 12:16:50 |
| unit 248, the wallbox | 12:17:10 |
| unit 3, the EnergyBridge | 12:17:30 |

- So the look for devices took 101 s, and nobody else reads the inverter through the proxy in that time.
- The entry was removed right after. No write was made.
