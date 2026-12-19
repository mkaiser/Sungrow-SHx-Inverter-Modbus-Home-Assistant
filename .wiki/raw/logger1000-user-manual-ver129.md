# Sungrow's Logger1000A/B user manual, Ver129

What the *Logger1000A/B* user manual (UEN-Ver129-202609) says that bears on reading through a
Logger, read on 2026-12-19: ports, Modbus, device list, energy management, chargers, certificates
and technical data; the mounting, cloud and grid-code chapters were skimmed. Facts in this
project's words; the PDF stays outside the repository. It names no registers. `P0xx` is the
firmware `LOGGER-SV300.001.00.P0xx` from which a function exists.

## Modbus

- Ports 502 to 516 forward Modbus. **516 is on by default, with TLS; every other is off, and
  without TLS.** Each port and its TLS are switched under System > Forwarding Configuration (P044).
- Three roles: server (Modbus TCP), client (the Logger connects out to a server), RTU on up to two
  COM ports. Up to 15 Modbus TCP links.
- A device behind it is read at its **address for Modbus forwarding**, 1 to 246, in the device
  list, from P043.
- When holding registers of the devices are written or forwarded, at least 10 s between accesses.
- **White list:** Modbus can be limited to listed client IP addresses.
- **Communication interruption protection:** when a named client is silent for a set time, the
  Logger sets the inverters to a set output percentage. The same for RTU from P063.
- The Modbus TCP certificate, like the HTTPS one, is preset with a 25-year validity and
  replaceable (P044); an expired preset one still works.
- RS485 default 9600 baud, no parity, 1 stop bit. ETH default 12.12.12.12, unless DHCP is on.
- At most 30 devices; 3 RS485 ports.

## Energy management, for hybrids behind it

- It needs **remote power control off** on the Logger.
- Modes: self-consumption (with thresholds on feed-in and purchase, and windows for discharging
  and forced charging, forced charging first where they overlap), time plan, compulsory
  (charge, discharge, stop at a set power), AI mode (P058, not with chargers).
- System power backup keeps a reserved SoC of 10 to 100 % (P058).
- The battery's discharge cut-off SoC and emergency charging SoC are set per device.

## Chargers

- AC22E-01 (P054), IDC30E and IDC180E, over Modbus TCP, by the charger's IP address and port.
- A charger runs in OCPP mode by default; **EMS mode is switched on first, in iEnergyCharge or on
  the charger's display.**
- AC22E-01 settings: power limit 11 or 22 kW (22 by default), plug and play, offline current 6 to
  32 A (16 by default).
- Modes: eco and economic, eco and fast, fast. Where drawing from the grid is not allowed, a
  stopped charge starts again only after unplugging and plugging in.
