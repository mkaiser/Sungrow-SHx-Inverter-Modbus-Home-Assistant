# Sungrow's MG5/6/8/10/12RL user manual, Ver13

What *User Manual Hybrid Inverter MG5/6/8/10/12RL*, MG5/6/8/10/12RL-UEN-Ver13-202604 (150 pages), says about how
the inverter is reached, read on 2026-12-31 with the MG5RL/MG6RL datasheets beside it. Facts in this project's
words; the manual forbids reproduction, so the PDF stays outside the repository (the maintainer's
`~/.claude/sungrow/manuals/`). Found at info-support.sungrowpower.com,
`/product-material/26f6549c-5133-4cfe-b7fc-08efefda5cbd.pdf`.

## No LAN port on the inverter (table 6-1, section 6.9)

- The inverter's communication terminals are two: **COM1**, "communication accessory port to be connected to
  WiNet-S2 communication module", and **COM2**, for RSD, CT, meter, RS-485/CAN, DRM and DO. There is no RJ45
  network socket on the inverter itself.
- Section 6.9 names a "LAN function": third-party control of on/off, derating, charging and discharging
  "through the Modbus TCP/IP protocol". Section 6.9.1 says the WiNet-S2 supports Ethernet and WLAN, and its
  *Ethernet Communication* step crimps an RJ45 plug onto the cable and then installs the WiNet-S2: the Ethernet
  socket is the module's.
- WiNet-S2 software `WINET-SV300.001.03.P030` or later is required.
- The datasheets' "Ethernet (optional), WLAN (optional)" is therefore the WiNet-S2 (MG5RL/MG6RL datasheet and
  MG5RL/MG6RL/MG8RL/MG10RL with MGL060 datasheet, both: "CAN, RS485, Ethernet (optional), WLAN (optional)").

## No RS485 for a third party (table 6-2)

COM2's pins: DO, two parallel ports (master/slave), DRM and RSD (both "reserved, contact Sungrow"), BAT_TEM,
**METER A2/B2** for the smart meter, CT, and **BMS-485/CAN**, where only CAN H/L are used for a lithium battery
and "RS485 protocol is reserved" (contact Sungrow). No RS485 pair is offered for monitoring, unlike the SH-T's.
