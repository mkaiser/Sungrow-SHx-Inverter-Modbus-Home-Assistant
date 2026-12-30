# The integration's options

Everything **Settings → Devices & services → Sungrow Modbus →
Configure** offers, with its default. The dialog explains each option in
more detail; this page is where to find one before opening it. On an
inverter's entry Polling and *Contribute a capability diagnosis* start open
and the rest collapsed, except *Inverters that belong together*, which is
open until it has been answered; a wallbox's and an iHomeManager's open both
their sections. A section you do not open stays as it is.

The host and unit id are not here: changing them means a different device,
which is **Reconfigure** on the same page. A Logger's entry and a
microinverter's have no options at all; an iHomeManager's ([below](#an-ihomemanagers-entry)) and a wallbox's own
entry ([below](#a-wallboxs-own-entry)) have their own short lists.

## At the top

| Option | Default | What it does |
| --- | --- | --- |
| *Add this endpoint's devices now* | off | Only on an entry set up for the diagnosis. Upgrades it to a full one with entities, after asking whether to take over the YAML package's entity ids |
| *Entity IDs* | as chosen at setup | Moves the entities between the YAML package's ids and device-scoped ids, history and statistics included. The next page lists what moves before anything does. Not on a string inverter's entry: the YAML package never read one. See [integration_migration.md](integration_migration.md) |

## Polling

| Option | Default | What it does |
| --- | --- | --- |
| *Realtime group* | 5 s | Seconds between reads of each register group, 0 for never. Nothing between 1 and 4 s is offered: an inverter grants few connections, and 5 s is the YAML package's fastest |
| *Fast group* | 10 s | |
| *Medium group* | 60 s | |
| *Slowest group* | 600 s | |

The page says what each group reads on your device: a string inverter's groups
hold its own registers.

## Permissions

| Option | Default | What it does |
| --- | --- | --- |
| *Start and stop the inverter* | administrators | Who may call the start and stop actions |
| *Run the capability test* | administrators | Who may start an extended test with **Diagnosis: start** |

## Inverters that belong together

Where two or more hybrid inverters are set up and this one is on no *Site*
yet. Setup asks the same ([step by step](master_slave.md)).

| Option | Default | What it does |
| --- | --- | --- |
| *Inverter with the grid meter (master)* | what was measured, or none | The one the grid meter is wired to, with slaves or without |
| *Slaves* | what was measured, or none | Every inverter joined to this master by Sungrow's own communication cable |
| *Other Sungrow hybrids on their own* | none | Every other hybrid behind the same grid meter, without that cable: one [added later](master_slave.md#example-a-second-hybrid-added-later), say. An inverter in no field stands alone |

A *Site* then appears beside the inverters and adds them up: PV, house load and
consumption ([what each sensor is](energy_dashboard.md#a-site)).
From then on the fields are under **Configure** of the *Site*, and this
section is gone from its inverters. Deleting the *Site* ends it. The *Site* has
two more:

| Option | Default | What it does |
| --- | --- | --- |
| *Other inverters in this house* | none | A list of inverters of another make and SGs, each with a name and its sensors ([step by step](master_slave.md#another-make-or-an-sg)) |
| *What is on the meter's channel 2?* | Not set | As below, and *An inverter picked above*: the clamp is on an inverter the *Site* counts already, so it adds nothing ([which to choose](master_slave.md#the-meters-channel-2)) |

## Another inverter on the same supply

With a *Site* this is there instead, with energy sensors too:
[another make, or an SG](master_slave.md#another-make-or-an-sg). A second Sungrow hybrid
that is set up here is not named here but under
[Inverters that belong together](#inverters-that-belong-together).

| Option | Default | What it does |
| --- | --- | --- |
| *Power sensors for the other generation* | none | Power sensors of another inverter behind the same grid meter: another make's, or an SG's. The Sungrow cannot see it, so its house load reads low by what that inverter makes; these correct it. Empty switches the correction off |
| *What is on the meter's channel 2?* | Not set | Asked only where your meter's second channel measures power, as a dual-channel meter or an EnergyBridge can. *Another inverter*: an array whose output runs through that clamp, such as an AC-coupled one; the inverter reads it but leaves it out of the house load, so it is added to the corrected sensors like a power sensor above, with no integration for it needed. *A load in the house*: nothing to correct |
| *Show the whole house on a Site* | off | Adds a *Site* with the PV, house load and consumption of the whole house, in kWh too. What is named above moves to it, and so do the two corrected sensors, with their ids and history. Deleting the *Site* brings them back |

The first two make two sensors, *Load power (corrected)* and *Total site PV power*; the
dashboard's power flow takes them where they exist.

## Battery

| Option | Default | What it does |
| --- | --- | --- |
| *Maximum battery charge power (W)* | 0, worked out | 0 takes a Sungrow pack's limit from its datasheet, or another pack's from its BMS: the charge current for charging, the discharge current for discharging. A value overrides both, in both directions |
| *Capacity the inverter reports (kWh)* | read when the page opens | Shown for comparison, never saved. Empty where the inverter reports none, as some third-party packs do |
| *Battery capacity override (kWh)* | empty, the reported capacity | Your battery's usable capacity, for a pack that reports none or a datasheet figure you prefer. Used for the three battery charge sensors only: it never changes how a Sungrow pack is recognised or how much power you may set |

*Battery max charge power*, *Battery max discharge power* and *Forced power* go up to the
lower of two limits: the inverter's battery rating, and the pack's. A Sungrow pack's is its
datasheet current times the low end of its voltage range, so an SBR160 stops at 8100 W under
an SH10RT, whose battery rating is 10600 W: the pack's BMS holds its current to that limit
anyway. If you know your pack takes more, set *Maximum battery charge power (W)*.

## Contribute a capability diagnosis

Answers no register can give, written into the diagnosis document. An empty
field records that it was not answered. A read-only diagnosis needs none of
them; an extended test waits until *How this inverter is connected*, *Is a
Modbus proxy in the path?* and *Is there another inverter here that is not a
Sungrow?* are answered, because what it finds can only be read against the
house it ran in. The diagnosis itself is **Diagnosis: start** on the device
page, in mode *Read-only*.

| Option | Default | What it does |
| --- | --- | --- |
| *Your name or handle* | empty, published as `anonymous` | Credited in the document |
| *How this inverter is connected* | empty | Cable, WiNet-S on Ethernet or WiFi, a Logger, or not sure. A WiNet-S answers the same either way, so only you know |
| *Is a Modbus proxy in the path?* | empty | A proxy changes what a dropped register means |
| *Anything else polling this inverter?* | empty | Another Home Assistant, the YAML package, evcc, a logger |
| *Is there another inverter here that is not a Sungrow?* | empty | A yes asks for *The other inverter* on the next page, once: its make and size, which go into the document, so no serial, address or name |
| *Battery make and model* | empty | No register reports it |
| *Anything else worth knowing* | empty | |
| *Also sweep the raw register bands (about five minutes)* | on | Also reads 2197 addresses across eighteen bands, including undocumented ones: about five minutes on a cable, longer through a WiNet-S. Off reads only the known registers, in seconds |
| *Include a raw register dump in diagnostics* | off | Not the sweep above: adds every mapped register's raw value to **Download diagnostics**. A second full read, slow through a WiNet-S |

## What the capability test may do

An extended test (**Diagnosis: start** in an extended mode) writes each
setting, reads it back against Sungrow's specification, and puts your value
back. Pressing Start is your consent; the eight switches below are the parts that go further, and
**each is on until you switch it off, except the last**, the inverter's clock. Switch off what you do not want
*before* pressing the button; what you switch off stays off. With all of them
off, the test still forces the battery and checks every setting's scale. A wallbox at its own address has its own test, in the options of its own entry (below); one this inverter reads behind its WiNet-S is tested here, by the last two rows.
The same switches are under *Allowed tests* on the dashboard's Diagnosis tab,
which is usually the easier place to find them. *Experimental* marks a test watched on very
few devices so far.

<img src="images/HA-settings-configure-capability-test.png" width="450" alt="The capability test section of the options dialog, with its switches on">

| Option | Default | What it does |
| --- | --- | --- |
| *Stop and restart the inverter* | on | Stops it and starts it again, timing each step. 3 to 4 minutes without generation in daylight, over 6 at night; the backup output loses power meanwhile |
| *Switch feed-in limitation on* | on | Where it is off, switches it on for about a minute to test the export limit. Where it is on already, this changes nothing |
| *Cut PV generation for about a minute* | on | Where the inverter answers register 31211: cuts PV, checks DC power falls to zero, and allows it again. Needs 500 W of PV or more, so it skips itself at night. A passed check is how your firmware gets the **Cut PV generation** switch |
| *Set a forced-charging window around now* | on | Where your own forced-charging schedule is off: writes a window around the inverter's clock, checks the battery starts charging, and puts every word of the schedule back. Skips itself when the battery is full |
| *Move the discharge windows away from now* | on | Where the inverter answers the discharge schedules: moves every weekday and weekend window away from now, checks the battery stops discharging, and puts every word back. Skips itself when the battery is not discharging |
| *Limit grid import during a short forced charge* | on | Where the inverter answers register 32998 (the **Grid import limit** reading): force-charges the battery for about two minutes, sets the limit halfway between the import that causes and the import without it, checks grid import comes down to it, and puts your limit back. Then writes 0, 5001 and 5000 once each to record which the inverter refuses. Skips itself when PV covers most of the charge, or the battery is full |
| *Charge under External EMS until its heartbeat runs out* | on | Charges the battery in External EMS mode with the heartbeat (register 13080) at 40 seconds, writes nothing more, and checks the inverter ends the charge by itself; your EMS mode is put back. A passed check is how your firmware gets the **External EMS heartbeat** as a setting. Skips itself when the battery is full or charging already, or the inverter is in External EMS or VPP |
| *Experimental: set the inverter's clock a minute ahead and back* | **off** | Sets the inverter's own clock a minute ahead for about 15 seconds, checks it runs on from there, and gives it back the offset it had. A passed check is how your inverter gets the **Set clock to Home Assistant time** button. Skips itself in the hour either side of the inverter's midnight |
| *Experimental: test the wallbox's charging at the inverter while a car charges* | **off** | Offered only where this inverter reads a Sungrow wallbox behind its WiNet-S, which means the inverter manages it. An extended run with a car charging then writes the **inverter's** EV charger settings, never the wallbox's own: user-defined mode, 6, 8 and 10 A (never above the highest current below), 5 A for the inverter to refuse, and a stop and start, watching what the car draws and putting every setting back. **A charge in progress changes current and is stopped for about 15 seconds.** Without a car charging this part waits; in continuous mode it starts when a car charges. The way to test a wallbox that offers no Modbus at its own address, such as an AC011E-01 |
| *Highest charging current in the test* | empty (10 A) | Never above the wallbox's own rating |

Pause automations that change the inverter while a test runs: a setting the
test wrote goes back to what it was before the test, whoever changed it since.
A setting the test did not write stays as it is, and the report names it.

Anything the test could not put back becomes a repair under **Settings →
Repairs** that restores it. The terminal diagnosis has no such switches: it
asks before writing anything, and the default is no.

### An SG string inverter's entry

Its page has no *Another inverter on the same supply* and no *Battery*: an SG
has no battery, and the correction for another inverter is made on a hybrid's
readings only.

An SG has its own test of the controls Sungrow's SG protocol documents, run by
**Diagnosis: start** in *Extended test*; in continuous mode it runs again
whenever the inverter feeds in enough to answer a check still open. The same section shows its two switches instead of the seven above:

| Option | Default | What it does |
| --- | --- | --- |
| *Switch the power limitation on and change it* | on | Switches the power limitation on (holding 5007), writes a setting (5008) and reads both back; in daylight, with the inverter making at least 400 W and 4 % of its rating, limits it to about half of what it makes for half a minute, checks its output follows, and that it comes back once the limit is lifted. Your setting goes back first, then your switch |
| *Stop the string inverter and start it again* | **off** | Only while it runs in daylight: sends the stop command (5006), waits until it reports stopped, starts it again and waits until it feeds in. A few minutes without generation. If it is not seen running, the start is sent again and Repairs says so |

The export limitation, the clock, reactive power and the overload setting are
never written. Anything not put back becomes a repair, as for a hybrid.

### An iHomeManager's entry

An iHomeManager has its own test of the limitations Sungrow's iHomeManager
protocol V1.0.2 documents, run by **Diagnosis: start** in *Extended test*,
once or in continuous mode. **It never writes a limitation
that is already on**: that is the site's grid setting. Its options:

| Option | Default | What it does |
| --- | --- | --- |
| *Switch the feed-in and active power limitation on at 100 % and read them back* | on | Sets each ratio (holding 8031, 8052) to 100 %, switches the limitation on (8028, 8051) in the words the device uses, and reads both back; the feed-in limitation once more the other way round, switched on first and its ratio set after, so a run shows which order the device takes. The ratio goes back first, then the switch. At 100 % neither limits anything; while the feed-in limitation is on before its ratio is set, your own ratio applies for that moment. Skipped where a limitation reads a value the document does not describe |
| *Cap export for half a minute while the house exports* | on | Only while the house exports over 1 kW: switches the feed-in limitation on, sets its ratio to about half of the export, and watches the grid power follow for half a minute, then puts both back. It costs half a minute's export. With the next option on too, the same where the house does not export: see there |
| *Force the battery to charge and to discharge for a minute each* | on | Only from self-consumption (8024 = 1) with no command given (8025) and the battery at 20-90 %: writes the power (8026, at most 2 kW) and the command, reads both back, then the compulsory mode, and watches the battery for a minute, once for each direction. With the cap above on too, and the house not exporting, the battery is held for the cap: paused where it charges, else discharging the house's load and 2 kW more (at most 5 kW), until the house exports, then the cap as above. The mode goes back first. No iHomeManager has run it yet |
| *Experimental: switch the charger's mode between fast and eco and read it back* | off | No iHomeManager has run it yet. Only while the charger reports no car plugged in (8552 = 1) and its mode (8048) reads fast (0xA0) or eco (0xA1): writes the other one, reads it back and puts yours back. Never starts or interrupts a charge |

Start/stop, the VPP heartbeat, and the charger's switch and grid draw are never written. Anything not put back becomes a repair. The
rest of the page is the diagnosis section above, for the iHomeManager's own
document.

### A wallbox's own entry

A wallbox with a network connection of its own is set up as an entry of its
own (**Add integration → Search my network**), read at its own address over
TLS. A wallbox read through an inverter's WiNet-S, and nowhere else, is tested
from that inverter's entry instead ([above](#what-the-capability-test-may-do)),
and only at the inverter. Its options:

| Option | Default | What it does |
| --- | --- | --- |
| *Experimental: write to the wallbox while a car charges* | **off** | A wallbox an inverter manages (its EV charger in iSolarCloud) ignores writes to its own settings, so where that inverter is set up here too, the test writes the **inverter's** EV charger settings instead: user-defined mode, 6, 8 and 10 A (never above the highest current below), 5 A for the inverter to refuse, and a stop and start, watching what the car draws and putting every setting back. **A charge in progress changes current and is stopped for about 15 seconds.** A wallbox with no inverter set up here, and not declared on its own below, is not written. Runs while a car charges, every 15 minutes in continuous mode until each question has an answer |
| *No inverter manages this wallbox* | off | Your answer, never a guess: an inverter that manages the wallbox rewrites its output current within seconds. On, the test writes the wallbox's own output current, start/stop and phase settings (never the enable), reads each back, watches what the car draws and puts every value back. **A charge in progress is interrupted**: stopped and started again, the phase switched with the charge stopped first, and the wallbox left without a read for 75 seconds to see what it falls back to. It never disables the wallbox and never offers less than 6 A: both left a car not charging. What the integration saw is the `management` attribute of *Diagnosis: test summary* on the device page: `managed`, `probably managed`, `detached`, `standalone` or `unknown`. Where an inverter or iHomeManager set up here says otherwise than your answer, a repair notice says so |
| *Which inverter manages this wallbox?* | empty | Needed only where that inverter is set up here over its own LAN cable, which never sees the wallbox; behind a WiNet-S the inverter finds it by itself. Named here, the inverter's EV charger controls appear on its device, and the test writes that inverter's settings. Naming one and switching on the line above is refused: answer one of the two |
| *Highest charging current in the test* | empty (10 A) | Never above the wallbox's own rating. The offer above the rating and the silence test wait until you have set it: a default is not consent to them |

The rest of the page, *Your name or handle* and *Anything else worth knowing*, is the inverter's diagnosis
section above, for the wallbox's own document.
