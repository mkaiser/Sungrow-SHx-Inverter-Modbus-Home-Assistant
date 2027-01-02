---
type: entity
title: WiNet-S communication module
tags: [dongle, winet-s, transport]
created: '2026-10-29'
---

# WiNet-S communication module

Sungrow's WiFi/Ethernet dongle. It plugs into the inverter, forwards Modbus
TCP on port 502, and serves the same Modbus inside TLS on **port 516**. Much of
what a diagnosis sees through it is the dongle's doing, not the inverter's.

## Which module fits which inverter

By Sungrow's user manual Ver12 ([summary](../sources/winet-s-s2-user-manual-ver12-summary.md)): the
**WiNet-S** alone for the [SH-RT](device-sh-rt.md), SH5.0-10RT and -20; the **WiNet-S2** alone for the
[SH-T](device-sh-t.md), the SH8.0/10RS, the SH5.0/6.0RS-20 and the SG-RT-P2; either for the SH3.0-6.0RS and the
[SG-RS](device-sg-rs.md). Contributors, and pages here that repeat them, often say "WiNet-S" for both, and a
diagnosis does not record which module it was: on an SH-T or an SH10RS, read "WiNet-S" as a WiNet-S2 unless the
page names its firmware (`WINET-SV200` is the S, `WINET-SV300` the S2).

## What it changes

| Behaviour | Consequence | Page |
| --- | --- | --- |
| Refuses input **6100** (0x02) | the measurement of transport | [register 6100](register-6100.md) |
| Refuses inputs **6196-6198**, the start of the daily PV yields (V1.1.16 6196~6226), where every cable reading answers | the history registers (daily, monthly, yearly yields from 6196 on) are cable-only | this page, below |
| Does not forward inputs **2612** and **2628** (sub-controller and battery firmware) | capability gating by transport, not a `layout.ISOLATE` case | [transport detection](../concepts/transport-detection.md) |
| Answers **an empty string** where the inverter refuses (13249, 13264, 13279) | "the block answered" is not evidence | [zero means absent](../concepts/zero-means-absent.md) |
| Answers **0** where the inverter answers 0xFFFF | invents MPPT3, MPPT4, a second meter channel | [zero means absent](../concepts/zero-means-absent.md) |
| Re-encodes **13000** (cable 0x0040 → 0x0000, 0x0080 → 0x8100) | duplicate running-state codes | [register 13000](register-13000.md) |
| Forwards a write and **reads it back stale**, indefinitely | legs A and B of the capability test are not evidence; only leg C survives | [capability test](../concepts/capability-test.md) |
| Under a polling Home Assistant, **stops answering mid-run**, and a write that timed out can still land; it also reports a stale sample after timeouts and a sample of all zeros ([gerd](installation-gerd.md)) | a restore through a dongle retries without deadline and reads the result over the other path where there is one | [the run](../sources/gerd-import-limit-2026-11-08-summary.md) |
| At [gerd](installation-gerd.md) on P022 it read the schedule's switch **33208** back current, but its window words **33210-33214** as 0 throughout, though the window took effect | the same register block, two behaviours; the cable confirmed the restore | [the schedule run](../sources/gerd-import-limit-schedule-2026-11-08-summary.md) |
| **The same words read real or stale by the read's first register**: at [bar12](installation-bar12.md) a read starting at 33207 or below returned the window 33210-33214 as the cable held it, one starting at 33208 or later returned zeros | at bar12 and [gerd](installation-gerd.md) the dump's blocks matched the cable everywhere, single registers did not ([the comparison](../sources/dongle-read-framing-2026-12-19-summary.md)), so the capability test compares both, and the integration reads the window's block from 33207 ([the poll's blocks](../sources/dongle-window-poll-2026-12-19-summary.md)); an [MG6RL](device-mg.md)'s WiNet-S2 read 33208 as 0 alone and 85 with its neighbours and in a block, twice, so the test never wrote it ([the run](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)), and the single reads through it and through a second MG6RL's WiNet-S2 gave 0 at the same nine registers ([the two](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-4-summary.md)); since then, through a link the transport check names a dongle, a lone 0 against a block and neighbours agreeing is settled for the block, which the restore also reads back, and every other difference is still left out ([the restore](../concepts/capability-test-restore.md)); from schema 36 every diagnosis through a module reads each answered holding word alone too and lists the differences (`src/sungrow_modbus/read_framing.py`); its first run, at bar12 twelve days after the comparison, found nine of the eighteen again, each 0 alone, and the other nine, the window among them, agreeing: the copy goes stale and is refreshed, so agreement holds for that moment only ([that run](../sources/dongle-read-framing-2026-12-31-summary.md)); at gerd the same eight as on 2026-12-19 read 0 alone on 2027-01-01, the cable holding the block's word at each, and over a cable no single read differs ([the cable beside it](../sources/dongle-read-framing-2027-01-01-summary.md)) | [the test over 516](../sources/bar12-tls-516-capability-test-2026-12-19-summary.md) |
| Not always: at [bar12](installation-bar12.md) on P023, writes of **13017** and **32998** through the dongle read back current at once, and the cable agreed | one dongle, one night; the rule above stands for the capability test | [forced startup](../sources/bar12-forced-startup-2026-11-07-summary.md), [import limit](../sources/bar12-import-limit-2026-11-07-summary.md) |
| Answers **0x04** to reads it answers alone, while other clients poll it ([firetribe](installation-firetribe.md), and reproduced at [gerd](installation-gerd.md)) | 0x04 through a dongle settles nothing, like 0x06 | [busy WiNet-S](../queries/does-a-busy-winet-s-refuse-with-0x04.md) |
| **One refuses far more**, with exception code 0x00: 5115, 5214, 5242, 13200 and the firmware blocks, and 5631 when read alone; one house of all read here, the dongle's firmware unknown | 5115, 5242 and 5631 are components of their own (`layout.ISOLATE`): in one component with the live values the first refusal emptied them all, and with 13020 the battery; 0x00 three times in a row counts as a refusal (`sungrow_modbus.device.says_absent`, `tests/test_sparse_dongle.py`), simulated from that house's words, not yet seen there. With 5214 refused the capability test's battery checks have no battery power, though 13022 and 13001 answer: T-391 (Sample battery fallback) | [the reading](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-summary.md), [on 1.2.0b2](../sources/sh80rt-20-3p-anderas00001-anon-733159-battery-sungrow-winet-lan-summary.md) |
| Forwards writes of the **EV charger block** (33540, 33541, 33545) and the wallbox's live values beside them, at [Josch](installation-josch.md) | the managed wallbox test runs through the dongle alone, judged by the car | [the run](../sources/sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan-summary.md) |
| Forwards a write of **the clock** (5000-5005) and reads it back running on, on an SH8.0RT-20 | an old copy cannot run on, so a confirmed clock check counts through a dongle | [the run](../sources/sh80rt-20-3p-anonymous-anon-733159-battery-sungrow-direct-lan-2-summary.md) |
| Refuses the SBR's cells and modules blocks | fewer pack fields | [SBR battery](device-sbr-battery.md) |
| Refuses each of these the same way on every poll, with 0x02 | the integration asks a block refused before it ever answered only once per load, and logs it at debug (`sungrow_modbus.device.RefusalMemory`, `tests/test_refused_blocks.py`); GalKar83's SH15T warned at every start before (#786) | [a failed read is not a refusal](../concepts/failed-read-is-not-refusal.md) |
| Faults when the wallbox behind it is polled faster than every 10 s, by an ioBroker user's account ([shcshc76](../sources/cross-reference-shcshc76-summary.md)); not measured here | the wallbox's poll stays at 10 s or slower | [wallbox](device-wallbox.md) |
| Carries a [wallbox](device-wallbox.md) at unit **3** | moving to a cable loses it, unless the wallbox has an address of its own and an entry of its own there | [identify by what answers](../concepts/identify-by-what-answers.md) |

A dongle forwards about 1020 of 1510 dumped addresses, where a cable forwards
1461.

## What cannot be learned through it

- **WiFi or Ethernet.** Not determinable over Modbus. `user_inputs.transport`
  in a diagnosis is the only source.
- **Round-trip time** times the path from the reader, usually a VPN. It says
  nothing about the inverter and is not recorded.

## Port 516

Real Modbus behind TLS 1.2. The inverter answers there at unit 1 exactly as on 502: at
[bar12](installation-bar12.md) the same 34 of 39 polled blocks and the same 1070 dumped addresses, reads starting
anywhere, unlike a [wallbox](device-wallbox.md)'s own 516
([the comparison](../sources/bar12-tls-516-inverter-2026-12-18-summary.md)); a whole diagnosis inside TLS
ran at bar12 and at [gerd](installation-gerd.md) (P022), the battery at unit 2 and the wallbox at unit 3 included, and
[register 13017](register-13017.md) was written and restored there, the cable confirming it
([bar12](../sources/sh10rt-20-b001v000p023-3p-bar12-anon-812576-battery-sbr096-winet-wlan-3-summary.md), [gerd](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-4-summary.md)). It
exhausts under rapid reconnects the same way, and shares 502's limit of three connections at once
([the count](../sources/bar12-winet-connections-2026-12-19-summary.md)). The full capability test, its restart included, ran inside it
([the run](../sources/bar12-tls-516-capability-test-2026-12-19-summary.md)). The certificate is
Sungrow-signed (issuer `OT.SUNGROW`, CN `sun`, serial number 1, RSA-2048, valid
2024-10-24 to 2054-10-17) and byte-identical to the wallbox's at the same house,
SHA-256 `84505e46778f2611df26ed1ad8a4e872945f7eb33e050e617c96a73add005b5b`
([gerd's certificate](../sources/gerd-tls-certificate-2026-11-06-summary.md)), and the same
at another house ([bar12's](../sources/bar12-tls-certificate-2026-11-06-summary.md)): one
certificate built into the firmware, its private key on every unit, so this TLS
authenticates nothing and verifying it gains nothing.
Sungrow's *User Safety Operation Manual* (UEN-Ver11-202506, in
[where Sungrow's documents are](../queries/where-are-sungrows-documents.md)) agrees: 502 is
off by default and 516 on with TLS; the pre-configured certificates are valid
30 years and come with no promise of security, and an owner can import their own
under System > Certificate management. An owner who did that serves 516 with a
certificate of their own, which is one more reason not to verify it.
`sungrow_diagnosis.py` asks 516 for a wallbox at unit 248 and a Logger at unit 247, then reads the inverter there where 502
found none, or with `--port 516` (`probe_link.link_params`). **A WiNet-S2 can come with 502 off and only
516 on**: s-hamann's SH20T did, and the owner switched 502 on to run the diagnosis
([the diagnosis](../sources/sh20t-b000v000p071-3p-anonymous-anon-313924-battery-sbh100-winet-lan-summary.md)).
The integration reads an inverter there inside TLS where no wallbox and no plain port answered (`custom_components/sungrow_modbus/config_flow_search.py`,
`links.link_params`); that path has not run at a house yet.

## Its own settings

From the same manual ([summary](../sources/winet-s-s2-user-manual-ver12-summary.md)), none of it measured here:

- With WiFi and LAN both enabled it uses **LAN**; they cannot both be off.
- Holding the button over 30 s restores factory defaults, the login password included. Whether that also puts
  502 back to off, its default, the manual does not say.
- The iSolarCloud connection, cloud-to-device commands and the third-party cloud each have a switch under
  System > Communication settings, all on by default, from `WINET-SV200.001.00.P038` and
  `WINET-SV300.001.03.P025`. The manual says nothing about local Modbus there.
- Connecting the app over the module's own WiFi forces a firmware update before login when a package exists, so a
  visit with the app can change the firmware between two diagnoses.

## mDNS and its web page

At [gerd](installation-gerd.md) it answers mDNS with one service, `_http._tcp`, instance
`WiNet-WebServer`, on a host named `SUNGROW` and its serial. Its TXT record lists **every device
behind it with its serial**: the inverter (unit, device type code 4999, model), the battery
(unit through the dongle and over the cable, model) and the dongle itself
([the reading](../sources/gerd-mdns-2026-11-11-summary.md)). Anyone on the LAN can read them.
A multicast browse on a LAN heard the same layout at [peter-sm](installation-peter-sm.md), on
`WINET-SV200.001.00.P045`, from Home Assistant's own zeroconf
([twentieth reading](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-18-summary.md));
other firmware and what `ethinfo` says are
[open](../queries/does-a-winet-s-advertise-over-mdns.md).

Its web page is **HTTPS on port 443** under a self-signed Sungrow certificate; port 80, which
its own mDNS record names, refuses ([gerd](../sources/gerd-mdns-2026-11-11-summary.md); 443
also answers at [bar12](../sources/sh10rt-20-b001v000p020-3p-bar12-anon-812576-battery-sbr096-winet-lan-summary.md)).
The device page's *Visit* link opens `https://` and the entry's host
(`custom_components/sungrow_modbus/route.py`).

## The history registers

V1.1.16's inputs from 6196 hold PV, direct-consumption and export history:
daily, monthly and yearly yields. Inputs 6196-6198 answer on every cable reading in the corpus, on P020, P022, P023
and firmware the document did not report, and are refused on every dongle
reading, SH-RT, SH-T and SH-RS alike, for example
[gerd on the cable](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-summary.md)
against [gerd through the dongle](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-wallbox-winet-wlan-summary.md).
V1.1.16 says the same of the whole block, registers 6100-6826: "WiNet-S/S2
and Logger is not supported", "Applicable types: SH5.0-10.0RT". That is why
the YAML package dropped its monthly and yearly sensors: most of its users
read through a dongle. From 0.1.0a23 the diagnosis's dump reads the whole block
(`src/sungrow_modbus/dump.py`). Over the cable at
[peter-sm](../sources/sh10rt-v112-b001v000p023-3p-peter-sm-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md)
every address of it answered, and the monthly PV generation (6227-6238), direct consumption
(6417-6428) and export (6596-6607) hold values up to October and 0 for the months to come.

The same dump places the yearly registers, which V1.1.16 gives as twenty U32 slots "valid for
15 years" without naming the first year. For all three quantities the slot at 6272, 6451 and
6630 holds exactly the sum of that quantity's monthly values (PV 8410.4 kWh, direct
consumption 2350.6, export 3777.8), so each slot is U32 low word first at 0.1 kWh, the first
slot (6250, 6429, 6608) is 2015, and 2015-2029 are the fifteen; the five slots after 2029
read 0xFFFF. November and December read 0 while 2025 holds 8541.9 kWh of PV, so the monthly
registers hold the current calendar year only and are cleared at the new year. One house.

Through [ra1k-0](installation-ra1k-0.md)'s WiNet-S on P071 the monthly PV generation (6227) and
export (6596) blocks are refused, but the monthly direct consumption (6417) answers, **all 0**,
beside a daily direct consumption of 118.1 kWh: a dongle's zero, not the inverter's history
([the reading](../sources/sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-3-summary.md)).

The integration reads the block over the cable, a sensor for each month and for each year that holds something
([energy history](../concepts/energy-history.md)), gated on `Capability.ENERGY_HISTORY` (`src/sungrow_modbus/hybrid_inverter/capabilities.py`).

