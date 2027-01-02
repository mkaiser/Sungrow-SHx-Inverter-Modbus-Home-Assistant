# Diagnosis reference

For developers and the curious: what the diagnosis runs on, what each part of a
document means, and how its filename is built. Running a diagnosis is in
[README.md](README.md).

## The diagnosis runs on the published library

The scripts are wrappers around the
[`sungrow-modbus`](https://pypi.org/project/sungrow-modbus/) package, and Home
Assistant's diagnosis button calls the same package API, so a document reads the
same whichever of the two wrote it.

| The package owns | Where |
| --- | --- |
| The order a diagnosis reads in, and what a lost step costs (only its own section) | `diagnosis.async_capability_diagnosis`, given a `DiagnosisSource` per producer |
| Document shape, schema number, privacy (stand-in serials, address tail, masked dumps, `NEVER_PUBLISH`) | `diagnosis_document.assemble_document` (both producers), `publish_document` (the terminal's collected dicts), `attach_capability_test` |
| Sections: readings, battery pack, wallbox, meter, firmware, connection | `document_sections.readings_section`, `battery_pack_section`, `wallbox_section` / `wallbox_from_dump`, `meter_from_dump`, `firmware_section`, `connection_block` |
| A wallbox read at its own address, and its filename | `diagnosis_document.wallbox_document`, `wallbox_label_for` |
| An SG string inverter's document, its masks and its filename | `string_inverter.document`, `section`, `mask`, `label_for` |
| A microinverter's document, its masks and its filename | `micro_inverter.document`, `section`, `label_for` |
| Capability probes, retries, refusal versus no answer | `diagnosis.async_probe_words`, `async_read_retrying`, `failure_state` |
| Every decoded register, with multi-pass reads and field-by-field salvage | `diagnosis.async_decoded_readings` |
| Firmware strings read raw; the battery, slave, wallbox and meter units behind the endpoint | `diagnosis.async_read_firmware`, `async_probe_siblings`; `document_probes.battery_pack_unit`, `wallbox_unit`, `meter_unit` |
| The raw register dump, with its budget and single-address fallback | `dump.async_dump` |
| The block read test, with either client | `block_test.measure`, `raw_client.RawClient` |
| The filename | `document_label.label_for` |
| Summaries and follow-up recommendations, as data | `diagnosis.summarise`, `next_steps` |

The package prints nothing, asks nothing, and writes no file: progress comes
back through callbacks, and `next_steps(document)` returns recommendations
rather than opening issues. What the scripts add is the questions, the
terminal output and transcript, the connection setup and the files.

The base package discovers devices over Modbus. mDNS needs `zeroconf`: the
diagnosis's header declares it, and for `probe.py mdns` in a plain install it
is the optional extra, `pip install sungrow-modbus[discovery]`; without it
`probe.py mdns` gives the install command and the network sweep still works.

### The header is the whole install

Module-level imports in `scripts/` are the standard library, the sibling
modules, `sungrow_modbus` and `modbus_connection`, and the PEP 723 header must
declare every one -- `[tmodbus]` included, since the library depends on bare
`modbus-connection`. `tests/test_diagnosis_dependencies.py` reads the imports and
the header and holds them to each other.

The diagnosis can use only what the pinned wheel has. The pin is the version
`pyproject.toml` declares, moved by `scripts/release/sync_version.py`, so
between releases the PyPI wheel lags the tree.
`scripts/release/check_pinned_library.py` reads the imports of every script in
`device-diagnosis/scripts/python/` beside the integration's, so `--wheel` gates a release and the
no-argument form says what PyPI lacks. The capability test has no launcher of
its own: the diagnosis imports it, and `diagnosis.sh tests ...` starts it.

### Trying a library that is not released

The launchers run on the version pinned in the diagnosis's header, fetched from
PyPI. To run them on something newer — this tree, or a wheel built from it —
point `SUNGROW_MODBUS_LIBRARY` at it; uv installs the pin as usual and lays
that over it:

```sh
make scan-local HOST=a.b.c.d            # this tree's src/, no build
make scan-wheel HOST=a.b.c.d            # a fresh wheel: what a release would ship
make controltest-local HOST=a.b.c.d ARGS=--dry-run

SUNGROW_MODBUS_LIBRARY=/path/to/sungrow_modbus-X-py3-none-any.whl scripts/diagnosis.sh
```

On Windows, `set SUNGROW_MODBUS_LIBRARY=C:\path\to\the.whl` before
`diagnosis.cmd`, so a tester can be sent a wheel (`make wheel` prints its path).
It needs uv. The tree and PyPI share a version number, so the diagnosis's
preamble tells them apart by `direct_url.json`: the launcher and the preamble
both say the library is `NOT a release`, and the transcript keeps that line.
Unset, the launchers behave exactly as a contributor's.

## The document

The format is `sungrow_modbus.diagnosis_document.SCHEMA`; the comment beside it
says what each number from 17 admits.
A document is read by its own number, which is often older. Sections in
order: `schema`, `library_version`, `command_line`, `read_at`,
`user_inputs`, `ip_address_last_two_octets`, `lan_address` (where there is
one), `device`, `firmware`,
`connection`, `readings`, `capability_probes`, then whichever of
`steps_lost`, `contention`, `register_dump`, `read_framing`, `wallbox`, `meter`, `block_read_test`, `battery_pack`,
`network_names`, `capability_test`, `plausibility` and `export_scale` the run produced, and last
`features`.
Up to schema 24 the `capability_test` block is called `control_test`.
`library_version` is the `sungrow-modbus` release that wrote the document
(`diagnosis_document.LIBRARY_VERSION`); the integration pins the library to
its own version, so it is the integration's release too. A document without
it predates the field, which came without a schema bump.
`battery_pack.further_packs` lists a second pack's `{unit, readings}` where the
probe `unit 3 SBR battery module block` (behind a first pack at 2) or
`unit 201 SBR battery module block` (behind one at 200) found it, and from
Home Assistant each pack after the first that its setup's unit sweep found; it
too came without a bump. A terminal document whose probes lack those labels
never asked.

### What a person typed, and what a wire said

Everything a contributor supplied lives in **`user_inputs`**, first in the
file, with one exception: an interactive diagnosis step's **`interactive_diagnosis.steps[].typed`**,
the value the owner typed during that step (what the app showed, or the PV
array's size), kept beside the readings it explains. Nothing else in the
document came from a person.

```json
"user_inputs": {
  "battery": "Sungrow SBR096, 9.6 kWh",
  "comment": "master with battery",
  "modbus_proxy": "no",
  "reporter": "gerd",
  "transport": "winet_lan"
}
```

Every one of those keys exists because Modbus cannot answer the question — no
register reports a battery's make; nothing distinguishes a master from a
slave, because the master has the meter and the battery, which reads exactly
like a lone inverter with neither; and a WiNet-S answers the same wired as
over WiFi. They are worth having only if nobody mistakes them for something
the inverter said, which is why `device`, `firmware`, `connection`,
`readings` and `capability_probes` contain only what was read off a wire.

An empty answer means the question was not put, which is a different
statement from `unknown`. `ip_address_last_two_octets` and `lan_address` are not user
inputs: they are the address that answered.

**`--proxy`** records whether something multiplexes the connection —
`modbus-proxy`, evcc's proxy, a Home Assistant add-on — as `yes`, `no` or
`unknown`. A proxy holds one connection to the inverter and lends it out, so a
diagnosis taken through one describes the proxy as much as the device: a
component that never drops says the proxy serialises well, and a proxy that
rebuilds every frame can normalise a frame quirk away — the padded frames at
registers 2613 and 2629 are exactly that class of finding. `unknown` is a
real answer.

**`--reporter`** names whoever sent it, and defaults to **anonymous**. Nobody
should have to attach their name to contribute.

### The serial numbers here are not real

Every published file carries a **stand-in** serial, in a field whose name is
the explanation: `serial_anonymized_hashed`. It is `anon-` followed by six
digits derived from the real serial by hash; a diagnosis older than this
wrote as many digits as the serial had, of which today's are the first six.
One device always maps to one stand-in, so files stay diffable across reads
and two setups stay distinguishable — and the prefix means it can never be mistaken
for a serial, which no Sungrow serial starts with.

The rest of what is removed before anything is published:

* the serial's ten registers (input 4990-4999) are masked, as null, in the
  raw dump — words carry a serial past any string check;
* anything whose *name* mentions a serial (`NEVER_PUBLISH`), value or key
  list alike, so a probe labelled "wallbox serial" publishes its state and
  not its words;
* a wallbox's serial (input 21201-21206) and the twenty digits at holding
  21250-21259, masked the same way: the serial with a stand-in from the same
  hash in `wallbox.serial_anonymized_hashed`, and from schema 32 the digits
  with one of their own in `wallbox.masked_stand_ins`, keyed like the dump,
  so two wallboxes' documents say whether a block tells one unit from
  another. A block that read all 0 (a dongle) or lacks a word gets none.
  Older documents mask input 21211-21214 too, which is the same on every
  wallbox read and is published now;
* a meter's serial at unit 3, or 4 where unit 3 answered first (input 4097-4106, schema 33), masked the same
  way, with its stand-in in `meter.serial_anonymized_hashed`; its presence
  probe reads the device code at 4127, not the block's start, whose second
  word is the serial's first;
* the address, unless it is a LAN address (*How much of the address*).

The real serial and the full address are written to no file but the run's
transcript, and the closing summary names neither. `tests/test_no_real_serials.py`
checks every tracked file for the shape of a serial, and `tests/test_no_real_addresses.py`
for an address that is not a LAN address and not on the list in
`scripts/dev/check_privacy.py`; the hooks run that script before a commit and a push.

### How much of the address

**A LAN address whole, and of any other address nothing.** `lan_address`
carries the address the reading came from where it is one of
`document_privacy.LAN_NETWORKS`: RFC 1918's three ranges, the loopback (a
proxy or a simulator on the reading machine) and link-local (a cable straight
into the LAN port). Such an address names no house, so nobody is asked, and it
tells a reading at the inverter's own port from one at a WiNet-S of the same
house. A public address, a carrier's or a VPN's (100.64.0.0/10), an IPv6
address, a hostname and a DynDNS name are where a house is: the key is absent.

`ip_address_last_two_octets` is the same address's tail -- `001.050`, each
octet zero-filled to three digits -- and `xxx.xxx` where there is no
`lan_address`. Every document has it, those written before `lan_address`
existed too, where an owner allowed it or it reads `xxx.xxx`; it is what a
file name tells two devices of one house apart by. **Two octets rather than
one**, because installations on record differ in the third octet as well as
the fourth.

### What the connection section means

Users mostly do not know how their inverter is attached, and reasonably
confuse a WiNet-S with the inverter's own LAN port — so `connection` is
worked out from what the specification gives, and both signals are recorded
beside the conclusion:

| Register 6100 | 13265 names a module | Route |
| --- | --- | --- |
| answered | no | direct |
| answered | **yes** | **direct**, with a module fitted but not in the path |
| refused | either | through a communication module |
| no answer | either | not determined, and no transport word in the filename |

Sungrow documents 6100-6195 as not forwarded by a WiNet-S or Logger, so an
answer means nothing is in the way — whatever 13265 says. 13265 names the
module that is **fitted**, not the route taken: one inverter names its
WiNet-S on a reading through its own LAN port, and through a dongle it can
answer empty, exactly as an inverter with no module does. It is recorded, and
it decides nothing.

**WiFi versus Ethernet on a WiNet-S cannot be determined over Modbus**:
`connection.wifi_or_ethernet` says so on every document, and only
`user_inputs.transport` says which. One dongle read on both of its addresses
produced identical documents — every capability probe, every decoded field,
and the same TLS certificate on port 443.

**`connection.link_drops`** counts the connections the device closed while
the terminal diagnosis read it, each re-opened by the backend (`probe_link.LINK_DROPS`).
It is there only when the diagnosis was counting, so `0` means none rather than
"not counted"; Home Assistant's documents leave it out, because its own
coordinators share the link. Many drops usually mean another client is
polling, but not always: an inverter's own LAN port has dropped a dozen times
with nothing else connected.

**`steps_lost`** names each diagnosis step the link lost (`identity`,
`readings`, `probes`, `connection`, `register dump`, `battery`, `wallbox`, `meter`,
as `sungrow_modbus.diagnosis.Step` names them), with the exception's type. That
step's section is absent because the link failed, not because the device had
nothing there. It is written only when a step was lost, so from schema 24 its
absence means none was. A lost `battery` step keeps the filename from saying
`battery-thirdparty`: the pack never got the chance to answer.

**No round-trip time is recorded.** It times the path from whoever reads,
usually a VPN, and says nothing about the inverter or how it is attached.

Where the reported transport and the measurement disagree, the diagnosis **says
so while it is running** and offers to change the answer — the moment
somebody can retype the wrong cable, or put a genuine contradiction in
`--comment`. Given as `--transport`, the answer is kept, the document records
both, and the run exits 4. The disagreement itself is not stored: any reader
can recompute it from `user_inputs.transport` and `connection.verdict`, and a
stored comparison goes stale when the verdict logic changes.

The same machine read both ways shows why the transport matters at all:

| Probe | Its own LAN port | Its WiNet-S |
| --- | --- | --- |
| register 6100 | answered | refused |
| inputs 2612, 2628 (firmware strings) | answered | refused |
| MPPT3/MPPT4 | `0xFFFF`, the specification's sentinel | **`0`** |
| directly wired meter | answers | refused |
| SBR module block | unit **200** | unit **2** |
| wallbox | not forwarded | unit **3** |

Two of those rows are traps. The dongle rewrites the *unavailable sentinel*
to zero, so a two-tracker inverter probes as having four; and through the
inverter's own port a wallbox cannot be seen at all — only through the dongle,
or at the wallbox's own address.

### The block read test

`block_read_test` is the measurement `src/sungrow_modbus/hybrid_inverter/layout.py`
is changed from: every block read the integration's poll makes, three rounds
of two attempts, run before the reading because it only means anything on an
idle link. `answered` read at least once; `never_answered` failed every
round, and is narrowed (`narrowed`) to the smallest ranges that still fail;
`intermittent` answered sometimes, which is contention, not a fault. `client`
says which client measured, which decides what the rest means: the library
rejects a padded frame, the strict raw socket names the count that would read
it. A range marked `not narrowed` names no register, and a read that only
timed out cannot tell a silent inverter from a lost answer — neither belongs
in `layout.py`.

A document from Home Assistant's **Download diagnostics** carries none; the
diagnosis button's does. A document from Home Assistant also has a `contention`
section, saying whether that entry's own polling was held off during the run.

### The register dump

`register_dump` holds every band `dump.DUMP_BANDS` names, raw, address by
address: a word, or `null` where the address did not read. A block that fails
is read again one address at a time, so one refused register costs only
itself. From schema 31, **`register_dump.no_answer`** lists the `null`
addresses that got no answer at all (`"input 13100-13109"`, a timeout or a lost
link); every other `null` was refused. Before 31 a `null` is either, so
`doc/firmware_support.md` shows it as ✗ and never counts it as a firmware
difference. `bands_not_reached` names the bands the budget cut short.

### Read framing

From schema 36, a diagnosis taken through a communication module (6100
refused) reads every holding word its dump answered once more, alone, and
`read_framing` (`sungrow_modbus.read_framing`, a `schema` of its own) says where
the two differ. A WiNet-S answers a read that starts on a register it tracks
with its own copy; the block goes through to the inverter (wiki: dongle read
framing). Register numbers, not protocol addresses:

- `differs`: the block read the same word every time, and the single read
  another one every time (`block`, `alone`): three reads each, two in 1.2.0b1,
  where a measurement that moves could pass for a difference.
- `moved`: the word changed between the reads, so nothing is said of it.
- `lost`: no word came back, a timeout or a refusal.
- `compared` of `of`; `not_reached` when the budget (`read_framing.BUDGET`)
  ended it first.

Which of two answers is the inverter's takes a cable beside the dongle. The
dongle refreshes its copy, so a register that agrees in one document can differ
in the next: an empty `differs` clears nothing. Over a
cable the section is not taken, and its absence is not evidence.

### The `network_names` section

From schema 27: what the device says about itself beside Modbus, which
decides whether Home Assistant can find it without a search
(`sungrow_modbus.network_names`). The terminal diagnosis listens for mDNS
once per run, for five seconds, after finding the devices; Home Assistant's
diagnosis button browses for two through Home Assistant's own zeroconf
instance. The download leaves it out.

```json
"network_names": {
  "mdns": {
    "state": "answered",
    "browsed_seconds": 5.0,
    "services": [
      {
        "this_device": true,
        "kind": "dongle",
        "instance": "WiNet-WebServer",
        "type": "_http._tcp.local.",
        "port": 80,
        "server": "SUNGROWanon-683114",
        "properties": {
          "board": "SUNGROW;1;WiNet-S;anon-683114;1;",
          "inverter": "1;3598;anon-002678;1;516;SH8.0RT;1;4;"
        }
      }
    ]
  },
  "reverse_dns_label": "SUNGROWanon-683114",
  "mac_vendor_prefix": "A4:CF:12",
  "on_device_segment": true
}
```

- **`mdns.state`** is `answered`, `nothing_answered` or `not_browsed` (with
  `why`). Nothing answered is a statement about the network between as much
  as the device: a container, a VLAN or a firewall keeps multicast out as
  surely as an absent dongle. Every Sungrow record heard is listed, and
  `this_device` marks the one heard from this device's address or naming its
  serial.
- **`mdns.services_heard`** (schema 28) counts every `_http._tcp` instance that
  answered, Sungrow or not -- a printer, a router, a NAS. It is what tells
  the two silences apart: `nothing_answered` beside a dozen others is the
  device saying nothing, and beside `0` it is this machine hearing nothing.
  `null` means the count was not taken.
  **It says the machine was not deaf, never that the browse was complete.**
  A declined Windows firewall prompt leaves the count non-zero and the browse
  short -- measured at 37 instances and 3 `_http._tcp` against a baseline of
  44 and 4 -- and two browses of one network minutes apart can both count 44
  and disagree about which devices they heard. Read a missing record as "not
  heard", never as "not there".
- **Serials** in a record are replaced by their stand-ins; a MAC address, an
  IP address or a serial-like string in a field nobody has explained by
  `<mac>`, `<address>` or `<unexplained>`. No address is published.
- **`reverse_dns_label`** is the first label of the name the network's DNS
  gives the address, usually the device's DHCP hostname; the domain is the
  owner's and is dropped. **`mac_vendor_prefix`** is the first three octets
  of its MAC address, from this machine's ARP cache: a manufacturer, never
  one device. Both are `null` from behind a router, a VPN or a container
  bridge. They are what a `dhcp` matcher would key on, which an inverter on
  its own LAN port, announcing nothing over mDNS, needs.
- **`on_device_segment`** (schema 28) says whether the machine that ran this diagnosis
  holds an address on the device's own network, and it is the only field
  here about the reader rather than the device. `false` explains the two
  nulls above and an empty browse at a stroke: a TCP socket never carries
  the peer's MAC, and multicast does not cross a router or a container
  bridge, so none of the three is evidence about the device. `null` is "not
  determined" -- a host that is not an IPv4 address, adapters that could not
  be read, or a document written before the field existed.
- **`home_assistant`** (schema 29) is written by Home Assistant only.
  `set_up_by` names the discoveries that set the entry up (`dhcp`,
  `zeroconf`; empty for one added by hand or by the search), and
  `dhcp_knows_address` whether Home Assistant's DHCP discovery has the
  device's address (`null` where it does not run). That table is filled by a
  DHCP request, a router's device tracker and a network scan alike, so `true`
  says Home Assistant could offer the device, not which of the three told it.

A wallbox's own document carries the same section.

### A `capability_test` block, where a document has one

Almost none do, and that is not a gap in the evidence — it is the difference
between reading an inverter and writing to one. The block is produced by
an extended test on the device page (**Diagnosis: start**), or by the diagnosis with leave
(or `sungrow_capability_test.py --merge-into`), and both change settings on a
real installation and change them back.

So **the absence of the block means "no write test was kept"**, never "the
writes failed". That is why schema 19 is a bump rather than a key that quietly
appeared. The block has a `schema` of its own: 2 for one run, 3 for several
runs folded together.

**The block can be older than the document.** A new diagnosis replaces the
reading and carries the `capability_test` block forward unchanged, because a
write test is not repeated just to refresh a reading. A schema-2 block carries
no date of its own, so the document's `read_at` dates the reading, not the
writes; the commit that added the block dates those.

**A schema-3 block is several runs, each dated.** One run answers only the
checks its moment allowed: the site import limit needs a charge drawn from the
grid, which PV covers at noon; the PV cut needs PV; the charge ceiling needs a
charging battery. Home Assistant keeps every finished run for the inverter's
firmware (up to 50, for 30 days; **Diagnosis: tests, clear history** empties
it) and folds them (`sungrow_modbus.capability_test.ledger`):

- `runs`: every run's schema-2 block whole, each with its `read_at`, and
  `readings_changed`, the readings that differed from the document's own;
- `readback`, `effects`, `conditions`, `outcome`, `not_established`: the
  schema-2 keys, holding the strongest row per field and per check, so a
  reader of a schema-2 block reads this one unchanged. `outcome` is the worst
  of any run: a 5 in any run is a 5 here;
- `summary`: per field and check, the verdict shown, which run gave it, and
  whether it is established. A run carries `revisions`, the revision of each
  check's logic it ran (`coverage.CHECK_REVISIONS`; none means 1). Once a
  check's revision rises, rows from older runs are left out of the summary
  for it as soon as a run on the new one answers it; until then the check is
  `outdated` and not established, so Home Assistant measures it again;
- `still_missing`: what no run has established yet, with what the latest run
  said about why;
- `contradictions`: a field or check one run found off by a decade and
  another found right. Read every run of it; the fold does not choose.

Runs fold only when they share the transport and are all real, or all
simulated. A run whose transport could not be settled folds with either, its
readback read as a dongle's. A run on the other path, a new firmware, or an
integration with a new document schema starts the collection again. A document before schema 34
can hold runs from an earlier schema, and an SH's from an earlier firmware, than its own. A read-only diagnosis made while runs are kept carries them, dated.

The terminal folds the same way: `sungrow_capability_test.py --merge-into`
adds its run to the runs the document carries, dating a schema-2 block found
there by the document's `read_at`, and refuses a run on the other transport
unless `--replace` puts it in their place.

What is in it: for each control, the value the run chose, the raw register
word that came back, the word the specification says should have been there,
and a verdict. Then what the inverter did while limits were applied, what
could not be put back (ideally nothing), how long a restart took if one was
done, and what the run could **not** establish. It carries no serial and no
address — it is made of register numbers and the values the run itself
picked, and it is checked for the serial before it is attached.

**Check `direct_connection` before you believe the readback table.** Where it
is false the run reached the inverter through a WiNet-S, and a WiNet-S
forwards a write and then answers the register **stale** — measured against a
cable on the same inverter, and it does not catch up. So on those documents
`matched` means the dongle's cache agreed, and `the device kept its old value`
cannot tell a dropped write from a stale read. The run says so above its own
table. Only the behavioural section is unaffected, because watching real power
change needs no readback.

`conditions.words_from_block`, where present, names each control whose word the
run took from the dongle's block rather than its lone read, with both words
(`{"forced_charging_raw": {"alone": 0, "block": 85}}`): through a dongle a read
starting on the register can get the dongle's own copy. Only a lone 0 against a
block and neighbours that agree is taken; the restore put that word back and read
it back in those blocks (`capability_test/preflight.py`, `_agreed_word`).

The verdict worth reading it for is *off by a clean decade*. It names which
side is implicated: the library, if the register map's scale disagrees with
the specification, or the device, if the two agree and the firmware stored
something else anyway. The second is a finding about Sungrow and is the reason
these are published.

**A row in `effects` may carry `members`**: on an inverter a Site names in a
cluster with a slave, the other members' battery power beside a bracketed
check, by role (`master`, `slave 1`, ...), each the median of what that
member's own entry polled during the `before`, `during` and `after` windows,
or null where it read nothing. No verdict is drawn from it: it shows whether a
command to one member moved the battery through another (#786). A row without
it had no members read.

**Some rows in `effects` are judged by the register's answer, not by power**
(`capability_test/writepath.py`): `... write path` (the register's own word
written back to it), `forced-charging window 2 encoding` (written elsewhere and
read back, only with the schedule off and over a cable), `EMS mode options`
(each documented option once, `conditions.ems_mode_options` names each answer)
and `upper bound of <field>` (a step above the maximum: `the inverter did as it
was told` means refused, `the device clamped it` stored the maximum, `nothing
measurable happened` stored the value above it), and `feed-in ratio write`
(register 13088 written once to a ratio that caps no less than the house's
own, or 99 % from 100 %, with feed-in limitation's leave and only where the
run measured 13074's write factor: `the inverter did as it was told` means
the ratio read back as written; the detail gives 13074 before and after, and
what it would read if it followed). `conditions.feed_in_ratio` holds register
13088 before and during the export check, recorded and not judged.

### A `plausibility` block, where a document has one

From schema 26, written by Home Assistant while auto repeat runs: each minute
between runs, the polled readings are checked against each other
(`sungrow_modbus.capability_test.plausibility`). One row per check under
`checks`, with its `verdict` (none yet, `matched`, `off by a clean decade`,
`right magnitude, wrong direction`, `could not tell`, `off by something else`
or, for a third or fourth tracker, `nothing measurable happened`), a `detail`
with the median ratio or the events, and what it `needs`. `observations`,
`first` and `last` date the collection. No reading is in it.

A ratio that is merely off -- losses, reactive power -- is `could not tell`,
never a finding: only a clean decade or an inverted sign is. Through a WiNet-S
the checks still hold, because they compare readings, not writes.

### The `features` section

From schema 25 a document ends with **`features`**, one row per feature set
in `sungrow_modbus.features.FEATURE_SETS`: `feature`, `name`, `state` and
`why`, the lines of evidence the state rests on. It is computed from the
document's own sections and recomputed whenever a capability test block is
attached, so it never says more than they do:

| State | From |
| --- | --- |
| `confirmed` | a readback that matched **over a cable**, or a behavioural check the inverter obeyed |
| `wrong scale` | a readback off by a decade or of the wrong slope, or an effect on a decade-wrong value or in the wrong direction |
| `write refused` | the device answered a write with an exception, or refused what a check asked of it over a cable |
| `inconclusive` | tested, settled nothing, including through a WiNet-S any readback, a write refused with 0x04 and a check refused |
| `readable` | a decoded reading or the raw dump answered for its registers; nothing wrote to them |
| `not available` | the capability test's preflight did not grant the set's capability |
| `not read` | nothing in the document speaks for it |

A finding outranks a match within one set. A simulated or dry run is no
evidence, so its rows can say no more than `readable`.

### An `export_scale` block, where a document has one

Register 13074, the export power limit, reads in watts on every firmware
measured, but **writes** two ways: most multiply the word they are handed by
ten, some store it as handed. Schema 20 admits a block that records which,
written by `sungrow_capability_test.py --export-scale --merge-into <document>`:

| Field | Meaning |
| --- | --- |
| `write_units_per_count` | `10` multiplies, `1` stores as handed, `null` could not be asked |
| `held_w`, `wrote` | the limit the register held, and the one word written to ask |
| `response` | the inverter's reply to that write |
| `mode_lifted` | whether feed-in limitation was switched on for the write and back |
| `left_changed` | whether anything was left different |
| `reason` | why that write answers the question |
| `read_on` | the date the scale was asked, which is often not the day of the document's own reading |

The write is chosen so that it changes nothing on either firmware: a no-op
under one reading, out of range and refused under the other. The answer is the
**refusal**, not a readback, so unlike the readback table above it holds
through a WiNet-S too. Its absence means the question was not asked. A
`capability_test` block carries the same block in
`conditions.export_write_scale`, with `written_at`: the factor its run wrote
13074 at, which is the probe's answer, else the one measured on its firmware,
and `null` where no factor was known and the limit was not written
(`written_while_off` marks a readback written as handed with feed-in
limitation off).

### A `meter` section, where a document has one

From schema 33 the diagnosis asks unit 3 for a Sungrow meter's device code
(input 4127) beside the wallbox serial. Where it answers with a code — not
0, not the sentinel — and no wallbox answered there, the meter's window,
input 4096-4300, is read raw (`dump.METER_BANDS`: the three blocks the
inverter itself polls first, each whole, then the gaps) into `meter`: its
`unit`, `serial_anonymized_hashed` and `register_dump`, the serial masked.
An EB80S EnergyBridge answers there (#806). Its map,
`src/sungrow_modbus/energybridge/registers.py`, is from the dongle's point
table, and this section is what confirms it. Home Assistant's document
carries the same section where the entry reads an EnergyBridge.

### Wallbox documents

A file named `...-wallbox-tls` is a wallbox read **at its own LAN address**:
Modbus TCP inside TLS on port 516, unit 248. `sungrow_diagnosis.py` writes one
when it finds a wallbox there. A wallbox read through a WiNet-S (unit 3)
stays a section of the inverter's document, as in gerd's
`...-wallbox-winet-wlan`.

A wallbox document has no `device`: everything is under `wallbox` — the
unit, the path (`tls`), the stand-ins, the decoded readings and a dump cut at
the data-point starts the TLS path accepts. Its name is
`<model>-<reporter>-<stand-in>-wallbox-tls`, and the stand-in is the one the
dongle document of the same house carries, so the two can be matched. It
says `"document": "wallbox"` and is committed to
`device-diagnosis/results/wallbox/`, outside the inverter corpus
`doc/compatibility.md` is built from;
`tests/test_wallbox_documents.py` holds it to its masks, to its own filename
and to the address rule.

### String inverter documents

An SG (a PV inverter with no battery) answers the hybrid identity block and
the PV registers up to 5035, and none of the hybrid map past them, so
`sungrow_diagnosis.py` reads it by its own map (`string_inverter_direct.py`)
when input 5000 names one. It says `"document": "string_inverter"` and is
committed to `device-diagnosis/results/string_inverter/`.

Its `device` carries the type code, the model, the output type and the
stand-in; `firmware` the ARM and DSP versions only. Everything else is under
`string_inverter`: the unit, the map's source, the decoded readings and the
raw dump of `dump.SG_BANDS`, with the serial's ten words (input 4990-4999)
blanked as on a hybrid. Few models have been read, so the dump is the evidence.
Its name is `<model>-<1p|3p>-<reporter>-<stand-in>`. The terminal diagnosis
writes nothing to an SG and runs no block read test and no capability probes
there; an SG's own capability test runs from Home Assistant
([its switches](../doc/integration_options.md#an-sg-string-inverters-entry)).

### iHomeManager and Logger documents

Both answer at unit 247, over Modbus TCP (an iHomeManager on ports 502 to 504,
a Logger on 502 to 505) or inside TLS on 516, and `sungrow_diagnosis.py` reads them with `ihomemanager_direct.py`. An
iHomeManager's document says `"document": "ihomemanager"`, a Logger's
`"document": "logger"`, and everything is under the key of that name: the
unit, the port, every documented field decoded, and the raw words, the gaps
between documented registers included. Neither documents a serial, so any
text in those gaps is masked out of the dump and recorded only as where it
was, how long, and a stand-in (`masked_text`). The names are
`ihomemanager-<software>-<reporter>-port<n>` and
`<model>-<reporter>-port<n>`; an iHomeManager's is committed to
`device-diagnosis/results/ihomemanager/`.

An iHomeManager's document also says how its ports took a second client.
Before the diagnosis closes its own connection, it opens one more to each of
502, 503 and 504, reads input 8000 once, closes it, and then reads again on
its own: `connection.second_connection` holds the port it held, each port's
result (`answered`, `refused` or `no answer`, a timeout not being a refusal)
and `held_after`. Read only.

### Microinverter documents

An S450S, S800S, S1000S or S1600S answers at unit 1 on 502, recognised by its
model text at input 2516 where 4990 names no serial, and `ihomemanager_direct.py`
reads it by its own package (`micro_inverter`). Its document says
`"document": "micro_inverter"`: the unit, the port, what an owner's map names
decoded (`micro_inverter.registers`; the model and firmware texts alone before
schema 37), and every word of `dump.MICRO_INVERTER_BANDS` raw, holding
included: holding 31200-31229 holds the power limitation's settings. Sungrow
publishes no map, so the raw words are the finding.
Its serial at 5378 (and at 4990, should it answer there) is masked, published
only as `serial_anonymized_hashed`, and any other text as on an iHomeManager
(`masked_text`). The name is `<model>-<reporter>-<stand-in>`.

## What each schema number means

A committed document is never rewritten, so a reader takes each one by its
number. `diagnosis_document.SCHEMA` is the current one; raising it costs every
house its kept results (the note beside it). Each number, from the first one
whose shape a reader must tell apart:

- **17** allows a document collected through Home Assistant's diagnostics download
  rather than by running the script. Everything else is identical; what changes is that
  `command_line` may name a *tool* instead of an invocation, because there is no command
  to repeat.
- **19** admits an optional **`control_test`** block (`capability_test` from 25),
  written by `sungrow_modbus.capability_test` through either of its two drivers: the
  result of writing each control, reading it back and watching what the inverter did
  with it. That is the one question a diagnosis made entirely of reads cannot answer,
  and the block is anonymous by construction -- register numbers, the values a run
  chose, the words that came back -- so it publishes the way the block read test already
  does.
  A bump rather than a silent addition, for the reason 18 was one: **its absence is not
  evidence.** Almost every document will lack the block, because producing it means
  writing to somebody's inverter, so a reader has to be able to tell "this run did not
  do that" from "this document predates the possibility".
  `connection.latency_ms` went **without** a bump: nothing read it, so its absence tells
  a reader nothing.
- **20** admits an optional **`export_scale`** block: how this firmware writes register
  13074, as `sungrow_modbus.hybrid_inverter.export_scale` asked it -- multiplied by ten,
  or stored as handed -- with the one write that asked. A bump for the same reason as
  19: almost no document will carry it, and "not asked" has to be told apart from
  "predates the question".
- **21** admits **`wallbox.serial_anonymized_hashed`**: the wallbox's serial treated as
  the inverter's is, a `stand_in` hashed from it, so one wallbox is recognisable across
  readings. Before 21 the serial was only masked, and a reader has to tell "no stand-in
  could be read" from "predates it".
- **22** gives **`readings` one meaning whichever producer wrote it**, the terminal
  diagnosis's: an unavailable field is a None *inside* `values`, and
  `fields_that_did_not_read` names only fields that failed a read of their own. A
  document from Home Assistant at 21 or below used that key for the None fields instead
  and left them out of `values`, so its readings are read by the producer
  (`command_line` says which) and its number. The same bump widens Home Assistant's
  `battery_pack` to the terminal diagnosis's: the module block and the unpacked cell and
  module positions, which an older document from Home Assistant lacks because it never
  read them, not because the pack withheld them. And
  `connection.winet_restricted_block_6100` says `answered` for any answer, as the
  terminal diagnosis always has: Home Assistant wrote the probe's state, and read a
  sentinel answer as "not reached" -- a cable-connected inverter reported behind a
  dongle. Its `ip_address_last_two_octets` is zero-filled now too (`107.005`, not
  `107.5`), as every terminal document's always was.
- **23** admits **`connection.link_drops`**: how many times the device closed the
  connection while the terminal diagnosis read it, each re-opened by the backend. Before
  23 the count reached only the terminal, and a reader has to tell "none" from "not
  counted". Home Assistant's documents leave it out: its coordinators share the link, so
  a drop there is not the diagnosis's own.
- **24** admits **`steps_lost`**: each step of the diagnosis the link lost, named as
  `sungrow_modbus.diagnosis.Step` names it, with the exception's type. The step's
  section is then absent, and before 24 nothing told that from a device with nothing to
  report there: a pack whose section the link lost read as no pack, and a file was named
  `battery-thirdparty` beside a Sungrow BCU. Written only when a step was lost, so at 24
  its absence means none was.
- **25** names the part B block **`capability_test`**, the name of the test that writes
  it; 19 to 24 call the same block `control_test`. Its content is unchanged, so a reader
  takes either key by the document's number (`capability_test_block`). 25 also admits
  **`features`**: each feature set and how far this document tested it
  (`sungrow_modbus.features`), computed from the document itself and recomputed whenever
  a block is attached, so a reader can always check it against the sections it
  summarises.
- **26** admits **`plausibility`**: the readings checked against each other over the
  days auto repeat ran (`sungrow_modbus.capability_test.plausibility`), verdicts and
  counts only, with a `schema` of its own. Written by Home Assistant alone, and only
  once a reading was observed, so its absence means none was.
- **27** admits **`network_names`**: what the device says about itself beside Modbus --
  the Sungrow mDNS records heard on the LAN, the reverse-DNS name's first label and the
  MAC address's vendor prefix (`sungrow_modbus.network_names.network_section`), serials
  as stand-ins and no address. They decide whether Home Assistant can discover a device
  by itself. Before 27 nothing was asked, and `mdns.state` tells "heard nothing here"
  from "not browsed".
- **28** measures **the reader** in that section, which is the only thing there that is
  not about the device: `mdns.services_heard`, every `_http._tcp` instance that answered
  rather than only the Sungrow ones, and `on_device_segment`, whether this machine holds
  an address on the device's own network. Without them an empty browse and an absent
  `mac_vendor_prefix` read as findings about the device when they may be findings about
  where the diagnosis ran. Both are `null` in a document written before 28, which says
  nothing rather than claiming the reader was placed well.
- **29** admits `network_names.home_assistant`: which of Home Assistant's discoveries
  set this entry up (`set_up_by`), and whether its DHCP discovery has this address
  (`dhcp_knows_address`, null where it does not run). It cannot say how it got there: a
  DHCP request heard, a router's device tracker and a network scan all fill the one
  table. An SG string inverter's document carries the section too, and the diagnostics
  download asks for it.
- **30** lets a sibling probe say **`refused`**: a unit that answered with an exception,
  where before 30 every failure at a sibling unit was `no answer`. The pack units are
  read with the contention back-off too. A document is named by the rules of its day: a
  `battery-thirdparty` before 30 is a `battery-unknown` now, and its measured `winet` a
  `module`.
- **31** admits **`register_dump.no_answer`** (`dump.NO_ANSWER`), every dump's: the
  addresses whose single-address read got no answer at all, apart from the ones the
  device refused. Both are None in the bands. Before 31 a None word is either, so a
  generator never takes it as evidence that a firmware lacks the register
  (`dump.no_answer_addresses` is None there).
- **32** admits **`wallbox.masked_stand_ins`**: a short stand-in for each masked block
  but the serial (input 21211-21214, holding 21250-21259), keyed like the dump
  (`wallbox.block_stand_ins`), so two wallboxes' documents say whether a block
  identifies the unit without publishing it. Before 32 the blocks are only `null`, and
  "not answered" must be told from "predates it".
- **33** admits the probe **"unit 3 meter device code"** and a **`meter`** section
  (`meter_from_dump`): a Sungrow meter's block at unit 3, such as an EB80S
  EnergyBridge's, raw with its serial masked and a stand-in in its place. Before 33
  nothing asked unit 3 for a meter, so a document without the probe says nothing about
  one.
- **34** says that **every kept result in the document is from 34 on**. Home Assistant
  keeps test runs and the readings' checks under this number (`kept_firmware.py`), so an
  update of the integration that raises it starts all of them again. Before 34 they were
  kept over a new schema, and an SH's over a firmware update too, so a run in an older
  document may be from an earlier firmware than the one it names. An SG's dump also asks
  for 2582 and 13250 (`dump.SG_BANDS`).
- **35** admits **`interactive_diagnosis`** (`sungrow_modbus.interactive_diagnosis`), with a `schema` of
  its own: each interactive diagnosis step the owner ran on this firmware, from Home Assistant's
  dashboard. The owner changes one setting in the app while the step polls its
  watched registers; a step records the value typed (`typed`), the readings
  `before` and `after`, each change with its second (`changes`), its `gaps` and
  `refused` reads, how it ended (`ended_by`: done, time, cancelled, restart, lost)
  and a `verdict` worked out from them by the step's judge. The raw readings decide
  where the verdict and they disagree. Written by Home Assistant alone and only
  once a step ran, so its absence means none did. Raising the number also starts
  every house's kept results again.
- **36** admits **`read_framing`** (*Read framing*), through a module only; its
  absence is not evidence. Raising the number also starts every house's kept
  results again.
- **37** names a Sungrow pack **in the family its battery firmware string names**
  (13280, `firmware.battery`: `SBRBCU-S_...` or `SBHBCU-S_...`), where before 37 the
  filename went by register 5639's capacity alone (*The battery word*). The document's
  shape is unchanged; the number tells a reader which rule named the file. Two
  documents named `battery-sungrow` before it would be `battery-sbh250` now, and keep
  their names; `tests/test_document_filenames.py` allows the capacity-only word below
  37 only. Raising the number also starts every house's kept results again.
- **A meter probe that answered 0** names no meter in a document's filename
  (`document_label._has_meter`). The two documents named `-meter-` from such a
  0 were written at 23 and keep their names; `tests/test_document_filenames.py`
  allows that below 34 only.

## The filename

Derived from the document alone, and from nothing anybody typed except the
contributor's name and their transport answer. `document_label.label_for`
builds it, and `tests/test_document_filenames.py` holds every committed
document to the name it derives.

```
sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan
│           │            │  │    │                │              │     └ the inverter's own LAN port
│           │            │  │    │                │              └ the meter's phase registers (5741) answered
│           │            │  │    │                └ see below
│           │            │  │    └ the document's own serial_anonymized_hashed
│           │            │  └ who sent it, from --reporter
│           │            └ three phase; the wiring is only named when unusual
│           └ inverter firmware, family dropped: SAPPHIRE-H_B001.V000.P022
└ device type code 0x0E0E
```

**`model-firmware-phases-contributor-standin`, then the battery, meter,
wallbox and transport words.** Every word before the battery is there for
grouping, in the order a reader asks.

**Firmware sits next to the model because it qualifies the model and nothing
else.** Which registers a device answers moves between versions, so
`sh80rt-v112` on its own does not say what to expect and
`sh80rt-v112-b001v000p022` does. It is the *inverter* firmware of the five
recorded, because it carries a build and a patch number and so separates two
machines that share an ARM version. All five stay in the document. A
firmware that did not read leaves the word out rather than writing
`unknown`, which would sort as though it were a version.

**The identity word is the document's own `serial_anonymized_hashed`**, so
anybody holding only the published file can check that the name belongs to
it. The cost is that the filename depends on how the stand-in is written;
`test_the_filename_follows_the_stand_in_deliberately` is what fails if
that changes. It comes before everything attached, so every document from
one *machine* shares a prefix and sorts together:

```
sh10rt-v112-3p-fwitten-anon-334424-battery-none-direct-lan             a slave, read directly
sh10rt-v112-3p-fwitten-anon-334424-battery-none-winet                  the same slave, via its dongle
sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan     its master, read directly
sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-winet                the same master, via its dongle
```

The contributor name is lowercased and anything outside `a-z0-9-` becomes a
dash, because it lands in a filename in a public repository. Nothing supplied
means `anonymous`. `probe.py capabilities --label` overrides the whole name;
the diagnosis has no such flag.

A name already taken by a reading from a *different* address gets the
address tail appended — `-001-050` — or, where there is none, a number,
so two paths that derive the same name cannot silently replace each other.

### The phase word

Register 5002 reports `0` single, `1` 3P4L, or `2` 3P3L. **L is Line**, as in
a conductor — the specification glosses `3P4L` as "three-phase four-wire".

| Register 5002 | Conductors | Word |
| --- | --- | --- |
| 0 — Single | one phase and neutral | `1p` |
| 1 — 3P4L | three phases **and neutral** — an ordinary domestic supply | `3p` |
| 2 — 3P3L | three phases, **no neutral** | `3p3w` |

Only the unusual wiring is named, because only the unusual wiring changes what
a reading means. **3P3L has to be named**, and this is the register table
entry that settles it:

```
22. A-B line voltage / phase A voltage   5019  U16  0.1V
    Refer to Output type (address: 5002)
    0: phase voltage; 1: phase voltage; 2: line voltage
```

With no neutral there is no phase-to-neutral voltage to report, so on 3P3L
registers 5019-5021 carry **line** voltages — A-B, B-C, C-A — about 1.73×
higher. Same registers, different measurement; a diagnosis that did not say
so would look like a scaling bug. `w` rather than the specification's `L`,
because a lowercase L beside a digit reads as a one. The document keeps the
exact value in `output_type`.

### The transport word

The last word says how the diagnosis reached the inverter. It is in the filename
because it changes what answers (see the table above), and because the same
inverter read both ways otherwise derives the same name.

The contributor's answer decides it, because only a person knows the medium.
The menu is **numbered**, and typing the value works too. Enter gives **not
sure**, deliberately: a default is what somebody gets for pressing Enter, and
this is the one field no measurement can correct.

| Value | Means | Filename word |
| --- | --- | --- |
| `direct_lan` | the inverter's own LAN port | `direct-lan` |
| `winet_lan` | a WiNet-S or WiNet-S2 dongle, wired | `winet-lan` |
| `winet_wlan` | a WiNet-S or WiNet-S2 dongle, over WiFi | `winet-wlan` |
| `winet` | a WiNet-S or WiNet-S2 dongle, medium unknown | `winet` |
| `logger` | a Logger1000/3000 | `logger` |
| `rs485` | the inverter's RS485 port, through a Modbus gateway or server | `rs485` |
| `unsure` | not sure — **the default** | falls back to the measurement |

`unsure` overrides nothing: the measured verdict decides, so register 6100
answering still gives `direct-lan`, and a refusal gives `module`: a WiNet-S
and a Logger both refuse it, so only the owner's answer says `winet` or
`logger`. Where the measurement cannot say either, the name carries no
transport word. A document before schema 30 named a measured module `winet`,
and keeps its name. What a
reader should take from `winet-lan` against `winet-wlan` is which cable, not
any expectation that different registers answer — they do not.

**`meter` is not the transport.** It says the meter's phase registers (input
5741) answered. A WiNet-S does not forward them, so a dongle document never
says `meter`, but a cable document without a wired meter does not say it
either; only `direct-lan` says the path.

### The battery word

Every state is prefixed `battery-`, so the words sort together and read as one
field.

| Word | What was seen | What it means |
| --- | --- | --- |
| `battery-sbr096` / `battery-sbh200` / … | the module block answered at unit 200 **or** at unit 2, and the capacity matches one model of the family the battery firmware names | a Sungrow pack, and which **model** |
| `battery-sungrow` | the module block answered, capacity unreadable or matching no single model of that family | certainly Sungrow, model unclear |
| `battery-thirdparty` | battery registers answered, and **every pack unit refused** the module block (a slave inverter at unit 2 counts as a refusal there) | not a Sungrow pack |
| `battery-unknown` | battery registers answered, and a pack unit **got no answer** or was not asked | cannot be told either way |
| `battery-none` | battery registers reported the unavailable sentinel, **or all answered zero** | no battery attached — the zero case is a cluster slave, whose battery belongs to the master |
| `battery-unreadable` | the reads failed | something is wrong, and that is worth recording |

**The model, size included**, because the pack corroborates it: on an SBR096
the per-module arrays at 10765-10788 hold eight slots — eight being SBR256,
the largest there is — and exactly three are filled, three 3.2 kWh modules
for 9.6 kWh, which is what register 5639 reports (960 at 0.01 kWh). The size
is named when the capacity lands within `CAPACITY_TOLERANCE_FRACTION` of
exactly one model. Register 5639 is the source; the module arrays corroborate
it only on a direct connection, since through a WiNet-S just 10740-10751 are
forwarded. Address 10744 is not capacity: two SBR096 read 96 and 98 there
while 5639 said 960 on both.

**The model is looked for in the family the battery's firmware names**, register
13280 (`firmware.battery`, `battery.power.family_of`): `SBRBCU-S_...` is an SBR,
`SBHBCU-S_...` an SBH, read on a cable and through a dongle alike. The power
limit, the battery device's name and `doc/firmware_support.md` go by the same
word. 5639 sums the packs of a house, so a sum of two SBRs can land on an SBH's
capacity: an SBR160 beside an SBR192 reads 35.2 kWh, inside an SBH350's
tolerance, and is `battery-sungrow`. An SBH at 25.34 kWh, inside both SBH250's
and SBR256's tolerance, is `battery-sbh250`. Where 13280 did not read, the
capacity alone decides. From schema 37: a document before it was named by the
capacity alone and keeps its name, so bleughb's and WS's SBH250 are
`battery-sungrow`. The diagnosis scripts run on the pinned wheel
(*The header is the whole install*), so they name by family from the release
that carries schema 37.

**Unit 2 counts as well as unit 200.** A WiNet-S forwards the pack to unit 2
— the specification says only "the battery communication address will be the
WiNet internal forwarding address" — and so, measured, do some inverters on
their own LAN port. Unit 2 is also where a *slave* inverter lives, so the
device type code is read there too: a slave answers it and a battery does
not.

**A refusal is evidence; silence is not.** An exception response from a pack
unit is the device answering, and a lost read is the link failing to carry
the question (`.wiki/wiki/concepts/failed-read-is-not-refusal.md`).
So the pack units are read with the contention back-off (5, 20, 45 and 90
seconds, `dump.CONTENTION_BACKOFF`) before a miss is recorded, and a unit that
still got no answer, or was never asked, leaves the word at `battery-unknown`. A
Sungrow SBR160 was once named `battery-thirdparty` from a document whose pack
units were never asked. Before
schema 30 a sibling probe could not say `refused` at all, so a document from
then that says `battery-thirdparty` keeps its name and would be
`battery-unknown` today.

Capacity is only consulted once the module block has established the pack is
a Sungrow one. It is not a general signal: the reference Pylontech reports
**0** there.

`battery-none` earns a word where a missing meter does not: a hybrid inverter
is *sold* to have a battery, so its absence is information. A missing wallbox
is the overwhelming default and would only lengthen every name.

The battery's **make** cannot be derived — nothing in the specification
exposes a type, brand or manufacturer register — so it goes in `--battery`
and lands in the document as `user_inputs.battery`.

## Two documents from one machine

Several files can come from one inverter, and the reason is always the path.
The diagnosis says so when two addresses report the same serial.

* **gerd's SH8.0RT-V112**, read over its own LAN port and through its
  WiNet-S. These differ substantially: the dongle refuses the two firmware
  blocks at input 2612 and 2628, reports fields as `0` that the cable
  declares unavailable, moves the battery from unit 200 to unit 2 and reveals
  a wallbox at unit 3 that the cable cannot see.
* **fwitten's SH10RT-V112 master and slave**, each read over its own LAN port
  and through its dongle — the four names above.
* **bar12's SH10RT-20**, read at two addresses that are *both* the WiNet-S —
  its Ethernet port (`…-winet-lan`) and its WiFi (`…-winet-wlan`), on
  firmware P020. These are **identical** in everything measured, and both are
  published so that the identity is something a reader can check. Then over
  the inverter's own LAN port (`…-meter-direct-lan`) and the dongle's WiFi,
  both on P023, which differ the way gerd's do. The two WiFi readings, P020
  and P023, are a pair that differs only in firmware.
