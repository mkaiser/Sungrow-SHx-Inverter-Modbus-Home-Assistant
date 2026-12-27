---
type: concept
title: Transport detection
tags: [transport, winet-s, capabilities]
created: '2026-10-29'
---

# Transport detection

Whether a reading came over a cable to the inverter's own LAN port or through
a [WiNet-S](../entities/device-winet-s.md) changes what can be read, so
capability varies by transport as well as by model.

- **Measure it with [register 6100](../entities/register-6100.md)**: it
  answers on a cable and is refused through a dongle. **It also answers over
  RS485** (icefest's SH6.0RS through a Waveshare converter,
  [the diagnosis](../sources/sh60rs-b000v001p066-1p-icefest-anon-85753181177-battery-sbr192-meter-direct-lan-summary.md)), so "direct"
  means *no communication module in the path*, LAN port or RS485 alike, and
  only the owner's answer tells the two apart: `rs485` (*the inverter's RS485 port, through a Modbus gateway or
  server*), whose file-name word is `rs485` and whose verdict still reads direct
  (`src/sungrow_modbus/document_transport.py`). Without it, an SH15T owner reading through a Modbus server found no
  answer that fit ([the reading](../sources/sh15t-3p-anonymous-anon-15095347842-battery-sbh100-meter-direct-lan-summary.md)).
- **A Logger refuses 6100 too**: two inverters read through a Logger1000A
  ([code-imstillalive](../entities/installation-code-imstillalive.md)) refused it, and the
  verdict is "through a communication module". Which module is the owner's answer:
  a measured module without it is `module` in a filename, and `winet` or `logger`
  only from the answer (`document_label._transport_word`; a document before
  schema 30 named it `winet`).
- **A Modbus proxy forwards 6100**, so what the probe reports is the path
  *behind* the proxy, not the hop to it: a proxy in front of a cable reads
  as a cable. Ask it before any unit that may stay silent: right after
  one, the proxy loses the answer. The diagnosis's probes do: 6100 stands
  before 13250, which many devices leave unanswered, and after any probe
  left unanswered they wait for the link before the next one, and ask the
  first probe once more (`PROBES` in `src/sungrow_modbus/document_probes.py`,
  `async_probe_words` in `src/sungrow_modbus/diagnosis.py`,
  `tests/test_diagnosis_api.py`)
  ([why](../queries/does-a-modbus-proxy-carry-6100.md),
  [the reading](../sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md)). What
  tells a proxy from the inverter is its MAC, not a register:
  [telling a proxy from the inverter](telling-a-proxy-from-the-inverter.md).
- **The generated tables read the measurement first** (`route_of` in
  `scripts/generate/document_route.py`, for `doc/compatibility.md`,
  `doc/firmware_support.md` and the wanted list): an owner's answer stands
  where it agrees with the verdict or the verdict claims nothing, and adds
  what no register says (wired or WiFi, a Logger, RS485). Contradicted, the
  row is read as measured and its Connection cell shows both: three
  documents whose owners said direct LAN while 6100 was refused had lost
  their dongle mark, and printed a module's zeros as trackers the inverter
  has (`tests/test_compatibility_table.py`).
- **Not with 13265**, which names the fitted module, not the one in the path.
- **Not with round-trip time**, which times the reader's path.
- **WiFi versus Ethernet is not determinable** over Modbus.
  `user_inputs.transport` is the only source.
- The diagnosis's verdict (`connection.verdict`) compares the owner's answer
  with the measurement. Exit 4 means they still disagree, and that document
  is not published until it is settled.

## What differs by transport

| Read | Cable | WiNet-S |
| --- | --- | --- |
| input 2612, 2628 (sub-controller, battery firmware) | answers ([padded](padded-frames.md)) | exception 0x02 |
| input 6100 | answers | refused |
| SBR cells and modules | answer | refused ([SBR](../entities/device-sbr-battery.md)) |
| a wallbox | never | unit 3, or 4 at one house ([wallbox](../entities/device-wallbox.md)) |
| a write's readback | current | stale |
| dumped addresses that answer | about 1461 of 1510 | about 1020 |

Which unit ids answer depends on transport too; see
[identify by what answers](identify-by-what-answers.md).
