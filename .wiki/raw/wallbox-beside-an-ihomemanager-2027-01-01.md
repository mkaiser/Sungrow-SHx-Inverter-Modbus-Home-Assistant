# A wallbox entry beside an iHomeManager, 2027-01-01

Gathered 2027-01-01 after an owner's report in #816. Reports by owners, here and in another project, paraphrased;
nothing in it was measured here but the count of our own reads. No addresses.

## #816, the owner of an SH25T, an SBH250, an iHomeManager and an AC22E-01 on the LAN

- 2026-12-24: the wallbox is cabled to the LAN and, as far as the owner knows, speaks to the iHomeManager over Modbus.
- 2026-12-28: starts and stops charging in iSolarCloud. Also drives the wallbox directly over Modbus TCP inside TLS with a
  tool of their own, outside Home Assistant, for tests; the app shows such a start or stop at once.
- 2026-12-31: the integration finds and reads the wallbox as an entry of its own. Occasional dropouts in the sensor history,
  which the owner puts down to the iHomeManager speaking to the wallbox at the same time. Writing start/stop from their tool
  holds; the charging current they write is often overwritten by the iHomeManager. They mean to try switching the working mode
  from EMS to network.
- 2027-01-01: with Eco Charging, the charging power was not regulated as expected. The iHomeManager's commands seemed to reach
  the wallbox only in part. Commands by hand in the app all worked. Regulation worked again after the owner disabled the
  wallbox's entry in Home Assistant.
- Not said: whether the owner's own tool was connected at the time, and whether the working mode was still changed. No log.

## evcc-io/evcc discussion #20739 (AC22E-01), read 2027-01-01

- 2026-02-28, an owner: the AC22E-01 answers over Ethernet on 516, plain Modbus, once SSL is switched off for that port in the
  installer's app; an inverter or an iHomeManager must not be communicating with the wallbox for it to work.
- 2026-11-01, the same owner: had the iHomeManager removed, because it and evcc both sent commands to the wallbox; the
  iHomeManager uses 516 with TLS, so the port is not available to evcc. Uses RS485 through a converter now.
- 2026-11-01, another owner, an iHomeManager in the house: the port is open, and the first plain Modbus request is reset. (The
  port expects TLS, so this alone says nothing about a second client.)
- 2025-08-14, a third owner: RS485 on one port and the app over the LAN on the other work side by side. 2026-11-24 and -25: the
  second owner asks whether evcc over RS485 runs beside an iHomeManager on the LAN; nobody had an answer.

## What this integration does there, from its code

- One TLS session to 516, kept open. Every 10 s one read of 23 registers (21299-21321), and every 5 minutes five more reads
  (21202 x10, 21215 x20, 21231 x1, 21261 x12, 21297 x16). It writes nothing; only a capability test with leave does.
- After a lost session the next poll opens a new one, 10 s later at the latest, for as long as the entry runs. There is no
  pause that grows.
