---
type: entity
title: iHomeManager
tags: [ihomemanager]
created: '2026-10-29'
---

# iHomeManager

Sungrow's energy manager. **Six measured here**, all from Home Assistant: firmware
`iHomeManager-SV930.001.00.P020` on port 503 ([first](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md)),
`P023` on port 503 ([second](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md)) and
`P023` on port 502, with six capability-test runs ([third](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)), and the oldest firmware,
`P014` on port 503 ([fourth](../sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md)), and
`P023` on port 503 beside an AC22E-01 it manages ([fifth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)), and
`P023` on port 503 with a feed-in limit set in iSolarCloud ([sixth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-summary.md)).
The same registers answered on all six, all 56 mapped fields among them. evcc's users have read a few
registers on theirs ([evcc cross-reference](../sources/cross-reference-evcc-summary.md)).

- **The same on both units:** 8028 reads 0x55 for off; 8555-8557 are line to line and
  4358-4362 phase to neutral; the protocol number at 8001-8002 is "AW0" sent low
  word first (the first document, read before the map knew, says "0"); 8554 reads 0 on two
  three-phase sites, so 0 does not mean single phase; 8047 and 8051 read 0 and 8052 0x7FFF, values
  no document lists; channel 2 reads no power; and inputs 8645-8650 hold a masked text, the
  serial of an inverter it manages. **One slot per managed inverter**: on the third unit 8645 holds the
  SH10RT-20's and 8658 the SG15RT-P2's ([third](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).
- **8145, the total rated power, counts only the inverters awake**: 10.0 kW at dawn and 25.0 kW once the
  SG15RT-P2 beside the SH10RT-20 had woken, on the third unit
  ([third](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).
- **8031 refused a write while 8028 was off**: 1000 (100.0 %) and its own 0, with 0x04, on six runs, and on P014 on one
  ([fourth](../sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md)), direct on port 502 ([third](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md)).
- **With 8028 switched on first, 8031 takes the write**: on P023 the sixth unit refused 1000 with 8028 at 0x55, then,
  8028 written to 0xAA, stored 1000 and read it back; both put back ([its second reading](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-2-summary.md)). So the ratio is
  writable only while the limitation is on. The cap's effect on export is still unwatched.
- **8031 holds the app's feed-in ratio while 8028 reads off**: 60.0 % with 8028 = 0x55, where iSolarCloud shows
  *Total active power feed-in limit* at 60.0 % (#815, [sixth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-anonymous-port503-summary.md)).
  So 8028 does not report the app's limitation, or reports it in another code; whether that house's export is held is
  not measured.
- **8029 matches the ratio times the PV array's size on one unit**: 7.3 kW beside 60.0 % on the sixth, whose owner
  gives the array as 12.22 kWp (#815): 60 % of it is 7.33 kW. Not the ratio times the rated power (10 kW there).
  But 4.9 kW ([fourth](../sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md)) and 15.0 kW
  ([fifth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)) beside 0.0 %, and 0.0 kW on
  the other three, all with 8028 = 0x55. So 8029 is likely the absolute export limit, which the app derives from the ratio
  and the PV size when the limit is set in percent; one match, not a watched change, which the
  [interactive diagnosis step](../concepts/interactive-diagnosis.md) `ihomemanager_feed_in_limit` watches. V1.0.2 does not list it.
  Neither V1.0.2 nor the hybrid protocol documents the PV array's size; the SG protocol's holding 5016,
  *Installed PV power* (0.01 kW), is for string inverters (`.wiki/raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`).
- **It may switch the inverter's own feed-in limitation back off**: an SH25T on P073 under an iHomeManager took
  the integration's export limit, but its feed-in limitation switch (13087) turned itself off again after a short
  time (owner, #817; one report, not measured). So the user help sends the limit to the iHomeManager, in the app
  (`doc/integration_help.md`); the integration leaves the inverter's switch as it is. T-261 (Inverter limits under iHomeManager).
- **8157 is positive on import**, on the third unit too: on the second unit, with the battery idle, -0.02 kW of inverters and 0.87 kW of
  grid make the load's 0.86 kW, and the phase powers (8559-8564) carry the same sign
  ([second](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md)); an hour later 0.46 kW
  of grid against 0.43 kW of load, and the import counter (8176) rose 1.4 kWh between the two
  ([its second reading](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2-summary.md)). Export is unread, so negative
  there is the expectation, not a measurement.
- **8153, the maximum discharge power, follows the battery**: 0.0 kW at 10 % and at 0 %, 20.0 kW at 85 %, one reading each
  ([fourth](../sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md), [second](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-summary.md), [first](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md)).
- **With no Sungrow charger, the charger registers read 8552 = 0, 8048 = 0xA0 and 8049 = 0x55**, and its
  power 0 W: Daniel J's site has a Hager witty share and no Sungrow wallbox (the owner, #786, 2026-12-11), on both
  readings ([second](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-daniel-j-port503-2-summary.md)). 0 is no status V1.0.2 lists, so the sensor leaves it unnamed.
  With an idle wallbox 8552 = 1 and 8049 = 0xAA; 8048 reads 0xA0 there too ([fourth](../sources/ihomemanager-ihomemanager-sv930-001-00-p014-anonymous-port503-summary.md)).
  **8049 does not tell on its own**: beside a wallbox whose session had just ended, 8552 = 6 with 8049 = 0x55 and 8048 = 0xA7
  ([fifth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)), where the first, also at 6, read 0xAA. 8552 is the register that tells.
- **Where it answers:** slave 247, on port **502, 503 or 504**, and **each
  port takes one TCP connection**, so a port another client holds looks
  closed (Sungrow's V1.0.2 document, table 2, as
  `src/sungrow_modbus/ihomemanager/registers.py` records it). Maximo101 reports that their own integration and this one could
  not both read it ([fifth](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-maximo101-port503-summary.md)), which fits; Daniel J reports 502 to 504 open at once for several pollers (#786). No diagnosis has measured it yet. The diagnosis asks: before it closes its own connection, it opens a second one to each of 502 to 504, reads input 8000 once, and then reads again on its own, all recorded under `connection.second_connection` as *answered*, *refused* or *no answer* (`device-diagnosis/scripts/python/ihomemanager_direct.py`). The backend reconnects by itself, so a *held_after* of *answered* does not rule out that the first connection was dropped and re-opened. A port not opened in the app reads *refused* whatever the rule: read the ports against the app's forwarding settings. T-244 (iHomeManager connections per port).
- **Its Modbus TCP is off until opened** in the iSolarCloud app:
  *iHomeManager settings → Forwarding channel settings*, port 502, 503 or 504,
  SSL off (Sungrow's *iHomeManager Modbus Transfer User Guide*, 2025). Daniel J has 502-504 open at
  once for several pollers, and recalls that opening them needs the installer account (the owner, #786,
  2026-12-11, from memory).
- **Port 516 is not an iHomeManager's**: it is a [WiNet-S](device-winet-s.md)'s
  or a [wallbox](device-wallbox.md)'s Modbus over TLS. An iHomeManager is a *client* there: it
  drives the wallbox over 516, so that wallbox is not free for another client at its own
  address (reported in evcc's discussion #20739, [evcc cross-reference](../sources/cross-reference-evcc-summary.md)). One owner's
  Eco Charging failed beside this integration's wallbox entry ([the report](../sources/wallbox-beside-an-ihomemanager-2027-01-01-summary.md)).
- **Where a unit contradicts the document** (both from the
  [evcc cross-reference](../sources/cross-reference-evcc-summary.md)):
  - **Holding 8028, feed-in limitation, reads 0x55 off and 0xAA on**, where V1.0.2 says 0 and 1.
    On firmware `iHomeManager-SV930.001.00.P015`, 0xAA with 8031 at 20 % cut the feed-in of
    two SH10RT-20. The map decodes both pairs.
  - **Phase-to-neutral voltages are at input 4358, 4360 and 4362** (0.1 V, a 0 between each),
    which no document lists; 8555-8557 are line to line on a three-phase site. Read as
    `phase_voltages`, held `field`.
- **What V1.0.2 documents as writable**: the EMS mode (8024), a forced charge or discharge (8025, 8026),
  the feed-in limitation (8028, 8031), the VPP heartbeat (8033), **Start/Stop for the whole system (8047)**,
  the charger (8048-8050) and the active power limitation (8051, 8052); of them only 8031 written on hardware, and refused (above)
  ([controls](../sources/protocol-controls-sg-ihomemanager-logger-2026-11-28-summary.md)). The integration's
  capability test reads back the two limitations at 100 %, the feed-in one in both orders (ratio then switch,
  switch then ratio), since every unit so far refused 8031 while 8028 was off; and caps export at about half for half a
  minute, switch first, while the house exports, or where it does not with the battery held in compulsory mode
  (paused where it charges, else discharging the load and 2 kW more); only from a documented state with the limitation off
  (`src/sungrow_modbus/ihomemanager/capability_test.py`). The ratio goes back before the switch. On every unit read here that leaves the
  active limitation out, since 8051 reads 0 and 8052 0x7FFF, on all four. The document gives 8157 no sign: the
  cap is judged by its size, and each run records which sign export read. **A forced charge and discharge
  are in the same test, on until the owner switches them off**: in self-consumption 8025/8026 stood at stop and 0 for
  six hours on the [third unit](../sources/ihomemanager-ihomemanager-sv930-001-00-p023-kev-wegn-port502-summary.md) while its
  battery moved, so they are settings that can be put back there. The
  [first unit](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md) read discharge at 6.8 kW
  in self-consumption beside 0.81 kW of battery power, and from that state the test writes nothing. No unit has run them.
  **The charger's mode (8048) has a check of its own, off until the owner switches it on**: the other documented
  mode (0xA0 fast, 0xA1 eco) written, read back and put back, only while 8552 reads 1 (no car plugged in) and 8048
  a documented mode, so the 0xA7 the fifth unit read stops it. A readback, not what a car does with it; an owner
  reports changing the mode through 8048 from their own YAML (#816, not measured). No unit has run it.
  T-260 (Charger mode through iHomeManager).
- **No serial number** in either revision of Sungrow's document, nor in the
  MIT template. What it says about itself is a type code (`0x072A`), the
  protocol number ("AW0"), the protocol version and its application software
  version.
- **What it is not, by its document:** a gateway. It forwards system energy dispatch data,
  not the devices behind it, so its inverters are separate endpoints. **One reading contradicts
  that, in part**, and a user's report agrees that something is passed on (Jellyneck, on Discord,
  2026-12-10, no document: an iHomeManager typed by its address and port 504 was added as an
  inverter and a battery): an SH15T "connected with IHomemanager", read in 0.1.0a43, anonymous
  ([the diagnosis](../sources/unknown-1p-anonymous-anon-223557-battery-sbh150-direct-lan-summary.md)). Units 1 and 2 answered through it, but the inverter's identity did not
  (5000 0xFFFF, no firmware block), and at night its live values read 0 or 0xFFFF, phase voltages
  included; the nominal power (150, 15 kW), the battery capacity (1520) and the SBH150's cells
  at unit 2 were right. One alpha reading at night, through a proxy, so it narrows the claim
  rather than settles it: something answers for the inverter behind it, and what it answers is
  not a reading to trust.
- **It announces itself over mDNS**: `iHomeManager-WebServer`, `_http._tcp`, port 502, `board=SUNGROW;8;iHomeManager;<serial>;`, at
  [Omar](installation-omar.md)'s, at [kev-wegn](installation-kev-wegn.md)'s ([the SG's diagnosis](../sources/sg15rt-p2-3p-kev-wegn-anon-535678-summary.md))
  and at [Maximo101](../sources/maximo101-ac22e01-empty-download-2026-12-21-summary.md)'s, where a second record, `PowerCore-instance` on port 80, carries the same serial. Home
  Assistant offers it from the first record and adds it at the first of ports 502 to 505 where unit 247 answers, or says where to open one
  (`_async_add_announced_ihomemanager` in `custom_components/sungrow_modbus/config_flow.py`); the second record is left alone.
- **How it is noticed:** `identify()` probes input 8000 on unit 247, and
  calls it an iHomeManager **only for type code 0x072A**. A Sungrow Logger
  answers a type code there too, with its device counts at 8005-8006, by the
  map posted in discussion #262; any other code is reported by its number
  and not read (`discovery.UNIT_247_DEVICE`).
- **In Home Assistant:** the network search asks unit 247 on every open
  port 502-505, the address form at the typed port and then on the others where nothing answers, and each offers an
  iHomeManager as an entry of its own (`custom_components/sungrow_modbus/config_flow_search.py`).
  Where an inverter answers at the same address too, the owner chooses.
  *Reconfigure* moves the entry to another address or port where the same kind answers; its
  unique id stays the place it was first found, which its entities are keyed by. It has
  read-only sensors (`custom_components/sungrow_modbus/ihomemanager_descriptions.py`,
  which leaves out 8554, the unknown codes, channel 2 and 8029) and its
  diagnosis. The entry holds its port while loaded, and each port takes one
  connection. *Diagnosis: start* builds the
  same document as the terminal (`custom_components/sungrow_modbus/device_diagnosis.py`,
  from the library's `ihomemanager` package). Identified by kind, host and
  port, since it documents no serial. Run on five real units; the capability test on two, seven runs.
- **How it is read:** `sungrow_diagnosis.py` reads it with
  `device-diagnosis/scripts/python/ihomemanager_direct.py`, into a document of
  its own (`"document": "ihomemanager"`): every register the document defines,
  then the gaps between them. Any text in a gap is masked and published only
  as a stand-in, since an undocumented serial would sit there; see
  [serial anonymization](../concepts/serial-anonymization.md). It reaches
  contributors with the first release that has `sungrow_modbus.ihomemanager`.
- **Sungrow hands out V1.0.2 with "V1.0.1" on its cover**: the copy a user attached to #815 has V1.0.2 (2026-01-21:
  8028 added, 8031 S32 to S16) in its change list and in its tables, the same registers as the map. Its own example reads
  register 8000 at protocol address 7999. Read the change list, not the cover.
- **The map:** Sungrow's V1.0.2 document, in
  `src/sungrow_modbus/ihomemanager/registers.py`, each field marked with its
  source; compared with the MIT template in the
  [cross-reference](../sources/cross-reference-modbus-manager-summary.md).

[ra1k-0](installation-ra1k-0.md) reports an iHomeManager installed, and names it
as a poller of the inverter. What is still open about the registers:
[what an iHomeManager answers](../queries/what-does-an-ihomemanager-answer.md).

## What Sungrow's manual adds

From the German manual Ver14 of 2025-01 ([summary](../sources/ihomemanager-user-manual-ver14-summary.md)), not measured here:

- It reaches a WiNet-S2 and a charger over **port 516 with TLS**, so switching that port or its TLS off on either takes
  it away from the iHomeManager.
- At most five inverters, one charger and one heat pump. Listed: SH5.0-10RT-20, SH5-25T, SG5.0-20RT and -P2; the older
  SH-RT and the SH-RS are not.
- Self-consumption has a purchase and a feed-in threshold, and in a time plan the battery does not discharge outside its
  windows. A battery idle beside an import can be either of these, not a fault.
- Storm protection charges to the upper SoC limit whatever else is set.
- **EnWG 14a** (from P008, digital input DI4, [iSolarCloud manual](../sources/isolarcloud-user-manual-v146-summary.md)): while it acts the battery takes at most 4.2 kW
  from the grid, an emergency charge included, and the charger and heat pump strategies are off.
- From P021 a custom mode charges and discharges in windows at 25, 50 or 100 % of the maximum power (the same manual).
- It also forwards Modbus on RS485, and takes up to 50 kW of inverters ([guides](../sources/wallbox-logger-and-integrator-guides-summary.md)).
