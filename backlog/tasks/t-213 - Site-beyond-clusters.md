---
id: T-213
title: Site beyond clusters
status: Verify
assignee:
  - '@claude'
created_date: '2026-12-19T22:36:58Z'
updated_date: '2026-12-20T10:57:10Z'
field_updated_at:
  status: '2026-12-20T00:18:46.797Z'
  assignee: '2026-12-19T23:48:09.291Z'
  content: '2026-12-20T10:57:10.715Z'
labels:
  - integration
  - agent
milestone: m-4
dependencies: []
priority: medium
ordinal: 89000
workflow_history:
  - at: '2026-12-19T22:36:59Z'
    status: Ready
  - at: '2026-12-19T23:48:09Z'
    from: Go
    status: WIP
  - at: '2026-12-20T00:18:46Z'
    from: WIP
    status: Verify
requires:
  - "hands: a retrofit house in daylight on a release with this (Firetribe, #809): the Site's Load power against both inverters' power, the meter and channel 2"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Make the Site one grid meter and every generator behind it, not only a master and its slaves: a retrofitted Sungrow without a meter of its own and another make's inverter get the same sums, kWh and power flow.

Asked for by the maintainer on 2026-12-19, after https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/discussions/809 (Firetribe: an SH5.0RT without battery retrofitted beside an SH6.0RT, its output on channel 2 of a DTSU666-20 only the SH6.0RT reads).
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Investigated 2026-12-19 by reading the code, the wiki and Home Assistant 2026.12.2's entity registry; nothing was run or
built. Line references are avoided; names are what to grep for.

### What a Site becomes

**One meter owner, and every generator behind its grid meter.** Never a free set of inverters: the load and the consumption
are worked out from one meter. Two inverters with a grid meter each stay out (`doc/energy_dashboard.md`, a Sum helper).

| Role | Who | Read from |
| --- | --- | --- |
| meter owner | the cluster's master, or the one hybrid the meter is wired to | its registers |
| slave | a hybrid on Sungrow's cluster cable | its registers |
| independent | a Sungrow hybrid with no meter of its own, not in the cluster (Firetribe's SH5.0RT) | its registers |
| other | another make, or an SG | the sensors its owner names, or the meter's channel 2 |

A Site exists only with a meter owner and at least one of the rest.

### What the investigation found

1. **The arithmetic is there.** `site.py` sums members, takes the grid from the first serial and adds the others. An
   independent hybrid needs exactly a slave's treatment: load = the owner's 13008 + its AC output, and its PV and battery in
   the one energy balance. With no slaves, `slaves()` is an empty sum.
2. **What forbids it is small**: `cluster.problem` refuses a master without slaves (`cluster_no_slave`), and the dashboard
   skips a cluster with fewer than two members (`sungrow-modbus.js`, `cluster.members.length < 2`).
3. **The capability test is safe.** `write_owner.cluster_busy` holds a run off only between inverters whose 33500 reads 0xAA
   (`Capability.CLUSTER_MEMBER`); a lone inverter reads 0x55. Membership of a Site alone never makes a cluster.
   Where firmware does not answer 33500 nothing changes either.
4. **An independent hybrid makes channel 2 redundant.** Its output is read from itself, so channel 2 must then stay out of
   the sums; a clamp fitted the wrong way round no longer matters to them.
5. **A channel 2 answer is stranded today.** `cluster.async_adopt_external` moves `external_sources` to the Site but not
   `CONF_METER_CHANNEL_2`: the master keeps its corrected sensors, its page no longer shows the question
   (`options_flow_page`, the external section is hidden on a Site's member), and the Site's load leaves channel 2 out.
   A defect of the present code, fixed by step 3; worth fixing alone if this task waits long.
6. **History can move.** `async_update_entity` takes `config_entry_id`, `device_id` and `new_unique_id` together, so the rows
   of *Load power (corrected)* and *Total site PV power* can become the Site's *Load power* and *PV power* under their
   entity ids: same unit, device class and state class. Today the move deletes them (`_async_drop_unused_corrections`).
7. **Setup guesses wrong at a retrofit.** `config_flow_schemas`' role notes call the inverter with the battery "probably"
   the master and the one without it the slave: Firetribe's pair exactly. 33500 tells them apart, over a WiNet-S too, on the
   P020, P022 and P023 firmwares read; a refusal or a 0 is no answer and must not read as "not a cluster"
   (.wiki/wiki/entities/register-33500.md).

### Decisions (the maintainer, 2026-12-20: all four as recommended)

1. **When a Site is made.** Recommended: at setup where an independent inverter is named; for one hybrid with another make,
   only when its owner asks for it in *Another inverter on the same supply*. No automatic move of existing houses.
2. **The old corrected sensors.** Recommended: they stay for houses without a Site, and their rows move on the opt-in
   (finding 6). The alternative, a Site for everyone and the two sensors removed, is one way less to maintain but changes
   every such house.
3. **Words.** Recommended: *Inverter with the grid meter* for the owner where there are no slaves, *Master* where there are;
   *Other Sungrow inverters on their own* for the independent ones. The entry stays *Site* / *Anlage*.
4. **An SG as a member read from its registers.** Recommended: not now, it stays an *other* with its sensors.

### Steps

Each is one commit with its tests, and leaves existing clusters as they are.

1. **Record** (`cluster.py`, `const.py`). Add `independent: [serials]`, absent means none, so no entry migration and no minor
   version. `members()` returns all of them; a new `cluster_members()` returns master and slaves, for `write_owner` and the
   legacy slot (`options_flow_ids._async_master_s_slot`, slaves only already). `problem()`: an owner is needed, with at least
   one slave, independent or other; no inverter in two roles. `record`, `async_store`, `async_replace_others`,
   `async_check_members` (its repair names the role), `known_answer` and `devices()` follow.
2. **Sums** (`site.py`). `serials` takes the independent ones after the slaves; `slaves()` becomes everyone but the owner.
   `site_diagnosis.serials` likewise: a read-only run starts all at once, an extended one stays one after another, since one
   inverter's forced charge moves the meter the other is measured by.
3. **Channel 2 on the Site.** An *other* names a power sensor **or** "the meter's channel 2", never both, one of them at most
   on channel 2; offered where the owner has `Capability.METER_CHANNEL_2` (`_with_owned_channel_2` must keep it through the
   night from the Site's answer too). Negated as `external.py` does. It has no kWh: left out of the energy sums, and said so.
   `async_adopt_external` and `async_site_removed` carry the answer both ways. This makes `OTHER_POWER` optional: every
   reader of `one[OTHER_POWER]` changes (`others`, `devices`, `async_adopt_external`, `async_site_removed`).
4. **Flows.** Setup's question and both options pages get the independent list (`cluster_fields`); a Site's slaves are no
   longer required. The role notes use 33500 where it answered: 0x55 on both is "each on its own", and nothing is preselected.
   The single hybrid's external section gets the opt-in (decision 1).
5. **Moving the two sensors** (decision 2). Before the options move: unload the inverter's entry, hand the rows over in the
   registry, then set the Site up. A live entity still on the id makes the platform refuse the new one, so **prove the order
   first, in a test** against a real registry and recorder. Deleting the Site hands them back. A row the owner renamed or
   disabled keeps that. Never two rows for one key: where the Site has its sensor already, the old row is left and named.
   Pure movers: nothing of the YAML package's ids is touched.
6. **Dashboard** (`sungrow-modbus.js`, `site.js`, `layout.json`, `shared.js`). `cluster.devices` sends `independent`; a Site
   shows with one member and one other; role names from decision 3. An old frontend ignores the new key.
7. **Reversed clamp.** Where channel 2 is said to be a generator and reads clearly positive in daylight for a sustained time,
   say so in Repairs. Never flip the sign: a load on that clamp reads the same. Only after Firetribe's or KuzonCode's
   readings give a threshold.
8. **Docs, names, wiki.** `doc/master_slave.md` gets a retrofit section (or becomes the page on several inverters),
   `doc/energy_dashboard.md` (*Inverters that do not work together* covers only two meters), `doc/integration_options.md` and
   `strings.json` ("non-Sungrow" is wrong for a retrofit), `doc/architecture.md`'s Site decisions, `make gen`, a screenshot.

### Tests

- `test_site.py`: an independent beside an owner gives the slave's numbers; with a battery on either; owner plus one other
  and no slave; two roles for one inverter refused; an old record without `independent` unchanged.
- Channel 2: counted once; ignored when the inverter on it is a member; kept at 0 W after a restart at night; moved to the
  Site and back.
- `test_write_owner.py`: an independent (0x55) is not held off by the owner's run, a slave still is.
- `test_config_flow_topology.py`: the pair of finding 7 is not called master and slave.
- The row move with recorded history and statistics, both ways. Synthetic values only.
- `test_dashboard_strategy.py`, then a browser on two simulated inverters, and `make check`.

### What it costs

- More sources mean more gaps: no partial sums, so one sleeping inverter takes the affected sums with it, while the owner's
  own sensors stay. *Inverters counted* names it.
- A house with one Sungrow and another make gets one more device, and two load figures. Hence the opt-in.
- The record's keys keep their names (`master`, `slaves`) though the role is wider; renaming them would need a migration.

### What is not known

- Whether 13008 leaves out a retrofitted *Sungrow* on a DTSU666-20 as it leaves out KuzonCode's SolaX on an EnergyBridge,
  on an SH-RT. Ask in #809: in daylight, the same minute, both inverters' *Total active power*, the SH6.0RT's *Load power*
  and *Meter channel 2 total active power*. Step 2 rests on it for that house.
- What 33500 reads at a retrofit pair; expected 0x55 on both.

### Related tasks

T-192 (Channel 2 house load) is the single inverter's correction and stays. T-057 (Site-wide sensors) and T-176 (Site
diagnosis button) are in Verify on a real cluster through T-206 (Cluster in daylight): independent of this, but a fault found
there is fixed first. T-199 (Export limit at clusters) concerns cluster members only.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-19 CET: investigated and planned, nothing built. Next: the maintainer answers the four open decisions, and the readings asked for under 'What is not known' come from #809 (no reply is drafted or posted yet).

2026-12-20 CET: the maintainer took all four recommendations; work started in the plan's step order.

2026-12-20 01:18 CET: steps 1 to 6 and 8 are built. A Site counts a hybrid on its own (no tick in Slaves, one in *Other Sungrow hybrids on their own*), a lone hybrid gets one on request, and the two corrected sensors move to it and back with entity id and history. Departure from step 3: channel 2 is one question on the Site (not set, an inverter picked above, another inverter, a load), not a field of each other inverter; so OTHER_POWER stayed required, and a member on the clamp is never counted twice.

Verified on two simulated inverters in a real Home Assistant, set up in #809's order (corrected sensors first, then the retrofit): load 800 W and PV 5000 W before and after under the same entity ids, again after deleting the Site, and again with only the clamp and the opt-in; drawing and options page looked at in a browser. The move with recorded history and statistics is tests/test_site_history.py, the retrofit tests/test_site_retrofit.py.

Not built: step 7 (reversed clamp), which needs real readings. Open until a real house answers: whether an SH-RT's 13008 leaves the retrofit out, and what 33500 reads at such a pair.

2026-12-20 01:58 CET: committed as eb7a090 (gate green, not pushed); nothing of this task runs or is uncommitted but this note. A reply for #809 is drafted in the session's report, for the maintainer to post: it asks for both inverters' Total active power, the SH6.0RT's Load power, Meter active power and Meter channel 2 total active power with its sign, all in one sunny minute, the house's rough use, and a diagnosis of the SH5.0RT. It also asks whether 'load and corrected load read the same' (inverter 2 picked as power sensor) was seen while the SH5.0RT was producing: not explained yet. Next: the push and a release on the maintainer's word, then the answers decide step 7 and Done.

2026-12-20 07:52 CET: goes out with 0.1.78 on the maintainer's word. Next: the maintainer posts the reply for #809; the answers decide step 7 and Done.

2026-12-20 08:16 CET: the #809 reply draft is in tmp/replies.md (git-ignored), with its link; not posted, the maintainer posts it. Uncommitted: this task's notes since eb7a090.

2026-12-20 08:38 CET: session closed. 0.1.78 with this is published; the #809 draft in tmp/replies.md names it and links the guide's example, and is not posted yet. Next: the maintainer posts it; the answers decide step 7 and Done.

2026-12-20 11:58 CET: Firetribe runs 0.1.78's Site with both inverters (picture on #786), with almost no sun. Fixed since, in 0.1.79: the grid's and the battery's arrows, and the inverters' names on the Site's Diagnosis. The #809 reply is not posted and no longer among the drafts. Next: the maintainer says whether to ask there for one sunny minute's readings (listed in the note of 01:58, plus the Site's house load); the answers decide step 7 and Done.
<!-- SECTION:NOTES:END -->
