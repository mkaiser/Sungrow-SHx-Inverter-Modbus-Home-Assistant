Todo.md contains only what is still to do (forward looking), one sentence an
item, with its plan and its requirements. What belongs here, what belongs in a
plan under [`plans/`](plans/), and how items are numbered:
[`workflow.md`](workflow.md). Revising this file follows
[`.claude/skills/todo-housekeeping/SKILL.md`](.claude/skills/todo-housekeeping/SKILL.md)
(`/todo-housekeeping`). It has more than one writer: read it from disk and
change only your part (`AGENTS.md`).

**Next free item number: T124.** Numbers are minted in order, never reused and
never renumbered; a removed item retires its number.

Sections: **Incoming items by maintainer** (a holding area, taken in when
they ask), **Next steps** (startable now, in priority order), **Open
decisions** (for the maintainer; nothing is built on them until answered),
**Planned tests** (hardware runs with a date), **Blockers** (waiting on
hardware, daylight or a contributor), **Release**, **Future work** (wanted,
not scheduled). Next steps and blockers are grouped by device: Inverter,
Battery, Wallbox, Logger, iHomeManager, and Integration and tooling.

# Incoming items by maintainer

A holding area, not a queue: taken in only when the maintainer asks
([`workflow.md`](workflow.md)). An entry is numbered **I1**, **I2** ... to be addressed by; next: **I5**.

# Next steps

## Inverter

Nothing can start now (T072, T090).

## Battery

Nothing can start now (T038, T064, T112).

## Wallbox

**T123. Tell a managed wallbox by register 33539** (the inverter's *Charger access port*: 85 Off, 161/162 a port) in `has_wallbox` and the management inference, ahead of the behaviour-based guess; behind a WiNet-S, unit 3 answering says the same ([register 33539](.wiki/wiki/entities/register-33539.md), [the plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), 2026-11-29 row).
*Unblocked by*: nothing; measured at gerd's, 85 in three diagnoses without a wallbox.

**T095. Make the capability test ignore a wallbox's session energy falling in the test's own stop and start**
-- [plan](plans/capability-test/T095-wallbox-session-energy-fall.md).
*Needs*: gerd's Home Assistant history, to match the two falls of 2026-11-25 to the test's stop by time.

## Logger

Nothing can start now (T041).

## iHomeManager

Nothing can start now (T005, T006, T042).

## Integration and tooling

**T117. Record every device read-only until stopped, and carry the recording in the diagnosis document** --
[plan](plans/integration/T117-recording.md).
*Needs*: a preview release, then the maintainer's go for the asks (devices-wanted rows 2, 4, 9; #786).

**T118. Build one capability-test engine for devices whose controls a protocol document describes** --
[plan](plans/capability-test/T118-documented-device-engine.md).
*Needs*: T117, and the maintainer's review of its restore, as T101.

**T101. Make the capability test's restore impossible to cut short** (hard constraint) --
[plan](plans/capability-test/T101-restore-cut-short.md).
*Needs*: the maintainer's review of each change.

**T115. Write back what fits when Home Assistant shuts down during a capability test** (hard constraint) --
[plan](plans/capability-test/T115-restore-in-a-shutdown.md).
*Needs*: the maintainer's call, beside T101.

**T102. Make 13074's scale probe restore 13087 on every path** (hard constraint) --
[plan](plans/capability-test/T102-export-scale-probe-restore.md).
*Needs*: the maintainer's review, as T101.

**T094. Make the forced-charge check answer "could not tell" when the battery is already charging** --
[plan](plans/capability-test/T094-forced-charge-already-charging.md).

**T105. Keep other owners' addresses out of what is published** --
[plan](plans/integration/T105-addresses-out-of-published.md).
*Needs*: the maintainer's read of `ALLOWED` in `tests/test_no_real_addresses.py`; the guard and the summary fix are in.

**T106. Correct the user-visible texts that the code contradicts** --
[plan](plans/integration/T106-texts-the-code-contradicts.md).
*Needs*: the maintainer's leave to edit those keys in `strings.json`.

**T055. Finish the integration's own dashboard** -- [plan](plans/T055-generated-dashboard.md).
*Needs*: the maintainer's look, and gerd's verdict on replacing his two hand-made dashboards.

**T091. Ask #797's reporter to confirm *Daily consumed energy*'s `last_reset`** --
[plan](plans/integration/T091-daily-consumed-last-reset.md).
*Needs*: the maintainer's go to post on
[#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797).

**T107. Fix the dev and release scripts the code review found wrong** --
[plan](plans/integration/T107-tooling-fixes.md).

**T108. Restructure what the code review named, with no behaviour change** --
[plan](plans/integration/T108-structure.md).

**T113. Measure `config_flow.py`'s test coverage** and confirm or correct the 97 % in `quality_scale.yaml`'s
`config-flow-test-coverage`.

**T114. Check which questions the diagnosis asks a wallbox, Logger or iHomeManager at its own address**, and
correct whichever of `sungrow_diagnosis.py` and `.claude/skills/run-diagnosis/SKILL.md` is wrong.

# Open decisions

Nothing is built on these until the maintainer answers them.

**T021. Are the entity names final?** A rename after the release diverges new installs from existing ids, so it
is cheap only until then. *Reads*: `doc/entity_names.md`, `plans/_gen_text_translation_review.md`; a new name goes
under `NAME_DISCUSSION` in `scripts/generate/tables/naming.py`.

**T079. What does Standby at the capability test's deadline mean, after a night restart on an empty pack?** --
[plan](plans/capability-test/T079-night-restart-on-empty-pack.md).

**T109. How should an entry with no stored legacy slot be read?** (hard constraint) --
[plan](plans/migration/T109-entry-without-stored-slot.md).

**T110. Should a capability test run whose transport is unknown be kept?** --
[plan](plans/capability-test/T110-runs-with-unknown-transport.md).

**T074. Should the integration repair the Energy dashboard's sums after a long gap itself?** --
[plan](plans/migration/T074-energy-sums-after-a-gap.md).

**T081. Should the included cards be kept current by a weekly bump pull request, with their author credited?** --
[plan](plans/T081-included-cards-updates-and-credit.md).
*Needs*: *Allow GitHub Actions to create pull requests* switched on, once agreed.

**T023. Should a battery or wallbox be looked for again while an entry runs?** Looking again costs sessions on an
inverter that grants few (`dynamic-devices` on the quality scale).

**T024. Which entities should start disabled?** Only entities the YAML package never had can qualify
(`entity-disabled-by-default` on the quality scale).

**T014. What should a fresh entry show where no capability test has run?** --
[plan](plans/capability-test/T014-fresh-entry-wording.md).

**T065. Whom should the README's *Acknowledgements* name among the people who answer others' questions?**
`gh` can rank who replied most, not who replied well.

**T111. Should the other owners' addresses still in the history of `tests/`, `doc/` and `.claude/skills/` be
rewritten out of it?**

# Planned tests

Hardware runs with a date. Removed once run and ingested.

None scheduled. The instance and owner settings at the maintainer's SH10RT:
`maintainer_instance` in [`doc/development.yaml`](doc/development.yaml).

# Blockers

Each waits on something outside this repository. A measurement the diagnosis
takes is asked for in `device-diagnosis/devices-wanted.md`'s table, never from
a named person.

## Inverter

**T072. Find out why the daily import (13036) stays at 0 at night on an SH6.0RS** --
[plan](plans/inverter/T072-daily-import-stuck-at-night.md).
*Unblocked by*: a morning diagnosis download from an RS house that ran the integration overnight
([#797](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/797)).

**T090. Find which firmware and models support the site import limit** --
[plan](plans/T090-import-limit-support.md).
*Unblocked by*: owners' diagnoses (an SH-T, another SH-RS, a lone 01011.95.03, a second cluster), and the daylight
cap at fwitten, which the maintainer deferred.

**T026. Confirm 13074's scale on P071, an SBH on a direct link, and 13018 / 33149-33150 on a second SH-T** --
[plan](plans/T026-sh-t-through-a-dongle.md).
*Unblocked by*: an SH15T or SH10T owner running one capability test (`--enable-export-limit`) while the house
exports.

**T080. Give P071 the 1:1 export-limit fallback** ([register 13074](.wiki/wiki/entities/register-13074.md)) --
[plan](plans/T026-sh-t-through-a-dongle.md).
*Unblocked by*: T026's run confirming that P071 stores the word as handed.

**T063. Confirm forced startup (13017) on an SH-T** ([register 13017](.wiki/wiki/entities/register-13017.md)) --
[plan](plans/T063-forced-startup.md).
*Unblocked by*: a watched run after dark at an SH-T house (P071), in low-SoC standby.

**T028. See the fault words during a real fault.**
*Unblocked by*: a reading during a real grid or battery fault, and the battery words through a dongle.

**T029. Decide whether the meter phase voltage and current (5741-5746) need reading on their own on dongle
houses** (closed #756; `layout.py` changes only on measurement).
*Unblocked by*: a diagnosis from an affected owner.

**T030. Settle the T-series energy counters** -- [plan](plans/inverter/T030-t-series-energy-counters.md).
*Unblocked by*: a second T diagnosis, ideally on a cable.

**T031. Settle what an SG reads and whether its power limitation (holding 5007-5008) may be written**
([SG-RS](.wiki/wiki/entities/device-sg-rs.md)).
*Unblocked by*: an SG recording across a sunny day (T117) and the SG's capability test (T119).

**T119. Test the SG's start/stop and power limitation from SG protocol V1.1.58** --
[plan](plans/inverter/T119-sg-capability-test.md).
*Unblocked by*: a preview release with it, then an SG owner's run in daylight.

**T033. Verify `MPPT_COUNTS` for SGs beyond the SG5.0RS and SG10RT.**
*Unblocked by*: a daylight diagnosis or a recording (T117) of any other SG, nicklas-la's SG15RT included
(devices-wanted, row 9).

**T034. Extend the PV cut (31211) beyond its four confirmed firmwares, and learn whether a cut survives** --
[plan](plans/inverter/T034-pv-cut-beyond-four-firmwares.md).
*Unblocked by*: a capability test on one of the listed firmwares; one evening's watch on a confirmed device.

**T035. Find out what register 13080 counts**
([the query](.wiki/wiki/queries/what-do-the-v1-1-17-only-registers-read.md)); nothing reads or writes it until then.
*Unblocked by*: two reads of it a minute apart at ra1k_0's SH20T.

**T046. Decide *Battery power*'s fallback where 5214 is refused** --
[plan](plans/inverter/T046-battery-power-where-5214-is-refused.md).
*Unblocked by*: a diagnosis from a house whose inverter refuses 5214.

## Battery

**T038. Read the SBH's per-module arrays.**
*Unblocked by*: the SBH register document.

**T064. Check whether the start thresholds' 1000 W maximum is the right judgement** (the inverter does not enforce
it).
*Unblocked by*: a watched hour at a house setting a threshold above the battery's maximum charging power.

**T112. Stop filing a lost answer at unit 2 as a battery pack** --
[plan](plans/battery/T112-lost-answer-at-unit-2.md).
*Unblocked by*: a diagnosis recording what a pack at unit 2 answers to 5000 through a WiNet-S.

## Wallbox

**T116. Find out why one-phase surplus charging at gerd's ends after 10-30 s, and what a plug-in does in PV
surplus** ([the source](.wiki/wiki/sources/gerd-wallbox-2026-11-24-summary.md)).
*Unblocked by*: a brighter day there, over 3 kW of surplus with the battery nearly full, and someone at the car.

**T003. Finish controlling the wallbox: the user-defined window, scheduled charging (162) and a standalone
wallbox** -- [plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), sections 10 and 11.
*Unblocked by*: a standalone wallbox's capability test (T040), and the maintainer's decision on the controls.

**T020. Measure the standalone inference on a standalone wallbox** --
[plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), section 1.
*Unblocked by*: a standalone wallbox (T040).

**T039. Settle whether 21308/21310 are signed, name inputs 21313 and 21365, and see 21267 across a restart** --
[plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), section 7.
*Unblocked by*: a wallbox seen charging negative or past 32.7 kW.

**T040. Settle whether 21211-21214 identify the unit, from a second wallbox's diagnosis** --
[plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), section 6.
*Unblocked by*: the masking publishing a stand-in per masked block, plus a terminal diagnosis carrying those blocks.

**T004. Decide whether the wallbox's settings (21298, 21299, 21313) may be written as entities** --
[plan](plans/T003-T004-T020-T039-T040-T059-wallbox.md), section 12.
*Unblocked by*: the standalone wallbox of T003.

## Logger

**T041. Ingest a first Sungrow Logger diagnosis, which unblocks Logger entities** (#786) --
[plan](plans/T041-first-logger-diagnosis.md).
*Unblocked by*: a contributor with a Logger1000/3000/4000.

**T121. Test the Logger's power ratio and sub-array on/off from its protocol 1.0.2.9** --
[plan](plans/integration/T121-logger-capability-test.md).
*Unblocked by*: T118, and a Logger recording first (T117).

## iHomeManager

**T042. Ingest a second iHomeManager diagnosis**, which decides T006 and whether 4358-4362 are U32 (#786).
*Unblocked by*: a second unit, ideally single phase, on other firmware or with a PROD.CT.

**T005. See an iHomeManager entry in a real Home Assistant**, and how many connections a unit takes at once.
*Unblocked by*: an iHomeManager owner running the preview.

**T120. Test the iHomeManager's limitations, forced charge and start/stop from its protocol V1.0.2** --
[plan](plans/integration/T120-ihomemanager-capability-test.md).
*Unblocked by*: T118, and an iHomeManager recording (T117).

**T006. Map the iHomeManager fields left out of its entities** --
[plan](plans/T006-ihomemanager-unmeasured-fields.md).
*Unblocked by*: T042.

## Integration and tooling

**T043. See DHCP discovery find an inverter at one house** -- [plan](plans/T043-mdns-and-dhcp-discovery.md).
*Unblocked by*: a diagnosis (schema 29 or later) from a house whose inverter port takes its address by DHCP.

**T044. Confirm the capability test's restore through a WiNet-S on hardware** --
[plan](plans/capability-test/T044-restore-through-winet-s.md).
*Unblocked by*: a dongle-only run at gerd's with the battery above 30 % and a cable read after it.

**T045. Find out whether writing 33213 drops the link at peter_sm's because of the register or the house**
([the query](.wiki/wiki/queries/does-writing-33213-drop-the-link-at-peter-sm.md)); no code changes before the run.
*Unblocked by*: one run there with `--charge-window` only, then a single write of 33213's held value.

# Release

The maintainer targets a stable release in **December 2026** (said 2026-11-06); the whole of it is one plan:
[`plans/T047-T053-release.md`](plans/T047-T053-release.md).

**T047. Merge into `main`**, after which `main` takes pull requests only, with CI as the gate.
*Needs*: the brand in `home-assistant/brands`, and the `proper-ha-integration` links moved to `main`.

**T068. Leave `modbus_sungrow.yaml` on the new `main` as a comments-only pointer, and today's `main` as
`archive/2026-legacy`**. *Needs*: T047.

**T067. Add the `config_flow_start` badge beside the install instructions on `main`**. *Needs*: T047.

**T048. Submit to the HACS catalog**. *Needs*: one full (non-pre) GitHub release, and "(preview)" dropped from the
name on `main`.

**T049. Screenshot *Add from link* for `doc/installing_a_preview.md`**. *Needs*: `make marketplace`.

**T050. Verify the migration against the production database at real scale, or decide to go without**.
*Needs*: a copy of the maintainer's instance files, or an IPv4 route to it.

**T051. Point the YAML track's documentation at the integration's ordinary install**. *Needs*: the release.

**T052. Hand the preview channel's users over to the release**. *Needs*: the maintainer's decision on keeping the
mirror running after it.

**T053. Deprecate and retire the YAML package**. *Needs*: parity, the merge, and the HACS default store.

# Future work

Wanted, not scheduled.

**T056. Learn what a house without a meter reads in the Energy dashboard help** --
[plan](plans/T056-energy-dashboard-help.md). *Needs*: one such house.

**T057. Site-wide sensors for several inverters** -- [plan](plans/T057-site-wide-sensors.md).
*Needs*: users asking for them; today the answer is documented helpers.

**T058. Decide what the integration does for the databases outside Home Assistant when an entity id changes** --
[plan](plans/T058-renames-outside-home-assistant.md).

**T084. Migrate gerd's installation cleanly from the YAML package's history** --
[plan](plans/migration/T084-clean-migration-at-gerd.md). *Needs*: a full backup and his consent.

**T085. Find how the RAK module's web page is reached, and with which documented login.**
*Needs*: a house with one, and the maintainer's word before any login is tried.

**T060. Watch evcc drive a Sungrow through Home Assistant**, following [the guide](doc/evcc.md) --
[plan](plans/T060-evcc-integration.md).
*Needs*: evcc at gerd's with a car, and `verifybatterymodes` on the maintainer's SH10RT.

**T099. Decide whether the forced-charge window's 300 W floor should follow the battery's headroom**
(`src/sungrow_modbus/capability_test/effects.py`).

**T093. Plan the battery under a dynamic tariff with EMHASS beside evcc** -- [plan](plans/T093-emhass.md).
*Needs*: a house with a dynamic tariff whose owner wants it; T060.

## T061. Recurrent: new diagnoses to ingest (daily, after noon)

Every day after noon, read the general diagnosis thread
([#786](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/786))
and any issue a diagnosis was posted to since the last check. Comments older than
the last check are done; read only what is newer. Ingest each new
diagnosis as `.wiki/AGENTS.md` describes (raw file, source page, entity pages,
index, log), and name the contributor (without `@`) and the issue number in
the commit; a diagnosis signed `anonymous` stays unnamed. Then move the date
below on.

```bash
gh issue list -s all --search "updated:>=2026-11-28T10:38:00Z" -L 50
gh api 'repos/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/comments?since=2026-11-28T10:38:00Z&per_page=100' \
  -q '.[] | "\(.issue_url | split("/") | last) \(.user.login) \(.created_at)"'
```

Last checked **2026-11-28 10:38 UTC**: nicklas-la's SG15RT (#786, at night under snow) is ingested; the maintainer
asked there for a continuous run and the house's string and MPPT count, which settle T033 for the SG15RT. Firetribe's
question about updates during a run is answered.
Maximo101's
**AC22E-01** was not ingested: the 0.1.0a44 download carried `"diagnosis": null`. Since 0.1.0a45 a wallbox entry's download
reads the wallbox on the spot, so **Download diagnostics on a current version is worth asking that house for**.

## T062. Recurrent: llmwiki upstream check (every 6 weeks, next: 2026-12-10)

The wiki follows `@llmwiki/core` **0.1.2** (microsoft/llmwiki at `e09126f`).
Check upstream for changes to the index, log or frontmatter format
(`packages/core/src/init.ts`, `lint.ts`, `index-ops.ts`, `log.ts`) and to its
lint rules. If something changed, update `tests/test_wiki.py` and
`.wiki/AGENTS.md` together, and bump the version named in both and in
`.wiki/wiki/log.md`. Then move the date above six weeks on.
