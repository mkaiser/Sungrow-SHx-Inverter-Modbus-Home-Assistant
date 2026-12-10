---
type: entity
title: iHomeManager
tags: [ihomemanager]
created: '2026-10-29'
---

# iHomeManager

Sungrow's energy manager. **Measured once here**, from Home Assistant, on port 503, firmware
`iHomeManager-SV930.001.00.P020`: all 56 mapped fields answered
([the diagnosis](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md)). evcc's users have read a few
registers on theirs ([evcc cross-reference](../sources/cross-reference-evcc-summary.md)).

- **Measured here:** 8028 reads 0x55 for off; 8555-8557 are line to line (416-419 V) and
  4358-4362 phase to neutral (240-241 V); the protocol number at 8001-8002 is "AW0" read low
  word first, as the map now reads it (the document itself, read before, says "0"); 8554 reads 0, which the
  map calls single phase, on a three-phase site; and inputs 8645-8650 hold a masked text whose
  stand-in matches an inverter's, so the undocumented range carries a managed device's serial
  ([the diagnosis](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md)).


- **Where it answers:** slave 247, on port **502, 503 or 504**, and **each
  port takes one TCP connection**, so a port another client holds looks
  closed (Sungrow's V1.0.2 document, table 2, as
  `src/sungrow_modbus/ihomemanager/registers.py` records it).
- **Its Modbus TCP is off until opened** in the iSolarCloud app:
  *iHomeManager settings → Forwarding channel settings*, port 502, 503 or 504,
  SSL off (Sungrow's *iHomeManager Modbus Transfer User Guide*, 2025).
- **Port 516 is not an iHomeManager's**: it is a [WiNet-S](device-winet-s.md)'s
  or a [wallbox](device-wallbox.md)'s Modbus over TLS. An iHomeManager is a *client* there: it
  drives the wallbox over 516, so that wallbox is not free for another client at its own
  address (reported in evcc's discussion #20739, [evcc cross-reference](../sources/cross-reference-evcc-summary.md)).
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
  the charger (8048-8050) and the active power limitation (8051, 8052); none written on hardware yet
  ([controls](../sources/protocol-controls-sg-ihomemanager-logger-2026-11-28-summary.md)). The integration's
  capability test reads back the two limitations at 100 %, and caps export at about half for half a
  minute while the house exports, only from a documented state with the limitation off
  (`src/sungrow_modbus/ihomemanager/capability_test.py`); on the one unit read here that leaves the
  active limitation out, since 8051 reads 0 and 8052 0x7FFF. **8157's sign is undocumented**: the
  cap is judged by its size, and each run records which sign export read.
- **No serial number** in either revision of Sungrow's document, nor in the
  MIT template. What it says about itself is a type code (`0x072A`), the
  protocol number ("AW0"), the protocol version and its application software
  version.
- **What it is not, by its document:** a gateway. It forwards system energy dispatch data,
  not the devices behind it, so its inverters are separate endpoints. **One reading contradicts
  that, in part**, and a user's report agrees that something is passed on (Jellyneck, on Discord,
  2026-12-10, no document: an iHomeManager typed by its address and port 504 was added as an
  inverter and a battery): an SH15T "connected with IHomemanager", read in 0.1.0a43, anonymous
  ([the diagnosis](../sources/unknown-1p-anonymous-anon-22355753531-battery-sbh150-direct-lan-summary.md)). Units 1 and 2 answered through it, but the inverter's identity did not
  (5000 0xFFFF, no firmware block), and at night its live values read 0 or 0xFFFF, phase voltages
  included; the nominal power (150, 15 kW), the battery capacity (1520) and the SBH150's cells
  at unit 2 were right. One alpha reading at night, through a proxy, so it narrows the claim
  rather than settles it: something answers for the inverter behind it, and what it answers is
  not a reading to trust.
- **How it is noticed:** `identify()` probes input 8000 on unit 247, and
  calls it an iHomeManager **only for type code 0x072A**. A Sungrow Logger
  answers a type code there too, with its device counts at 8005-8006, by the
  map posted in discussion #262; any other code is reported by its number
  and not read (`discovery.UNIT_247_DEVICE`).
- **In Home Assistant:** the network search asks unit 247 on every open
  port 502-505, the address form at the typed port and then on the others where nothing answers, and each offers an
  iHomeManager as an entry of its own (`custom_components/sungrow_modbus/config_flow.py`).
  Where an inverter answers at the same address too, the owner chooses.
  *Reconfigure* moves the entry to another address or port where the same kind answers; its
  unique id stays the place it was first found, which its entities are keyed by. It has
  read-only sensors (`custom_components/sungrow_modbus/ihomemanager_descriptions.py`,
  which leaves out 8554, the unknown codes, channel 2 and 8029) and its
  diagnosis. The entry holds its port while loaded, and each port takes one
  connection. *Diagnosis: start* builds the
  same document as the terminal (`custom_components/sungrow_modbus/device_diagnosis.py`,
  from the library's `ihomemanager` package). Identified by kind, host and
  port, since it documents no serial. Run on a real unit once
  ([the diagnosis](../sources/ihomemanager-ihomemanager-sv930-001-00-p020-anonymous-port503-summary.md)).
- **How it is read:** `sungrow_diagnosis.py` reads it with
  `device-diagnosis/scripts/python/ihomemanager_direct.py`, into a document of
  its own (`"document": "ihomemanager"`): every register the document defines,
  then the gaps between them. Any text in a gap is masked and published only
  as a stand-in, since an undocumented serial would sit there; see
  [serial anonymization](../concepts/serial-anonymization.md). It reaches
  contributors with the first release that has `sungrow_modbus.ihomemanager`.
- **The map:** Sungrow's V1.0.2 document, in
  `src/sungrow_modbus/ihomemanager/registers.py`, each field marked with its
  source; compared with the MIT template in the
  [cross-reference](../sources/cross-reference-modbus-manager-summary.md).

[ra1k-0](installation-ra1k-0.md) reports an iHomeManager installed, and names it
as a poller of the inverter. What is still open about the registers:
[what an iHomeManager answers](../queries/what-does-an-ihomemanager-answer.md).
