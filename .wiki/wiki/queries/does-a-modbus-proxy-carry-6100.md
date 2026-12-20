---
type: query
title: "Does a Modbus proxy carry register 6100?"
tags: [proxy, transport, register-6100, mkaiser]
created: '2026-11-16'
query: "Through a modbus-proxy, does input 6100 answer for every session, or only for a short one of the reader's own?"
results_count: 9
---

# Does a Modbus proxy carry register 6100?

**Yes. What lost the answer was the question before it.** A Modbus proxy can hold the link for about 20 s after a unit
nobody answers on, and the setup asked units 200, 3 and 248 right before 6100. At
[gerd](../entities/installation-gerd.md)'s proxy 6100 answers when asked first and gets nothing right after a silent unit,
on both of its ports ([the comparison](../sources/silent-unit-proxy-and-dongle-2026-12-20-summary.md)). The setup reads 6100
first now (`async_setup_entry` in `custom_components/sungrow_modbus/__init__.py`). With that
order an entry on [mkaiser](../entities/installation-mkaiser.md)'s own proxy, where the question came up, reads *Connection*
direct ([the setup](../sources/mkaiser-proxy-setup-0-1-79-2026-12-20-summary.md)).

The evidence from before, which this fits: a short probe of its own got the answer, and a config entry did not.

**For it.** An anonymous SH10RT-V112 read through a modbus-proxy add-on
answered [register 6100](../entities/register-6100.md), so transport
detection saw the cable behind it
([the reading](../sources/sh10rt-v112-b001v000p020-3p-anonymous-anon-33472554127-battery-thirdparty-meter-direct-lan-summary.md)).
**Both of [swo14](../entities/installation-swo14.md)'s cluster inverters** answer it through a
proxy as well, each on a port of its own, and on the entry's ordinary polling connection rather
than a probe of its own -- which is the case mkaiser's entry could not get an answer for
([the host](../sources/sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-summary.md),
[the slave](../sources/sh10rt-20-3p-sw14-anon-25617150722-battery-none-direct-lan-summary.md)).
Both answered again a week later, with evcc and the YAML package polling beside
([host](../sources/sh10rt-20-3p-swo14-anon-00541024454-battery-thirdparty-meter-direct-lan-3-summary.md), [slave](../sources/sh10rt-20-3p-swo14-anon-25617150722-battery-none-direct-lan-summary.md)).
[firetribe](../entities/installation-firetribe.md)'s proxy carries it to the entry too ([the reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-56336064800-battery-sbr096-meter-direct-lan-2-summary.md)).
At [mkaiser](../entities/installation-mkaiser.md) the config flow's own probe
of the proxy's address answered too, which is why the search labelled the
proxy "the inverter's own LAN port"
([the proxy reading](../sources/mkaiser-modbus-proxy-2026-11-16-summary.md)).

**Against it.** At the same house, in the same evening, a config entry
pointed at that proxy read 6100 as **neither answered nor refused** three
times -- at setup, after a reload and after a cold boot -- and its
*Connection* sensor stayed unknown. Moved to the inverter's own LAN port the
same entry read **direct** within a minute, and moved back it was unknown
again ([the proxy reading](../sources/mkaiser-modbus-proxy-2026-11-16-summary.md)).

**On 2026-11-21 the same proxy carried it to an entry.** An entry on the production
Home Assistant itself, pointed at the add-on's internal hostname with the YAML package
still polling through it, read 6100 as answered in its diagnosis (`winet_restricted_block_6100`,
and the capability probe present) -- yet its *Connection* sensor stayed unknown
([the production install](../sources/mkaiser-production-install-2026-11-21-summary.md)).
So the proxy does carry the block to an entry's connection, with another poller busy;
what did not get an answer is the entry's route probe, which came after the silent units.

## What the integration does where 6100 says nothing

**It keeps the entry's own answer, and shows unknown.** Decided 2026-11-16,
against two alternatives:

- **Carrying the flow's measurement into the entry** would print "the
  inverter's own LAN port" for a path this entry has never read. It is a
  measurement, so it is not a guess -- but it is one taken by another session,
  and storing it makes the entry state as fact what it could not confirm. The
  same objection as reading a capability off a datasheet instead of the wire.
- **Retrying the probe** would cost reads for a line of description; asked first, it is not needed.

The route gates nothing: it says which unit to ask for the pack first, names the path on the device page and feeds the *Connection* sensor (`custom_components/sungrow_modbus/route.py`,
`custom_components/sungrow_modbus/sensor.py`). So unknown costs a line of
description, not a capability, and it is the true answer: this entry asked and
was not told.
