---
type: entity
title: Register 13074 (export power limit)
tags: [register, holding, export-limit, write-scale]
created: '2026-10-29'
---

# Register 13074 (export power limit)

Holding register 13074, the export power limit. It **reads** in watts, which
agrees with its 10000 W maximum from register 5623. **Its write scale is per
device**, because it follows the firmware, and the firmware moves under an
entry.

## The two behaviours

| Firmware | A written word is | Measured at |
| --- | --- | --- |
| every B001 measured: [P020](firmware-sapphire-h-b001-v000-p020.md), [P022](firmware-sapphire-h-b001-v000-p022.md), [P023](firmware-sapphire-h-b001-v000-p023.md) | **multiplied by ten** before the range check | [mkaiser](installation-mkaiser.md), [bar12](installation-bar12.md), [gerd](installation-gerd.md), [peter-sm](installation-peter-sm.md), [fwitten](installation-fwitten.md) since P023; [firetribe](installation-firetribe.md)'s **6 kW** SH6.0RT-V112 ([readback](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md), and a watched 1250 W cap: export 2328.5 → 1134.5 W, [third reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-3-summary.md)); [anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md) on P023 (probe refused held 10000 W, readback 600 W, watched 1250 W cap: export 2502.5 → 1243.5 W) |
| [P023](firmware-sapphire-h-b001-v000-p023.md), a 5 kW SH5.0RT-V112 on `.95.14` | **multiplied by ten**: the probe was refused, and 600 W read back as 600, where 0.1 % of the 5000 W rating would read 300 | [mahagon](installation-mahagon.md), cable ([second reading](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md)) |
| [PEARL-H_B000.V000.P071](firmware-pearl-h-b000-v000-p071.md) (SH-T) | stored as handed: word 600 read back as 600 over RS485, and a watched word of 125 held 106.5 W | [oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md), without a module; [GalKar](installation-galkar.md), through a WiNet-S |
| [PEARL-H_B000.V000.P067](firmware-pearl-h-b000-v000-p067.md) (SH-T) | stored as handed, **watched**: a 1250 W cap held export at 1225 W by day and 1251 W in the evening, after the held 15000 W written back had been accepted where ten times it is above the maximum | [Mike Grant](installation-mike-grant.md), through a WiNet-S2 ([the probe](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-summary.md), [the cap](../sources/sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-6-summary.md)) |
| [PEARL-H_B001.V001.P041](firmware-pearl-h-b001-v001-p041.md) (SH10T) | stored as handed: the held 8200 W written back was accepted, ten times it is above the 10000 W maximum; the effect not watched (no export at 13.8 %) | [Omar](installation-omar.md), through a WiNet-S2: the probe's acceptance ([the diagnosis](../sources/sh10t-b001v001p041-3p-omar-anon-609050-battery-sbh100-direct-lan-summary.md)) |
| [PEARL-H_B001.V001.P038](firmware-pearl-h-b001-v001-p038.md) (SH10T) | **unmeasured**: the house holds 0 W, so the probe has no word to ask with, and leg B's "wrong slope" is the run's own division by ten read back through a WiNet-S2 | [BiergitKraft](installation-biergitkraft.md) ([the diagnosis](../sources/sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2-summary.md)) |
| [PEARL-H_B000.V000.P073](firmware-pearl-h-b000-v000-p073.md) (SH25T) | stored as handed, **by the integration's own write**: 10600 W asked, word 1060 sent by the divide-by-ten fallback, 1060 held -- with feed-in limitation **off** (#817) | [WS](installation-ws.md), through a WiNet-S2 ([the diagnosis](../sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md)) |
| [PEARL-H_B000.V000.P069](firmware-pearl-h-b000-v000-p069.md) (SH15T) | stored as handed: the capability test's probe wrote the held 15000 W back and it was accepted, where 150000 W would be refused | [jusmop](installation-jusmop.md), through a WiNet-S ([the diagnosis](../sources/sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-summary.md)) |
| [PEARL-H_01011.01.30](firmware-pearl-h-01011-01-30.md) (SH15T, no 13250) | stored as handed: the capability test's probe wrote the held 15000 W back and it was accepted, where 150000 W would be refused | an anonymous SH15T, over RS485 through a Modbus server ([the diagnosis](../sources/sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)) |
| [PEARL-H_01011.01.31](firmware-pearl-h-01011-01-31.md) (SH15T, no 13250) | stored as handed: the capability test's probe wrote the held 15000 W back and it was accepted, where 150000 W would be refused | [brucesm](installation-brucesm.md), through a WiNet-S ([the diagnosis](../sources/sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan-summary.md)) |
| [PEARL-H_B000.V000.P073](firmware-pearl-h-b000-v000-p073.md) (SH15T, over RS485) | stored as handed: the probe wrote the held 15000 W back and it was accepted, and 1500 W read back 1500; **13088 at 99 % moved it to 14850 W** | the same SH15T after its update ([the diagnosis](../sources/sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan-summary.md)) |
| [BARITE-H_B001.V001.P021](firmware-barite-h-b001-v001-p021.md) (MG6RL; keyed by its 2582, `BARITE-H_01011.01.21`, as its 13250 reads empty through the dongle) | stored as handed: the probe wrote the held 6000 W back and it was accepted, where 60000 W is above the maximum; a 1250 W cap held export at 1250 W | an anonymous MG6RL, through a WiNet-S2 ([the probe](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-2-summary.md), [the cap](../sources/mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3-summary.md)) |
| [01011.95.03](firmware-sapphire-h-01011-95-03.md) | stored as handed | [fwitten](installation-fwitten.md) before P023 |
| [01011.51.04](firmware-sapphire-h-01011-51-04.md) | stored as handed: the held 10000 accepted written back, 600 read back 600 over the cable | [JP](../sources/sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-summary.md) |
| 01011.95.07 (SH10RT) | stored as handed, **by the owner's report only**: the integration's probe accepted the held word and stored 1 (#802, a comment of 2026-12-06); no document | the [anonymous SH10RT](../sources/sh10rt-b001v000p023-3p-anonymous-anon-725337-battery-unknown-meter-direct-lan-summary.md) before P023 |
| [SUNSTONE-H_B000.V002.P065](firmware-sunstone-h-b000-v002-p065.md) (SH-RS) | stored as handed | [Jam3s97](installation-jam3s97.md), through a WiNet-S: the probe's acceptance |
| [SUNSTONE-H_B000.V002.P057](firmware-sunstone-h-b000-v002-p057.md) (SH-RS) | stored as handed | [bleughb](installation-bleughb.md), through a WiNet-S: the probe's acceptance |
| [SUNSTONE-H_B000.V001.P070](firmware-sunstone-h-b000-v001-p070.md) (SH-RS) | stored as handed | [adelin](installation-adelin.md), through a WiNet-S: the probe's acceptance |
| [SUNSTONE-H_B000.V001.P066](firmware-sunstone-h-b000-v001-p066.md) (SH-RS) | stored as handed | [icefest](installation-icefest.md), over RS485 and through a WiNet-S: the probe's acceptance |

On the times-ten firmware, a plain write sets ten times what was asked, or
it is refused with 0x04 when ten times the value is out of range. fwitten's
SH10RT-V112 pair answered 1:1 on 01011.95.03, and times ten on P023, cable
and dongle alike. So it is the firmware, not the model -- and swo14's two
**SH10RT-20s** on 01011.95.03 answer 1:1 as well, which is the same version on
a different model, through a Modbus proxy. On the SH-RS, P065 stores as handed;
[P068](firmware-sunstone-h-b000-v001-p068.md) is unmeasured, so the integration's per-device
probe, not a family rule, is what keeps an RS right.

**Ten watts, not 0.1 % of the rating**: at firetribe, 6000 W rated, word 60 read back 600 W, where 0.1 % would read 360
([second reading](../sources/sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2-summary.md)). gerd's 8 kW
on P022 reads 600 for the same word too ([readback](../sources/sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4-summary.md)). At 10 kW the two coincide.

**swo14 answered 1:1 again on 2026-11-24**, both inverters ([host](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3-summary.md),
[slave](../sources/sh10rt-20-3p-swo14-anon-256171-battery-none-direct-lan-summary.md)). A later run there skipped the established readback, so it did not lift the
mode, asked no scale and divided by ten: its export check wrote 125 for 1250 W, and that verdict says
nothing about the register. The test now lifts the mode for the probe alone ([host](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)), and asks the scale whenever the readback did not, left out as established or as futile alike (`capability_test/readback.py`, `_readback`).
No house has run that yet. Through a WiNet-S the probe may still read 13087 as off from the dongle's cache
after the lift and decline, and then the limit is not written there at all; unmeasured.

**At a cluster master the limit is not shown to work under a manufactured discharge, and held the one PV export it
was tried on.** Export before, during and after, in W:

| Master | Firmware | Export made by | Cap | Export |
| --- | --- | --- | --- | --- |
| [swo14](installation-swo14.md) ([first run](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-3-summary.md)) | 01011.95.03 | PV | 1250 | 7641.5 / **1162** / 6117: held, though the verdict is "could not tell" for the drift after |
| swo14 ([second](../sources/sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4-summary.md)) | 01011.95.03 | discharge | 125, by the run's own division | 3748 / 3496.5 / 3703: not held |
| [fwitten](installation-fwitten.md) ([the run](../sources/sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan-2-summary.md)) | P023 | discharge | 1250 | 5533.5 / 4281.5 / 5813: fell, not to the cap |
| [ulfben](installation-ulfben.md) ([the run](../sources/sh10rt-v112-b001v000p023-3p-ulfben-anon-357035-battery-sbr256-meter-direct-lan-summary.md)) | P023 | discharge | 1250 | 2539.5 / 2540.5 / 2531.5: nothing |

**On PV export it has been watched at three houses in all**, none an SH-RT on B001: swo14 above, and the SH-Ts of
[Mike Grant](installation-mike-grant.md) (1225 W for 1250 W) and [GalKar](installation-galkar.md) (106.5 W for a word of
125). Every other run discharged the battery for its export.

Single inverters held it under a manufactured discharge ([bar12](installation-bar12.md),
[peter-sm](installation-peter-sm.md)). Whether the cluster is why is not measured, nor is a P023 cluster exporting
from PV, nor any slave's effect. Until one is, a cluster member gets the reading and no control (below).

**Only while feed-in limitation (13087) is on.** With it off, the register
ignores writes on B001: no exception, no change. That is most houses.
**Not on the SH-T's P073**: there it stored a write with 13087 at 0x55
([WS](../sources/sh25t-b000v000p073-3p-ws-anon-059902-battery-sungrow-winet-lan-summary.md)), where the probe declines
to ask, so the integration's former divide-by-ten fallback set a tenth of the limit asked for (#817). With the
limitation off an unmeasured firmware is now written as handed: B001 ignores it, P073 stores it right.

**Register 13088, the feed-in ratio, may be the way around the factor.** It holds the same limit as a share of
13074's maximum (5623), takes precedence by V1.1.17 (`raw/hybrid-protocol-v1-1-17.md`), and on P023 follows a 13074 write. The capability
test's *feed-in ratio write* (`src/sungrow_modbus/capability_test/writepath.py`) writes it once, only where the run measured
13074's factor, and puts 13088, 13074 and 13087 back in that order (`restore.restore_order`). On **P023**, over the
cable, a written 99 % moved 13074 at once: 10000 to 9900 W at [peter-sm](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-914778-battery-sbr160-meter-direct-lan-3-summary.md), and 6020 to 5950 W at
[mahagon](../sources/sh50rt-v112-b001v000p023-3p-mahagon-anon-111870-battery-sbr096-meter-direct-lan-2-summary.md)'s 5 kW inverter, whose maximum is 6020 W. 13074 keeps steps of 10 W and 13088 is read
back from it, so there it returned 98.8 %. Read only, an anonymous SH10RT-V112 on P023 whose maximum is **18000 W**
held 16000 W with 13088 at 88.8 %, a share of that maximum again
([the reading](../sources/sh10rt-v112-b001v000p023-3p-anonymous-anon-376457-battery-sbr128-meter-direct-lan-summary.md)):
the maximum is not the rating even at 10 kW. On **P069** a WiNet-S answered 99.0 % and 14850 of 15000 W ([jusmop](../sources/sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan-summary.md)),
which may be its cache. On **P071**, over RS485, 69.8 % written read back 69.8 % and 13074 went from 17900 W to
20890 W, 69.8 % of its 29920 W maximum ([oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485-summary.md)): the first SH-T, and the first firmware that stores 13074 as
handed. Every other firmware is unmeasured.

**A second dongle echoes a forwarded word, so an echo is not a measurement.** At
[bigz2012](installation-bigz2012.md)'s SH10RS on
[P067](firmware-sunstone-h-b000-v002-p067.md) the capability test wrote word 60 for 600 W with
feed-in limitation off, and the WiNet-S2 reported 60 back -- the same pattern that was kept open
below as possible evidence that P071 stores the word as handed
([the diagnosis](../sources/sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan-summary.md)).
Two dongles, two firmware families, one behaviour: a cache answering with the word it forwarded
explains both, where "the register took it" would have to be true of both firmwares at once. An
echo therefore says nothing about P071, whose watched limit (below) does. On P067 itself the write
scale is **unmeasured**: the owner reports 1:1 in watts, which is a report, and a probe needs the
mode on.

**SH-T on [P071](firmware-pearl-h-b000-v000-p071.md): stored as handed.** Over RS485 at
[oliver-graf](../sources/sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-direct-lan-2-summary.md) the probe's 17900 was accepted, where ten times it is above the 29920 W maximum, and 600 read back as 600. At
[GalKar](installation-galkar.md), exporting 2539 W, the run asked for 1250 W, could not ask the probe (the
read of 13074 was refused), wrote word 125, and export held at 106.5 W (MAD 36.5) and came back to
2528 W ([second reading](../sources/sh15t-b000v000p071-3p-galkar-anon-301953-battery-sbh150-winet-lan-2-summary.md)). What the inverter did is the evidence a dongle cannot spoil. Not settled: the
register was not read back, and 13088 read 0.5 % of 15000 W (75 W), where 125 W is 0.8 %; times ten would
read 8.3 % and hold 1250 W. **Where the probe cannot answer**, as at
GalKar's holding 0 W, the integration writes at the factor measured on that exact firmware
(`export_scale.WRITE_SCALE_ON_FIRMWARE`, every firmware in the table above but the ones by report or unmeasured), as
handed while feed-in limitation is off, and otherwise refuses the write rather than guess
(`export_scale.fallback`). Before this, at
[ra1k-0](installation-ra1k-0.md) the register held 20000 W, its maximum, and
ten times that wraps to 3392 W in sixteen bits, inside the bounds, so the
probe had no word that changes nothing on both firmwares. The capability test then
wrote word 60 for 600 W with feed-in limitation off, and the WiNet-S reported
60 back, where B001 would have kept its old value. **This contradicts "ignores
writes" for P071 if the register really took it**, and would mean P071 stores
the word as handed, which the watched
limit above now agrees with, though a dongle may equally report the word it forwarded.

## How the code carries it

- **The field is plain**: `export_power_limit` in `src/sungrow_modbus/hybrid_inverter/registers.py` reads watts and
  carries no write scale, because none is right at every house. Nothing writes the limit through it: the number
  entity and the capability test send the raw word at a factor (`export_scale.word_for`), and
  `tests/test_write_safety.py` holds the field and the two words apart.
- **A factor is never guessed.** It is the probe's answer, else the one measured on the exact firmware
  (`export_scale.WRITE_SCALE_ON_FIRMWARE`, each key held to this page by `tests/test_export_scale.py`), else, for
  the number entity, the word as handed while feed-in limitation is off (`export_scale.fallback`), else no write.
- **`sungrow_modbus.hybrid_inverter.export_scale` asks the inverter** with one
  write that changes nothing on either firmware. It writes the held word back
  when ten times that word would be out of range, or a tenth of it when that
  tenth is below the minimum. The answer is the **refusal**, which survives a
  dongle's stale readback -- but a WiNet-S other clients poll also answers
  0x04 when busy ([measured](../queries/does-a-busy-winet-s-refuse-with-0x04.md)),
  so a refusal is believed only after three asks, each followed by a read
  that answers; an acceptance is believed at once. Where no such word
  exists, such as at 0 W, the number's own write asks with the limit wanted, if ten times that is out of range: stored
  as handed it is set, multiplied it is refused (`choose_target`). For a new limit of a tenth of the maximum or less it
  declines. With
  feed-in limitation off, it needs leave to lift the mode.
  `tests/test_export_scale.py` sweeps both firmwares and asserts that the
  register never moves. From a terminal,
  `device-diagnosis/scripts/python/sungrow_capability_test.py --export-scale`
  asks it and does nothing else. With `--merge-into <document>` it adds the
  `export_scale` block to a diagnosis, and a full capability test run then
  writes 13074 at the factor the probe answered.
- A cluster member ([register 33500](register-33500.md) = 0xAA) gets the sensor *Feed-in limit* in place of the number:
  `withheld_by` on the number, `shown_under` on the sensor (`custom_components/sungrow_modbus/entity.py`,
  `tests/test_export_limit_at_clusters.py`). The capability test measures the limit there all the same, as two checks
  (`coverage.EXPORT_PV`, `coverage.EXPORT_DISCHARGE`): a cap on PV export, and a cap on an export the battery is
  discharged for. Neither settles the other, so a cluster that failed under a discharge is still measured on a sunny
  day; a result from before the split counts for the check it measured.
- `number.SungrowExportLimitNumber` probes on the first write. It stores the
  factor in entry data (`CONF_EXPORT_WRITE_SCALE`) together with both firmware
  strings it was measured on, 2582 and 13250 (`CONF_EXPORT_WRITE_SCALE_FIRMWARE`),
  re-measures after a change in either, refuses the write while either is
  unread (13250 on 95.03, measured absent, excepted: [firmware gating](../concepts/firmware-gating.md)), and writes the raw word itself, and keeps the probe's publishable record beside them
  (`CONF_EXPORT_WRITE_SCALE_PROBE`), which the integration's diagnosis document
  carries as its `export_scale` block. An unanswered probe falls back on `export_scale.fallback` (the factor measured on
  this firmware, else as handed while feed-in limitation is off, else the write is refused) and is not stored. The
  update listener skips the reload when that key is all that changed
  (`entry_setup.build_inputs`).
- In the [capability test](../concepts/capability-test.md), leg B on 13074 needs
  the mode lifted. `_lift_export_mode` switches it on for that probe alone,
  and back to the snapshot's word the moment the register is restored.
  It does so only with `--enable-export-limit`, because it curtails a real
  house.
- **The capability test writes 13074 only at a known factor**, on a cable too and at a house holding 0 W
  ([the restore](../concepts/capability-test-restore.md)): the probe's, else the one measured on its firmware. A
  house whose limit leaves the probe no safe word, such as 500 W of 10 kW or 0 W, on a firmware nobody measured
  gets no export check and no feed-in ratio check, and the run says so (`SCALE_UNKNOWN`). The register's own
  readback alone is written as handed where feed-in limitation is off and stays off (`_handed_while_off` in
  `src/sungrow_modbus/capability_test/readback.py`). A run's block says what it wrote at
  (`conditions.export_write_scale.written_at`); the factor table is built from the probe's answer alone
  (`scripts/generate/firmware_measured.py`).
- The export limit's behavioural check can only catch a decade that is too
  small. A cap ten times too large leaves the export where it was, so leg B
  is the only way to catch that direction.

## Evidence

The `export_scale` blocks in the fwitten and gerd diagnoses (indexed under
Sources), and the capability-test readbacks.
