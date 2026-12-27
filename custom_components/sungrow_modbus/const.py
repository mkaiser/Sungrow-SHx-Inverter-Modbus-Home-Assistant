"""Constants for the Sungrow Modbus integration."""

from datetime import timedelta

# The unit ids the config flow tries when looking for an inverter, in order.
# The reasoning is in the library, beside the list.
from sungrow_modbus.discovery import IDENTIFY_UNITS as IDENTIFY_UNITS

DOMAIN = "sungrow_modbus"

DEFAULT_NAME = "Sungrow SHx"
DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1

#: What a device address says about an inverter's role in a cluster.
#:
#: Only readable over a direct connection: a WiNet-S presents its inverter as
#: unit 1 whatever the inverter is configured as, measured on the same machine
#: read both ways. So an absent role means "not determinable here", never
#: "standalone".
ROLE_SLAVE = "slave"
ROLE_MASTER = "master"

CONF_UNIT_ID = "unit_id"

#: A Site entry's option: which inverters it adds up (`cluster.py`), and the
#: keys of its record. The section an inverter's options page asks in goes by
#: the same name. `master` is the one the grid meter is wired to, with or
#: without slaves; `independent` are hybrids behind that meter which are in no
#: cluster with it, such as a retrofitted one.
CONF_CLUSTER = "cluster"
CLUSTER_MASTER = "master"
CLUSTER_SLAVES = "slaves"
CLUSTER_INDEPENDENT = "independent"
CLUSTER_ASKED = "asked"
SECTION_CLUSTER = "cluster"

#: An inverter's option: the serials listed when its owner was asked about a
#: cluster and said that this one stands alone.
CONF_CLUSTER_ASKED = "cluster_asked"

#: The subnet a discovery sweep covers. Asked for, never assumed: every
#: address probed is an ARP entry and a SYN on somebody's network.
CONF_NETWORK = "network"

#: Which entity ids the integration's entities claim. The entities themselves
#: are identical either way — device-scoped naming, translation keys, device
#: and state classes — so this is only about which id, and therefore whose
#: recorder history and which dashboard cards, they attach to.
CONF_ENTITY_IDS = "entity_ids"

ENTITY_IDS_MIGRATE = "migrate"
"""Take over the ids modbus_sungrow.yaml used, so history carries on."""

ENTITY_IDS_MOVE = "move"
"""Create device-scoped ids, and bring the YAML package's history to them.

Kept as the entry's style, not only for its first setup: an entity that first
appears later, a battery that was asleep, brings its history along too.
"""

ENTITY_IDS_NEW = "new"
"""Create device-scoped ids, leaving the YAML package's history where it is."""

#: Poll interval per tier, in seconds, as `{tier name: seconds}`. Absent
#: means the defaults, which are the YAML package's own tiers — 5, 10, 60 and
#: 600 — so an existing user sees the freshness they are used to.
CONF_INTERVALS = "intervals"

#: A tier set to this is not polled at all, and its entities are not created.
#: Worth having: a Sungrow accepts very few Modbus connections, and the
#: cheapest way to stop competing for one is to stop asking for data nobody
#: looks at.
INTERVAL_NEVER = 0

#: The lowest interval offered. The specification warns that writable
#: registers must not be polled frequently through a WiNet-S, WiNet-S2 or
#: Logger1000, and 5 seconds is already the YAML's fastest tier -- fast enough
#: that going lower buys nothing and costs a connection the inverter has few
#: of.
INTERVAL_MINIMUM = 5

#: An option, not entry data: whether diagnostics include a raw register dump.
#: Off by default because producing it is a second full read of the register
#: map on top of the ordinary polling, which through a WiNet-S is slow enough
#: to disturb it.
CONF_REGISTER_DUMP = "register_dump"

#: An option: the wallbox's own LAN address, when it is reached there rather
#: than through a WiNet-S. Empty or absent: the endpoint is probed for one at
#: unit 3. Set: only that address is asked, so a dongle cannot find the same
#: wallbox a second time.
#:
#: Measured on an AC22E-01: the wallbox serves Modbus TCP inside TLS on its
#: own address, with no port 502, and answers only as unit 248. So the port
#: and the unit are constants, not options -- they are the only values
#: anybody has measured. The certificate is Sungrow-signed and identical
#: across devices, so there is nothing to verify it against.
WALLBOX_TLS_PORT = 516
WALLBOX_TLS_UNIT = 248

#: Maximum battery charge power in watts, when the integration cannot work it
#: out. A Sungrow pack is identified from the capacity it reports and looked
#: up in `sungrow_modbus.battery`; a third-party pack that reports a BMS
#: current gets a suggestion from it; anything else has to be told.
CONF_BATTERY_MAX_POWER = "battery_max_power"

#: The owner's battery capacity in kWh, for a pack whose capacity the inverter
#: does not report, or to use its usable capacity. Absent means no override.
#: It feeds the three battery charge sensors only (`Derived.capacity_override_kwh`).
CONF_BATTERY_CAPACITY = "battery_capacity"

#: Register 5639's capacity, shown read-only beside the override. A form field
#: and **never an option**: the form sends it back, and a stored copy would
#: freeze a reading that changes when a pack gains a module.
CONF_BATTERY_CAPACITY_REPORTED = "battery_capacity_reported"

#: Who may perform the operations that are not entities, as
#: `{operation: audience}`. An option rather than entry data, and per entry
#: because one entry is one endpoint and one household may run more than one.
#:
#: Only operations the integration authorizes **itself** can appear here.
#: Entity control is not one of them: Home Assistant checks
#: `POLICY_CONTROL` centrally, before the integration is reached, and gates it
#: by user group -- so a normal user can already change every setting this
#: integration exposes, and a read-only user none of them. Start and stop are
#: different only because they are actions rather than entities, and an action
#: is authorized by whoever registered it.
CONF_PERMISSIONS = "permissions"

#: Administrators only, which is what Home Assistant's own
#: `async_register_admin_service` enforces.
AUDIENCE_ADMINS = "admins"

#: Anyone who may control this device's entities -- so a normal household
#: login, but **not** a read-only one. Checked with
#: `access_all_entities(POLICY_CONTROL)`, the same permission that decides
#: whether they could change the state-of-charge limits.
AUDIENCE_USERS = "users"

#: Stopping the inverter. Admins only unless the owner decides otherwise:
#: there is no way back from a stopped inverter except another call, and the
#: house is on the grid until somebody makes it.
PERMISSION_START_STOP = "start_stop"

#: Running the capability test, which writes to every control and puts it back.
#:
#: Admins only by default, for a reason the diagnosis button does not share: this
#: one commands a charge, limits an export and moves the state-of-charge
#: limits. It restores all of it and re-reads to prove it did, but for the
#: minute it is running the house is doing what the test says rather than what
#: its owner set.
PERMISSION_CAPABILITY_TEST = "capability_test"

#: The safe end of every choice. Changing one is a deliberate act by an
#: administrator, and an absent key reads as the default rather than as
#: permission.
DEFAULT_PERMISSIONS: dict[str, str] = {
    PERMISSION_START_STOP: AUDIENCE_ADMINS,
    PERMISSION_CAPABILITY_TEST: AUDIENCE_ADMINS,
}

#: Whether each capability test permission below is granted until its owner says no.
#:
#: Opt-out: pressing **Diagnosis: start** in an extended mode is the leave, and a
#: run that skips its restart, export limit and PV cut leaves the checks only
#: hardware can answer unanswered. Each switch is in the options' capability
#: test section, with its consequences spelled out there; one switched off is
#: stored and stays off.
CAPABILITY_TEST_PERMISSION_DEFAULT = True

#: Let the capability test stop and start the inverter, and time how long it takes.
#:
#: Takes the house off its own generation for as long as the inverter takes to
#: boot -- 3 to 4 minutes on the models measured so far.
CONF_CAPABILITY_TEST_RESTART = "capability_test_restart"

#: Let the capability test switch feed-in limitation on for the duration.
#:
#: The one setting whose failed restore leaves the house generating less than
#: it could; where it is already on, the test uses it and this changes nothing.
CONF_CAPABILITY_TEST_EXPORT = "capability_test_export_limit"

#: Let the capability test cut PV generation for about a minute (register 31211).
#:
#: The one check that takes generation away on purpose. It is also the only
#: evidence that writing 31211 does what it should, which
#: is what the `Cut PV generation` switch waits for on each firmware.
CONF_CAPABILITY_TEST_PV_CUT = "capability_test_pv_cut"

#: Let the capability test write a forced-charging window around now (#785).
#:
#: The battery charges a few percent, from the grid if there is no sun.
CONF_CAPABILITY_TEST_CHARGE_WINDOW = "capability_test_charge_window"

#: Let the capability test move the discharge windows away from now (#785).
#:
#: Registers outside Sungrow's document: a run with this on is the watched
#: write the integration needs before it offers them as controls.
CONF_CAPABILITY_TEST_DISCHARGE_WINDOW = "capability_test_discharge_window"

#: Let the capability test cap grid import through register 32998 (#546).
#:
#: A forced charge for about two minutes, from the grid if there is no sun.
#: The register is outside Sungrow's document: a run with this on is the
#: watched write the integration needs before it offers it as a control.
CONF_CAPABILITY_TEST_IMPORT_LIMIT = "capability_test_import_limit"

#: Let the capability test charge under External EMS until the heartbeat,
#: register 13080, ends the charge (#808).
#:
#: A forced charge for under a minute, from the grid if there is no sun. A run
#: with this on is the watched write a firmware needs before the integration
#: offers the heartbeat as a control there.
CONF_CAPABILITY_TEST_EMS_HEARTBEAT = "capability_test_ems_heartbeat"

#: The capability test's permissions above, in the order the options page
#: shows them.
CAPABILITY_TEST_OPTIONS = (
    CONF_CAPABILITY_TEST_RESTART,
    CONF_CAPABILITY_TEST_EXPORT,
    CONF_CAPABILITY_TEST_PV_CUT,
    CONF_CAPABILITY_TEST_CHARGE_WINDOW,
    CONF_CAPABILITY_TEST_DISCHARGE_WINDOW,
    CONF_CAPABILITY_TEST_IMPORT_LIMIT,
    CONF_CAPABILITY_TEST_EMS_HEARTBEAT,
)

#: Let the capability test write to the wallbox (21203, 21204 and 21212, never
#: the enable at 21211) and put each setting back. **Off until switched on**,
#: unlike every permission above: a wallbox is the one device whose test
#: interrupts a car mid-charge, and only a measured owner has agreed to that.
CONF_CAPABILITY_TEST_WALLBOX = "capability_test_wallbox"
DEFAULT_CAPABILITY_TEST_WALLBOX = False

#: Let an SG's capability test switch its power limitation on and write a
#: setting, then put both back (holding 5007 and 5008, SG protocol V1.1.58).
#: On until switched off, as the hybrid's permissions are: a limit held for a
#: minute costs a minute's surplus at most.
CONF_CAPABILITY_TEST_SG_LIMITATION = "capability_test_sg_limitation"
DEFAULT_CAPABILITY_TEST_SG_LIMITATION = True

#: Let an SG's capability test stop the inverter and start it again (holding
#: 5006). **Off until switched on**: it costs generation for minutes, and no
#: SG has been seen to come back from it yet.
CONF_CAPABILITY_TEST_SG_START_STOP = "capability_test_sg_start_stop"
DEFAULT_CAPABILITY_TEST_SG_START_STOP = False

#: Let an iHomeManager's capability test switch its feed-in and active power
#: limitations on at 100 %, read them back and put them back (holding 8028,
#: 8031, 8051, 8052, V1.0.2). On until switched off: at 100 % neither limits
#: anything, and neither is written where it is on already.
CONF_CAPABILITY_TEST_IHM_READBACK = "capability_test_ihm_readback"
DEFAULT_CAPABILITY_TEST_IHM_READBACK = True

#: Let an iHomeManager's capability test cap export at about half for half a
#: minute while the house exports (8028, 8031), and watch it follow; with the
#: forced charge's permission too, also with the battery held for it. On until
#: switched off, as the SG's limitation is: it costs half a minute's export.
CONF_CAPABILITY_TEST_IHM_FEED_IN = "capability_test_ihm_feed_in"
DEFAULT_CAPABILITY_TEST_IHM_FEED_IN = True

#: Let an iHomeManager's capability test force the battery to charge and to
#: discharge for a minute each (8024-8026), and watch it follow; with the cap's
#: permission too, hold the battery (paused, or discharging) for the cap where
#: the house does not export. On until switched off: it takes over the house's
#: energy management for a few minutes, and puts the mode back first.
CONF_CAPABILITY_TEST_IHM_FORCED = "capability_test_ihm_forced"
DEFAULT_CAPABILITY_TEST_IHM_FORCED = True

#: Let an iHomeManager's capability test set the charger's mode (8048) to the
#: other documented one, read it back and put it back, while no car is plugged
#: in. Off until switched on: it is a car's charge (T-260 (Charger mode through
#: iHomeManager)).
CONF_CAPABILITY_TEST_IHM_CHARGER = "capability_test_ihm_charger"
DEFAULT_CAPABILITY_TEST_IHM_CHARGER = False

#: An iHomeManager's permissions, in the order its options page shows them.
IHM_CAPABILITY_TEST_OPTIONS: tuple[tuple[str, bool], ...] = (
    (CONF_CAPABILITY_TEST_IHM_READBACK, DEFAULT_CAPABILITY_TEST_IHM_READBACK),
    (CONF_CAPABILITY_TEST_IHM_FEED_IN, DEFAULT_CAPABILITY_TEST_IHM_FEED_IN),
    (CONF_CAPABILITY_TEST_IHM_FORCED, DEFAULT_CAPABILITY_TEST_IHM_FORCED),
    (CONF_CAPABILITY_TEST_IHM_CHARGER, DEFAULT_CAPABILITY_TEST_IHM_CHARGER),
)

#: An SG's permissions, in the order the options page shows them.
SG_CAPABILITY_TEST_OPTIONS: tuple[tuple[str, bool], ...] = (
    (CONF_CAPABILITY_TEST_SG_LIMITATION, DEFAULT_CAPABILITY_TEST_SG_LIMITATION),
    (CONF_CAPABILITY_TEST_SG_START_STOP, DEFAULT_CAPABILITY_TEST_SG_START_STOP),
)

#: The highest current the wallbox test may offer, in amperes. Never above the
#: wallbox's own rating. Left unset it is `DEFAULT_WALLBOX_MAX_AMPS`, and the
#: checks that go beyond that (above the rating, the fallback) wait until the
#: owner has set it.
CONF_WALLBOX_MAX_AMPS = "wallbox_max_amps"
DEFAULT_WALLBOX_MAX_AMPS = 10.0

#: The owner's word that no inverter manages this wallbox, which is what lets
#: the test write the wallbox's **own** registers rather than an inverter's EV
#: charger block. **Off until switched on, and never inferred**: an inverter
#: under whose management a wallbox charges rewrites 21203 within seconds, so a
#: wrong yes writes registers that are overwritten and measures nothing. The
#: integration's own reading of who drives it is shown on the device page, as
#: *Diagnosis: test summary*'s `management` attribute
#: (`sungrow_modbus.wallbox.management`), and is a hint for this answer rather
#: than a substitute for it.
CONF_WALLBOX_STANDALONE = "wallbox_standalone"
DEFAULT_WALLBOX_STANDALONE = False

#: The inverter entry that manages a wallbox entry, by the inverter's serial
#: (its `unique_id`): the owner's answer, asked in the wallbox's **Configure**.
#: Behind a WiNet-S the inverter entry finds the wallbox on its own bus and
#: needs no answer; an inverter entry on the LAN cable never sees the wallbox,
#: and this is the only way it learns it manages one. Absent, nobody is named.
CONF_WALLBOX_MANAGED_BY = "wallbox_managed_by"

#: Which slot of a multi-inverter YAML install this entry's device was.
#:
#: `""` for a single-inverter package, `"_inv_2"` for the second inverter of a
#: multi-inverter one, `"_2"` for the one the package's 2025 version had.
#: Entry **data** rather than an option: it is a fact about which history
#: belongs to this device, settled once when the entry was made and never a
#: preference to revise. Changing it later would point an entry at another
#: inverter's years of readings.
#:
#: Written at setup because that is the only moment it can be: working it out
#: means reading the YAML package's own serial sensors, and the migration tells
#: people to remove the package afterwards. A diagnostics entry stores none,
#: because its setup never asks the id question; promotion and the options
#: page's id switch then ask the YAML package, and fall back to `""`.
CONF_LEGACY_SLOT = "legacy_slot"

#: How this inverter's firmware writes register 13074: 10 if it multiplies a
#: written word by ten, 1 if it stores it as handed. Measured, not assumed --
#: three houses multiply and fwitten's pair does not, and no register tells
#: them apart -- by `sungrow_modbus.hybrid_inverter.export_scale` on the
#: first write to the export limit, and kept here so the probe runs once per inverter.
#:
#: Entry **data**, because it is a fact about the firmware on the far end of
#: this endpoint and not a preference. Absent until the probe has answered;
#: a probe that cannot answer writes at ten, the common case, and stores
#: nothing, so the next write asks again.
CONF_EXPORT_WRITE_SCALE = "export_write_scale"

#: The firmware `CONF_EXPORT_WRITE_SCALE` was measured on: both strings, 2582
#: and 13250, as the list `[firmware, inverter_firmware]` (the device's
#: `firmware_strings`). A change in either discards the factor and measures
#: again, because a firmware update is exactly what changed this register's
#: behaviour for the YAML package's users (#763: "Firmware update changed the
#: behaviour of Export Power Limit"), and the two strings move independently --
#: the times-ten behaviour follows the B001 strings in 13250. A factor stored
#: without them is measured again too. Kept beside the factor, in `data`, for
#: its reasons.
CONF_EXPORT_WRITE_SCALE_FIRMWARE = "export_write_scale_firmware"

#: The publishable record of the write that measured `CONF_EXPORT_WRITE_SCALE`:
#: `export_scale.document` plus the day it was asked. The factor alone is what
#: writing needs; a diagnosis document carries this, as the terminal's
#: `--export-scale --merge-into` does, so a reading from Home Assistant says
#: how its firmware writes 13074 and shows the one write behind the answer.
#: Stored and discarded together with the factor.
CONF_EXPORT_WRITE_SCALE_PROBE = "export_write_scale_probe"

#: Entities reporting generation the Sungrow cannot see, as a list of ids.
#:
#: An option rather than entry data: it is a statement about the house, not
#: about the endpoint, and an owner who installs a second inverter later must
#: be able to say so without deleting the entry.
CONF_EXTERNAL_SOURCES = "external_sources"

#: What the meter's channel 2 measures, as the owner says: nothing over
#: Modbus does. 13200 is "meter channel 2" in the protocol document, an
#: EnergyBridge's "channel 2" in its point table, and the clamp can be on a
#: generator or on a load. Asked only where it carries power
#: (`CHANNEL_2_NOISE`). A generator there is added to the corrections, as
#: `external_sources` are, as -channel 2: the clamp reads it negative while it
#: produces (#786, an AC-coupled SolaX). A load needs nothing: the house load
#: already holds it.
CONF_METER_CHANNEL_2 = "meter_channel_2"
CHANNEL_2_NOT_SET = "not_set"
CHANNEL_2_GENERATOR = "generator"
CHANNEL_2_LOAD = "load"
CHANNEL_2_CHOICES = (CHANNEL_2_NOT_SET, CHANNEL_2_GENERATOR, CHANNEL_2_LOAD)
#: On a Site only: the clamp is on one of the inverters the Site reads itself,
#: so channel 2 must not be added on top of that inverter's own output.
CHANNEL_2_MEMBER = "member"
SITE_CHANNEL_2_CHOICES = (
    CHANNEL_2_NOT_SET,
    CHANNEL_2_MEMBER,
    CHANNEL_2_GENERATOR,
    CHANNEL_2_LOAD,
)
#: Watts a channel with nothing on it reads as noise: -1 W at an SH6.0RS's.
CHANNEL_2_NOISE = 20

#: The tick that puts another inverter's correction on a Site, for a house with
#: one hybrid. Never stored: the Site is the answer.
CONF_MAKE_SITE = "make_site"

#: A Site's inverters that it does not read itself: a list of records, one per
#: inverter, with the fields below.
CONF_OTHERS = "other_inverters"
OTHER_NAME = "name"
OTHER_POWER = "power"
OTHER_DAILY_ENERGY = "daily_energy"
OTHER_TOTAL_ENERGY = "total_energy"

#: The testimony a diagnosis needs and no register can answer.
#:
#: All optional, and all default to empty. **Empty means the question was not
#: put**, which the document format has always kept distinct from an answer of
#: "unknown" -- so leaving these alone produces an honest document rather than
#: an incomplete one.
CONF_REPORTER = "reporter"
CONF_DIAGNOSIS_COMMENT = "diagnosis_comment"
CONF_DIAGNOSIS_BATTERY = "diagnosis_battery"
CONF_DIAGNOSIS_TRANSPORT = "diagnosis_transport"
CONF_DIAGNOSIS_PROXY = "diagnosis_proxy"

#: What the owner says about anything *else* polling this inverter.
#:
#: The integration knows about itself and says so without being asked. What it
#: cannot know is another Home Assistant, the YAML package, evcc or a logger
#: on the same machine -- and that is exactly what decides whether a dropped
#: block is a register fault or two clients competing for one of the very few
#: sessions a Sungrow grants.
CONF_DIAGNOSIS_POLLERS = "diagnosis_pollers"

#: Whether a **non-Sungrow** inverter shares the installation, and what it is.
#:
#: Two fields because the second is only asked after a yes: a text box that
#: sits there empty for everybody with one inverter is a worse dialog than a
#: question that is not put.
#:
#: This one is not politeness. A Sungrow does not measure house load, it
#: computes it -- its own output plus what the grid meter reports coming in --
#: so a second inverter feeding the same meter makes `load_power` low by
#: exactly that inverter's output. Continuously, while every register answers
#: normally and every block reads clean. From a maintainer's end that is
#: indistinguishable from a decoding fault, and no register can settle it,
#: because the inverter cannot see the thing that is confusing it.
#:
#: `external.py` already corrects for this from entities another integration
#: owns, which makes the answer useful twice: it explains a document, and it
#: says who should be told that the correction exists.
CONF_DIAGNOSIS_OTHER_INVERTER = "diagnosis_other_inverter"
CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL = "diagnosis_other_inverter_detail"

#: Whether the last two octets of the address may be published.
#:
#: **On by default, and still asked.** The third octet is what separates one
#: contributor's network from another's and never leaves the machine at all;
#: what this covers is the last two, which is what lets somebody sending four
#: similar-looking documents tell which box each came from. The box is on the
#: screen and can be cleared before submitting, which is what makes it
#: permission rather than an assumption -- a document from somebody who
#: cleared it reads `xxx.xxx` and is complete rather than damaged.
CONF_PUBLISH_ADDRESS = "publish_address"

#: The units behind this endpoint that did not answer (`silent_units.py`), kept in
#: the entry's data so that the next setup does not ask them again.
CONF_SILENT_UNITS = "silent_units"

#: The trackers this inverter has shown carrying a string (`seen_trackers.py`),
#: kept in the entry's data so that a setup after dark still makes them.
CONF_SEEN_TRACKERS = "seen_trackers"

#: Whether a diagnosis also sweeps the raw address bands (`dump.DUMP_BANDS`).
#:
#: On by default, and the only answer in this section that is not testimony:
#: it changes what the diagnosis *does* rather than describing what the owner
#: knows. So the diagnostics setup step does not ask it -- nobody has chosen a
#: run at that point -- and only the options page's diagnosis section does.
#:
#: Not free, which is why it stays a question. The dump reads every address
#: in those bands, most of which nothing maps, and on a Sungrow an address with no
#: register behind it goes quiet rather than refusing -- so every empty one
#: costs a whole timeout. A measured SH10RT takes about five minutes.
#:
#: Deliberately **not** read by the diagnostics download, which builds the
#: same document: that download is a button somebody waits on, and five
#: minutes of reading behind it would look like a hang. `CONF_REGISTER_DUMP`
#: is the separate, much cheaper switch for that file -- it re-reads the
#: addresses this library already maps, and discovers nothing new by design.
CONF_DIAGNOSIS_DUMP = "diagnosis_register_dump"

#: On unless the user turned it off. One value for the form and for every
#: reader of the option, so the form cannot show it ticked while a diagnosis
#: reading an entry whose options were never saved runs without it.
DEFAULT_DIAGNOSIS_DUMP = True

#: What an entry is for, chosen at setup and changeable afterwards.
#:
#: Which kind of inverter the entry's endpoint is, decided by its type code at
#: input 5000 when the flow identified it (`sungrow_modbus.inverter_kind`).
#: Absent means a hybrid: every entry made before string inverters existed is
#: one, so absence needs no migration.
CONF_KIND = "kind"

KIND_STRING_INVERTER = "string_inverter"
"""An SG: its own map, read only, no battery, no YAML package ids."""

KIND_IHOMEMANAGER = "ihomemanager"
"""An iHomeManager at unit 247: its readings, read only, and its diagnosis."""

KIND_LOGGER = "logger"
"""A Sungrow Logger at unit 247: a diagnosis and nothing measured."""

KIND_MICRO_INVERTER = "micro_inverter"
"""A Sungrow microinverter (S450S-S1600S): a diagnosis, its map unpublished."""

KIND_SITE = "site"
"""A master and its slaves added up (`site.py`): no device and no connection
of its own, only the other entries' readings."""

#: Every kind whose entry is only a diagnosis, found at unit 247.
UNIT_247_KINDS = (KIND_IHOMEMANAGER, KIND_LOGGER)

#: Every kind whose entry is only a diagnosis, its own device and nothing else:
#: what a Logger is at unit 247, a microinverter is at unit 1.
DIAGNOSIS_ONLY_KINDS = (*UNIT_247_KINDS, KIND_MICRO_INVERTER)

#: Entry data: the endpoint speaks Modbus inside TLS (port 516: a Logger, or
#: an inverter behind a WiNet-S with 502 off).
CONF_TLS = "tls"

#: Entry data: the owner typed this wallbox's address. A wallbox on LAN and
#: WLAN announces two, so an entry whose address was chosen by hand is never
#: moved to the other (`wallbox_address`).
CONF_HOST_TYPED = "host_typed"

#: Plain ports an iHomeManager or a Logger may serve unit 247 on: 502-504 by
#: Sungrow's iHomeManager document, 505 by a Logger1000A measured through.
UNIT_247_PORTS: tuple[int, ...] = (502, 503, 504, 505)

KIND_WALLBOX = "wallbox"
"""A wallbox at its own address (TLS, port 516, unit 248), with no inverter
beside it: read only, identified by its own serial."""

#: Which kind of entry this is.
#:
#: Every setup the config flow runs now makes a `MODE_DEVICES` entry: the
#: ordinary integration, with entities, the diagnosis and the capability test
#: on one device page. `MODE_DIAGNOSTICS` is no longer offered, and is kept
#: because entries made while it was are still out there and still load.
CONF_MODE = "mode"

MODE_DEVICES = "devices"
"""The ordinary integration: entities, migration, the diagnosis, the whole thing."""

MODE_DIAGNOSTICS = "diagnostics"
"""Connect, identify, poll, and create only the diagnosis's entities.

Three buttons, a switch and four sensors, which give the entry a device page; no
readings, no controls, no migration.

**Not offered any more.** The preview's opening dialog asked whether an entry
was for the inverter or for a reading, and that question is gone: a devices
entry carries the diagnosis too, so there is nothing the lighter entry does
that the ordinary one cannot. What is left here serves the entries that were
made while it was offered, which load, poll and promote exactly as before --
`add_devices` on the options page is the way across.

Still opens a Modbus connection -- so it still spends one of the very few
sessions a Sungrow grants, which is cheaper than a full entry and not free.
"""

#: Where a contributed reading goes: the one pinned diagnosis issue, so every
#: diagnosis is a comment in one place rather than an issue of its own.
DIAGNOSIS_ISSUE_URL = (
    "https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786"
)

#: Where every page of `doc/` that the integration links to is read; the
#: dashboard's `DOCS` (`frontend/shared.js`) names the same place.
DOCS_URL = (
    "https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant"
    "/blob/main/doc/"
)

#: The skills an AI assistant follows for a user (`skills/`), read raw so an
#: assistant gets the instructions rather than GitHub's page around them.
SKILLS_URL = (
    "https://raw.githubusercontent.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant"
    "/main/skills/"
)
MIGRATION_SKILL_URL = f"{SKILLS_URL}sungrow-migration/SKILL.md"
INFLUX_SKILL_URL = f"{SKILLS_URL}sungrow-influx-migration/SKILL.md"

#: The integration's own dashboard, linked from the same dialog.
DASHBOARD_GUIDE_URL = f"{DOCS_URL}dashboard.md"

#: Which sensors to pick in the Energy dashboard, linked from the success
#: dialog of the ordinary setup.
ENERGY_DASHBOARD_GUIDE_URL = f"{DOCS_URL}energy_dashboard.md"

#: How long a signed diagnosis download link stays valid. Long enough to
#: notice the notification and press it, short enough that a copied URL in
#: a chat window is not a standing grant. A fresh link comes with every
#: diagnosis.
#:
#: Here rather than in `download.py` because two modules need it and only
#: one of them can afford to import the HTTP stack: `diagnosis.py` names the
#: time in its notification and schedules the rewrite for when it passes,
#: and a link whose text and timer disagreed would be worse than either.
LINK_VALID = timedelta(hours=1)

#: The sections of the options page, which are also the keys its submitted
#: data arrives under -- `data_entry_flow.section` nests each group rather
#: than flattening it.
#:
#: Named for what a person is looking for rather than for the code behind
#: them: somebody opens this page to change how often it polls, to correct a
#: load reading, or to help the project, and those are the words.
SECTION_POLLING = "polling"
SECTION_PERMISSIONS = "permissions"
SECTION_EXTERNAL = "external"
SECTION_ADVANCED = "advanced"
SECTION_DIAGNOSIS = "diagnosis"

#: The two consents part B needs, on their own so their description can say
#: what they cost. Collapsed by default, like every section whose settings most
#: people never touch.
SECTION_CAPABILITY_TEST = "capability_test"

#: The one checkbox outside every section: a diagnostics-only entry offering
#: to become an ordinary one. Not a section, because ticking it leads to a
#: question rather than saving a value.
CONF_ADD_DEVICES = "add_devices"

#: The ports a network search tries, so nobody has to know them.
#:
#: 502 is Modbus TCP: an inverter's own LAN port and a WiNet-S dongle both
#: answer there. 503 is where a Logger1000 puts it, and where an iHomeManager
#: lands when something already holds 502 -- Sungrow's setting is "Modbus TCP
#: on the iHM" rather than a port.
#:
#: 516 is not among them. A WiNet-S serves the same Modbus over TLS there,
#: which offers nothing 502 does not where 502 is on; a wallbox serves it on
#: its own address, and the search offers that as a wallbox entry of its own
#: (`KIND_WALLBOX`). Only an address where no wallbox answered on 516 and
#: no inverter on these is asked for one there, inside TLS: a WiNet-S may
#: come with 502 off (`config_flow_search`, T-189 (Inverter over TLS 516)).
#:
#: Not a question in the form: somebody whose next question would be "which
#: number?" is better served by trying the two that are known.
SCAN_PORTS: tuple[int, ...] = (502, 503)


#: What *Diagnosis: start* runs, chosen in the *Diagnosis: mode* select.
#: Read-only reads; extended adds one capability test, which writes and puts
#: everything back; auto repeat gives the leave for capability tests that
#: start on their own until Stop or a restart (`continuous.py`).
DIAGNOSIS_MODE_READ_ONLY = "read_only"
DIAGNOSIS_MODE_EXTENDED = "extended"
DIAGNOSIS_MODE_AUTO_REPEAT = "extended_auto_repeat"
DIAGNOSIS_MODES: tuple[str, ...] = (
    DIAGNOSIS_MODE_READ_ONLY,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_AUTO_REPEAT,
)
