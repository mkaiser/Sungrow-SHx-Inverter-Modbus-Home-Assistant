---
type: concept
title: Contention
tags: [modbus, sessions, polling]
created: '2026-10-29'
---

# Contention

A Sungrow accepts **very few simultaneous sessions**, and the recovery is
**90 seconds of quiet**.

- **The signature is progressive**: each retry dies a little further into the
  poll. A bad block fails at the same address every time. Repetition tells
  them apart.
- **A short retry is not a retry.** The capability test's opening reads back off
  for **5, 20, 45 and 90** seconds (`dump.CONTENTION_BACKOFF`), and so do the
  diagnosis's probes of the pack units, whose answer names the battery in a filename.
- **The contention is often self-inflicted**: probes and runs opened back to
  back, on top of a polling YAML package.
- **This is why one config entry is one serialized connection.** Home
  Assistant's `modbus` integration shares one connection between everything
  pointed at the same host and port. Two writes issued at once queue, and the
  second one's timeout starts while it is still waiting. So
  `PARALLEL_UPDATES` is 1 on the write platforms.
- **A WiNet-S served three connections at once, 502 and 516 together**: at [bar12](../entities/installation-bar12.md) the
  fourth was refused at once on either port, and the three went on answering
  ([the count](../sources/bar12-winet-connections-2026-12-19-summary.md)). The inverter's own LAN port is not counted.
- **A WiNet-S port 516 exhausts under rapid reconnects** just as 502 does
  ([WiNet-S](../entities/device-winet-s.md)).
- **A Modbus proxy in front of the inverter's port shares it cleanly.** An anonymous SH10RT-V112
  read through a modbus-proxy add-on while Home Assistant's YAML package polled through the same
  proxy answered 36 of 36 blocks in every round with no reconnect, exactly as a direct run ten
  minutes later with nothing else polling
  ([through the proxy](../sources/sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan-summary.md),
  [direct](../sources/sh10rt-v112-b001v000p020-3p-anonymous-anon-334725-battery-thirdparty-meter-direct-lan-2-summary.md)).
  Register 6100 answered through it, so transport detection still saw the cable -- but a
  config entry's own probe of a proxy at [mkaiser](../entities/installation-mkaiser.md) got
  no answer from 6100 at all, three times, where the same entry read `direct` at the
  inverter's own LAN port
  ([the proxy reading](../sources/mkaiser-modbus-proxy-2026-11-16-summary.md)); whether a
  proxy carries the block for every session is
  [open](../queries/does-a-modbus-proxy-carry-6100.md). The same held
  **under two other clients**: an anonymous SH10RT-V112 on P023, read through modbus-proxy 1.1.0
  while the YAML package and evcc both polled through it, answered 37 of 37 blocks in both rounds
  with no reconnect and no link drop
  ([the reading](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-334551-battery-sbr128-meter-direct-lan-summary.md)).
- **Behind a Modbus proxy, a unit nobody answers on costs the questions after it.** The proxy at
  [gerd](../entities/installation-gerd.md)'s held the link for about 20 s after one: with a shorter timeout the reads of
  units that do answer timed out as well, then the connection dropped
  ([the reads](../sources/gerd-silent-unit-2026-12-20-summary.md)). [bar12](../entities/installation-bar12.md)'s WiNet-S
  and LAN port, with no proxy, answered the next read at once
  ([the comparison](../sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md)). So a probe that got no answer waits
  for the inverter before the next one (`src/sungrow_modbus/prober.py`). Each unit that is not there costs 20 s so, for
  every reader of the proxy: 101 s at a house with none of the devices looked for
  ([the setup](../sources/mkaiser-proxy-setup-0-1-79-2026-12-20-summary.md)). So the integration asks a silent unit once and
  keeps that (`custom_components/sungrow_modbus/silent_units.py`). A kept unit is asked for a device the entry has had
  only when the units that answer do not hold it: asked for every device it had, a dongle with a pack and a wallbox behind
  it paid two timeouts for the empty unit 4 at each start. An owner's start went from about 5 to 31 s on 1.1.0, which
  that would explain; their log has not confirmed it (discussion #828).
  Because that answer is kept, one lost read must not be it: a unit that did not answer is asked once more, after the
  inverter answers again and a pause of the backoff's first step (`prober.RETRY_PAUSE`), and only then counts as silent
  (`tests/test_prober.py`). That second ask is not measured on hardware: a simulated link.
  **A block the inverter does not answer does the same to the block after it**: at an SH10RT-V112 on 51.05 behind
  modbus-proxy 0.8.0, 13250 went unanswered and the realtime read after it timed out about 0.1 s before the
  proxy let go, so setup failed (#813, [the reading](../sources/sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan-summary.md);
  the timing reproduced against a simulated inverter by the author of #818). So after a block's timeout or lost
  connection the poll asks 5000 until the inverter answers, at most three times, and only that block fails
  (`SungrowInverter.async_link_back`, `src/sungrow_modbus/hybrid_inverter/device.py`); 51.05 is no longer asked those blocks at all
  ([firmware gating](firmware-gating.md)).
- **Not every timeout under polling is contention.** At [peter-sm](../entities/installation-peter-sm.md)'s SH10RT-V112 on
  P023, over its own LAN port with nothing else polling by the owner's account, one read in a poll times out every 6 to 16
  minutes and the inverter resets the session in the same second (#826), while every block answers three rounds with the
  polling held off ([the reading](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-4-summary.md)).
  So a block that answered before is asked once more when the inverter answers again, and a lone miss keeps its
  entities on their last value (`RIDDEN_OUT`, `custom_components/sungrow_modbus/coordinator.py`;
  `_async_update_components`, `src/sungrow_modbus/hybrid_inverter/device.py`), T-265 (Ride out session resets).
  The pack's unit shares that session: at two more SH10RT-V112 over the LAN port its summary read (10741-10749 at unit
  200) got no answer about once a night, a timeout or *connection lost before response* (#826, the owners' log lines;
  no diagnosis came with them). Its poll waits for the inverter and asks again the same way
  (`SungrowBatteryCoordinator._async_ask_again`, `tests/test_battery_entities.py`).
- **Setup rides out a dropped session too**, at an address somebody typed: an SH10RT-20 on its LAN port reset the
  session three times in one second while it was being added, and setup gave up on the first (#842, the owner's log; why it
  drops is not known). It is asked again after 5 and 20 seconds, where the port still opens; the search asks once
  (`async_probe_after_drop`, `custom_components/sungrow_modbus/config_flow_probes.py`,
  `tests/test_config_flow_manual.py`). That the pauses are long enough at that house is not shown. Its WiNet-S path drops as well,
  2216 times in one diagnosis, 27 of 40 blocks dropping and then answering, and the very block setup stops at answers there
  ([the reading](../sources/sh10rt-20-3p-anonymous-anon-357466-battery-unknown-winet-wlan-summary.md)).
- **One write lost the connection at the same place twice**: the charge window's write of
  register 33213 at [peter-sm](../entities/installation-peter-sm.md), in both capability tests of
  2026-11-02, over the cable. Whether that is the register or the link is
  [open](../queries/does-writing-33213-drop-the-link-at-peter-sm.md).

Diagnoses read while Home Assistant polled carry a `contention` block
saying who polled and whether the block read test ran; for example
[sisu70](../entities/installation-sisu70.md).

## A setup is a round of probes

So the integration avoids a second one. The options flow writes an entry's data and its options in one update:
written apart, each update called the listener and each call set the entry up again, two setups back to back
(`_async_save` in `custom_components/sungrow_modbus/options_flow_ids.py`, `tests/test_config_flow_promote.py`).
The options page words the route setup measured and reads 6100 itself only where setup got no answer
(`options_flow_page.py`, `tests/test_options_evidence.py`), and no EnergyBridge is asked for at a unit a wallbox
answered at (`custom_components/sungrow_modbus/__init__.py`, `tests/test_energybridge.py`).

