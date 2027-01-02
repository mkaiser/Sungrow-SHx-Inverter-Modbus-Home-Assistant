"""What a particular inverter exposes, and how that is decided.

There is one register map for every model. What varies is which parts of it a
given device answers, and that is decided by what the device itself says:

* the **phase count**, which register 5002 states outright, so it is never
  inferred;
* the **wiring** -- a battery, a directly connected meter -- and the model's
  options, which no register identifies, so they are probed;
* the **firmware**, which nothing predicts at all: a measured firmware that
  closes the connection on a block is never asked it
  (`ABSENT_ON_FIRMWARE`), and a write is offered only where it was watched
  (`CONFIRMED_ON_FIRMWARE`).

The **model**, from the device type code in register 5000, decides nothing.
What is known about it is prose in `modbus_sungrow.yaml`: comments like
"only for SH*T inverters with 3 MPPTs" and "not available on SHxRS", which
record where a feature is **absent**, on which model, learned from somebody's
bug report. `ABSENT_IN` keeps them as data, published beside what the probe
found (`known_absent`), so a table the hardware contradicts is visible
rather than obeyed.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from enum import StrEnum

from ..battery.power import family_of, is_sungrow_capacity
from ..const import MODE_DISABLED, MODE_ENABLED, model_for
from . import ev_charger


class Capability(StrEnum):
    """Something a device may or may not have, gating a group of registers."""

    MPPT3 = "mppt3"
    """A third MPP tracker."""

    MPPT4 = "mppt4"
    """A fourth MPP tracker."""

    THREE_PHASE = "three_phase"
    """Three-phase output; register 5002 says so directly."""

    METER_DIRECT = "meter_direct"
    """A smart energy meter wired to the inverter rather than to an EMS.

    Sungrow's protocol marks the meter measurements "only valid when the
    inverter is directly connected to the smart energy meter", and an
    iHomeManager in the path silences them.
    """

    BATTERY = "battery"
    """Any battery, which most of the 13xxx block depends on."""

    SUNGROW_BATTERY = "sungrow_battery"
    """A Sungrow SBR or SBH specifically, not a third-party pack.

    The per-module registers at 10740-10788 are a Sungrow battery's own Modbus
    unit. A Pylontech answers the generic block and nothing there.

    Not probed by `resolve`: it needs a second unit. `with_sungrow_battery`
    grants it once a pack has answered on its own unit **and** register 5639's
    capacity names a model. Granting it moves write bounds, from BMS current
    times voltage to the datasheet's conservative power (`battery.ceiling`).
    """

    FIRMWARE_VERSIONS = "firmware_versions"
    """The firmware version registers."""

    SUB_CONTROLLER_FIRMWARE = "sub_controller_firmware"
    """The sub-controller firmware string, at register 2613.

    **Absent through a communication module, present over a cable.** Measured
    2026-09-08 across two houses: input 2612 refuses with exception 0x02,
    three attempts out of three, on every WiNet-S path -- two dongles, two
    dongle firmwares, two inverter models -- and reads normally on both
    direct-LAN readings of the same register map.

    Over a cable the register arrives in a frame the device pads, and only the
    count in `layout.COUNTS` reads it; what cannot read it at all is a dongle.
    """

    BATTERY_FIRMWARE = "battery_firmware"
    """The battery firmware string, at register 2629.

    The YAML package's own comment calls this the "fourth part of firmware
    string (only for sungrow batteries)", so a third-party pack is expected
    not to have it.
    """

    ACTIVE_POWER_LIMIT = "active_power_limit"
    """Active power limitation and its ratio."""

    BATTERY_START_POWER = "battery_start_power"
    """Battery charge and discharge start-power thresholds."""

    METER_CHANNEL_2 = "meter_channel_2"
    """A dual-channel energy meter, such as a DTSU666-20.

    Specification V1.1.9 added registers 13200-13207 for its second channel,
    and states they are "only valid when the inverter is connected to a
    dual-channel meter". A single-channel meter answers the first channel and
    nothing here.
    """

    FEED_IN_LIMITATION_RATIO = "feed_in_limitation_ratio"
    """The feed-in limitation expressed as a percentage (register 13088).

    Distinct from the active power limit ratio at 13090, which the YAML
    package already reads: the specification is explicit that feed-in
    limitation controls the **grid connection point** while power limiting
    controls the **inverter's AC output**. They are different measurements of
    different things.
    """

    METER_PHASE_MEASUREMENTS = "meter_phase_measurements"
    """The meter's per-phase voltage and current, registers 5741-5746.

    Undocumented by Sungrow, and the YAML package's most complained-about
    registers: "pymodbus returned isError True" on every poll, for years
    (#655, #660, #678, #756). **Measured, the problem is the dongle.** All
    five houses read through a WiNet-S on 2026-09/10 refuse these registers
    read alone and answer **zero** inside a pooled block -- which is how the
    library reads them, so behind a dongle six entities would report 0 V and
    0 A forever. Every cable reading with a meter answers, on firmware 95.03,
    95.12, 95.13 and 95.14.

    That last one matters: #756 reports them refused over the LAN port of an
    SH10RT-20 on **95.14**, and bar12's SH10RT-20 on 95.14 reads 231.7 V over
    its cable. So on an SH-RT this is *not* a firmware gate. `ABSENT_ON_FIRMWARE`
    carries it only for the K family's firmware, whose whole 5720-5746 read
    never answers, over its own LAN port too.
    """

    FORCED_STARTUP = "forced_startup"
    """Forced startup from a low-SoC standby (register 13017).

    Added to the specification in V1.1.7. V1.1.16 excludes only SH50~125CX.
    This is the *read*; writing it is `FORCED_STARTUP_CONTROL`.
    """

    FORCED_STARTUP_CONTROL = "forced_startup_control"
    """Register 13017 may be written, because a write was watched here.

    A switch: 0xAA wakes an inverter waiting in low-SoC standby and keeps it
    running, 0x55 returns it to standby, and both read back as written
    (watched on P023). A readback proves the word landed, not that the
    inverter woke. Never probed; granted by `resolve` only where
    `FORCED_STARTUP` answered **and** the firmware is in
    `CONFIRMED_ON_FIRMWARE`.
    """

    PV_POWER_LIMITATION = "pv_power_limitation"
    """Whether PV generation itself may be limited (register 13018).

    "Only SHT are supported", so every other family answers 0xFFFF — which is
    what the reference SH10RT does.
    """

    FORCED_CHARGING = "forced_charging"
    """The forced-charging schedule, registers 33208-33219 (V1.1.16).

    Probed on its enable register, and granted only by 0xAA or 0x55
    (`GRANTED_ONLY_BY`): a dongle's 0 for an absent register would otherwise
    create entities against nothing. This is the read; writing is
    `FORCED_CHARGING_CONTROL`.
    """

    DISCHARGE_SCHEDULE = "discharge_schedule"
    """The weekday and weekend discharge schedules, registers 33151-33187.

    Outside Sungrow's protocol document (#785), so probed on the weekend
    enable register and granted only by 0xAA or 0x55 (`GRANTED_ONLY_BY`): the
    hours beside it read 0 on a house that never set them, which says nothing.
    This is the read; writing is `DISCHARGE_SCHEDULE_CONTROL`.
    """

    ENERGY_HISTORY = "energy_history"
    """The inverter's own monthly and yearly energy totals, 6227-6637.

    PV generation, direct consumption from PV and export from PV. V1.1.16
    marks the block "WiNet-S/S2 and Logger is not supported", and every
    dongle diagnosis refuses it, so in practice this is a cable connection.
    Probed on the twelve monthly PV values and denied when all are zero
    (`ZERO_MEANS_ABSENT`): a model outside the block's "applicable types"
    must not get six sensors reporting zero forever. A house that has
    generated nothing yet this year -- new, or the night of 1 January -- is
    granted by the first 0.1 kWh, because capabilities are re-probed after
    every poll.
    """

    PV_GENERATION_CUT = "pv_generation_cut"
    """Register 31211 answers: PV generation can be cut, and its state read.

    Undocumented by Sungrow (#554, #738), and present by firmware rather than
    by model -- see `InverterPvGenerationCut`. Granted only by one of its two
    codes, 0xAA or 0x55 (`GRANTED_ONLY_BY`), never by 0xFFFF or a dongle's 0.
    This is the *read*; writing it is `PV_GENERATION_CUT_CONTROL`.
    """

    SITE_IMPORT_LIMIT = "site_import_limit"
    """Register 32998 answers: the site import limit, a cap on grid import.

    Outside Sungrow's document (#546, #785); iSolarCloud sets it. Every SH-RT
    and SH-RS diagnosis reads a value, through a cable and a WiNet-S alike.
    Denied by 0 (`ZERO_MEANS_ABSENT`): the register refuses a write of 0, so
    a 0 is a dongle answering for something that is not there. This is the
    *read*; writing it is `SITE_IMPORT_LIMIT_CONTROL`.
    """

    CLUSTER_MEMBER = "cluster_member"
    """Register 33500 reads 0xAA: this inverter is in a master/slave cluster.

    Granted by 0xAA alone (`GRANTED_ONLY_BY`): 0x55, 0, a refusal and a
    missed read all mean "not known to be one", and withhold nothing.
    """

    SITE_IMPORT_LIMIT_CONTROL = "site_import_limit_control"
    """Register 32998 may be written, because a write was watched here.

    The cap holds a charge the inverter draws from the grid (EMS forced
    charge or the forced-charging schedule) to the limit, counting PV, and
    leaves PV, export, a charge from PV and the house load alone. Never
    probed; granted by `resolve` only where `SITE_IMPORT_LIMIT` answered
    **and** the firmware is in `CONFIRMED_ON_FIRMWARE`.
    """

    EV_CHARGER = "ev_charger"
    """The inverter's EV charger block answers: its charging mode (33541)
    reads a named code (`ev_charger.MODES`).

    Outside Sungrow's document; the app's EV charger settings write it.
    Granted only by a named code (`GRANTED_ONLY_BY`), so neither 0 nor
    0xFFFF grants it. **It does not say a wallbox is there**: 161 (PV surplus)
    with the user current at 16.0 A is the block's factory state, read on
    houses with no wallbox at all (wiki: device-wallbox). So this is the read,
    writing is `EV_CHARGER_CONTROL`, and the controls ask for a wallbox on the
    bus besides (`SungrowRuntimeData.has_wallbox`).
    """

    EV_CHARGER_PORT = "ev_charger_port"
    """A wallbox is coupled to the inverter: its charger access port (33539)
    reads a port, RS485-1 (161) or RS485-2 (162).

    Outside Sungrow's document; the installer's iSolarCloud sets it, and
    nothing here writes it. Granted only by a port's code
    (`GRANTED_ONLY_BY`): 85 is Off, read on every house without a
    wallbox, and 0 says nothing (wiki: register-33539). **This is the sign
    that a wallbox is there**, where `EV_CHARGER` is not, and so one of the
    ways `SungrowRuntimeData.has_wallbox` answers yes.
    """

    EV_CHARGER_WINDOW_CONTROL = "ev_charger_window_control"
    """User-defined mode's daily window (33546-33549) may be written.

    One four-word write, taken only in mode 163: the integration's own
    write (`ev_charger.window_words`) read back word for word at gerd's on
    P022 (wiki: device-wallbox). Granted per firmware in
    `CONFIRMED_ON_FIRMWARE`, where `EV_CHARGER` answered.
    """

    EV_CHARGER_CONTROL = "ev_charger_control"
    """The inverter's EV charger block may be written, because writes were
    watched here.

    Charging on/off (33540), the mode (33541), the user-defined current
    (33545) and energy purchase (33550), judged by what the car did. Never
    probed; granted by `resolve` only where `EV_CHARGER` answered **and** the
    firmware is in `CONFIRMED_ON_FIRMWARE`.
    """

    EMS_HEARTBEAT_CONTROL = "ems_heartbeat_control"
    """Register 13080, the External EMS heartbeat, may be written, because a
    write was watched here.

    In External EMS and VPP a written word restarts the countdown, and at 0
    the inverter goes back to self-consumption and ends the charge command.
    Never probed: granted by `resolve` per firmware in
    `CONFIRMED_ON_FIRMWARE`, where there is a `BATTERY` to command.
    """

    PV_GENERATION_CUT_CONTROL = "pv_generation_cut_control"
    """Register 31211 may be written, because a write was confirmed here.

    Never probed: that a register answers says nothing about what writing it
    does, and this one is outside the specification. Granted by `resolve`
    only where the read capability answered **and** the firmware is in
    `CONFIRMED_ON_FIRMWARE`.
    """

    FORCED_CHARGING_CONTROL = "forced_charging_control"
    """The forced-charging schedule may be written, because a window was watched.

    Sungrow's protocol lists 33208-33219 for the SH-T, yet every SH-T firmware
    measured (P041, P067, P071) and SH-RS P066 refuse the writes with 0x04 --
    P067 the days and the start hour, by 0x06 and 0x10 alike (#786) -- while
    the app sets the same registers there. So never probed: granted by
    `resolve` only where `FORCED_CHARGING` answered **and** the firmware is in
    `CONFIRMED_ON_FIRMWARE`. The capability test still tries the window on
    every firmware that answers the read.
    """

    DISCHARGE_SCHEDULE_CONTROL = "discharge_schedule_control"
    """The discharge windows may be written, because a write was watched.

    Registers 33151-33158 and 33179-33187, outside Sungrow's document (#785),
    so the same rule as the PV cut: never probed, granted by `resolve` only
    where `DISCHARGE_SCHEDULE` answered **and** the firmware is in
    `CONFIRMED_ON_FIRMWARE`. What a readback proves here is that the words
    went in, not that the inverter obeys them; only watching a discharge stop
    does that.
    """

    CLOCK = "clock"
    """The inverter's own clock, 5000-5005, read. Setting it is `CLOCK_CONTROL`."""

    CLOCK_CONTROL = "clock_control"
    """The clock may be set, because it was watched run on from a written time.

    Never probed: granted by `resolve` only where `CLOCK` answered and the
    device's own capability test watched it (`capability_test.unlock`), or on a
    firmware in `CONFIRMED_ON_FIRMWARE`.
    """

    GLOBAL_MPP_SCAN = "global_mpp_scan"
    """Register 30230 answers with a mode code, 0xAA or 0x55.

    Outside Sungrow's document (#819), so granted only by one of the two
    codes (`GRANTED_ONLY_BY`). This is the read; starting a scan is
    `GLOBAL_MPP_SCAN_CONTROL`.
    """

    GLOBAL_MPP_SCAN_CONTROL = "global_mpp_scan_control"
    """Register 30230 may be written, because a scan was watched start.

    A command: 0xAA starts one global MPP scan and the inverter writes 0x55
    back itself, so a readback proves nothing. Never probed: granted by
    `resolve` only where `GLOBAL_MPP_SCAN` answered **and** the firmware is
    in `CONFIRMED_ON_FIRMWARE`, or on the device whose own capability test
    watched the trackers sweep (`capability_test.unlock`).
    """


class Family(StrEnum):
    """The product line a device type code belongs to."""

    RS = "RS"
    """Single-phase hybrids, SH3.0RS to SH10RS."""

    MG = "MG"
    """Single-phase MG5RL to MG12RL.

    Not the same family as `RL` even though every member's name ends in RL --
    see that entry.
    """

    RT = "RT"
    """Three-phase hybrids, SH5.0RT to SH10RT and their variants."""

    T = "T"
    """The newer three-phase line, SH5T to SH25T."""

    K = "K"
    """The withdrawn SH*K series, still in the field."""

    TL = "TL"
    """MG10TL to MG25TL, added in V1.1.17.

    Not `MG` even though every name starts with it. The specification groups
    them apart: "MG5-12RL and SH3-10RL **and MG10-25TL** are not supported"
    on three registers, while only "MG5-12RL and SH3-10RL" on the others, so a
    TL has what an MG*RL lacks (the active power limit, the feed-in ratio)
    and lacks what an MG*RL has in common with it. Appendix 1 gives it three
    trackers. Nothing here has been tested against one.
    """

    RL = "RL"
    """Single-phase SH3RL to SH10RL.

    Distinct from `MG` despite sharing the RL suffix and interleaving with it
    in the device type codes. The specification treats them as two groups,
    writing "MG5-12RL and SH3-10RL are not supported" wherever it excludes
    both. Both are single-phase; nothing here has been read from an SH*RL.
    """

    CX = "CX"
    """SH50CX to SH125CX, three-phase with ten MPP trackers.

    Added to the specification in V1.1.14 and V1.1.15. Nothing here has been
    tested against one, and the register map this project reads stops at
    MPPT4, so a CX would report a fraction of its trackers. It is named so
    that the specification's many "SH50~125CX are not supported" remarks can
    be recorded rather than lost.
    """


#: Ordered rules mapping a model name to its family, first match winning.
#:
#: **Name-based, not code-based, and deliberately so.** Sungrow does not
#: allocate codes in one block per family: in protocol V1.1.12 to V1.1.16
#: MG5RL to MG10RL occupy 0x0D27-0x0D2A, SH5RL to SH10RL follow at
#: 0x0D2B-0x0D2E, and then MG12RL and MG7.5RL appear *above* them at 0x0D2F
#: and 0x0D31. A code range wide enough to cover MG12RL would classify four
#: SH*RL as MG, a group the specification keeps apart.
#:
#: A name cannot interleave. `DEVICE_TYPES` is checked against Appendix 1 by
#: [tests/test_device_types.py](../../tests/test_device_types.py), so the
#: input to these rules is pinned to the specification, and an unrecognised
#: model still returns None and is probed.
#:
#: `family_for` tests MG before these (`MG12RL` and `SH8RL` both end in
#: `RL`) and matches the K series on its closed set of codes rather than on a
#: substring (`SH5K-30` and `SH10RT-20` both contain a hyphenated suffix).
_FAMILY_RULES: tuple[tuple[str, Family], ...] = (
    ("CX", Family.CX),
    ("RS", Family.RS),
    ("RL", Family.RL),
    ("T", Family.T),
)

#: The SH*K codes, matched as a set because the series is closed: protocol
#: V1.1.0 dropped it in 2023 and no new member can appear.
_K_SERIES: frozenset[int] = frozenset(
    {0x0D03, 0x0D06, 0x0D07, 0x0D09, 0x0D0A, 0x0D0B, 0x0D0C}
)

#: Where a capability is known to be absent, and where that was learned.
#: These are the YAML's comments turned into data. Absence only: a family not
#: listed here is not thereby known to *have* the capability, which is what
#: probing is for.
ABSENT_IN: dict[Capability, frozenset[Family]] = {
    # "only for SH*T inverters with 3 MPPTs". Not CX, which has ten, and not
    # RL or MG: SH8RL and SH10RL have three where SH3RL to SH6RL have two, and
    # MG7.5RL and up have three, so both families are mixed and only a probe
    # can tell them apart.
    Capability.MPPT3: frozenset({Family.RS, Family.RT, Family.K}),
    # "only for inverters with 4 MPPTs (SH8|10RS)"
    Capability.MPPT4: frozenset({Family.MG, Family.RT, Family.T, Family.K, Family.TL}),
    # V1.1.16 reg 13089/13090: "MG5-12RL and SH3-10RL are not supported.
    # SH50~125CX are not supported." Note RS is *not* excluded, which settles
    # a question raised by another project gating these to a different pair of
    # registers on exactly the RS models -- see
    # `.wiki/raw/cross-reference-modbus-manager.md`.
    Capability.ACTIVE_POWER_LIMIT: frozenset({Family.MG, Family.RL, Family.CX}),
    # V1.1.16 regs 13250-13369: "SH3.0-10RS and MG5-12RL and SH3-10RL are not
    # supported. SH50~125CX are not supported."
    # V1.1.17 adds "and MG10-25TL" to the same remark.
    Capability.FIRMWARE_VERSIONS: frozenset(
        {Family.RS, Family.MG, Family.RL, Family.CX, Family.TL}
    ),
    # "not available on SHxRS as per issue #743". T joins it from a
    # measurement rather than a remark: the SH20T in
    # [#772](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/772)
    # answers **0xFFFF** at holding 33148 and 33149 -- the specification's own
    # "unavailable", declared by the inverter and not a dongle's substituted
    # zero -- where both measured RT houses return values. One machine on one
    # firmware, so it is a head start rather than a verdict: `resolve` keeps
    # anything a probe finds, so an SH5T that does answer these keeps its
    # entities regardless of this line.
    Capability.BATTERY_START_POWER: frozenset({Family.RS, Family.T}),
    # V1.1.16 regs 13200-13207: "SH3.0-10RS and MG5-12RL and SH3-10RL are not
    # supported. SH50~125CX are not supported."
    # V1.1.17 adds "and MG10-25TL".
    Capability.METER_CHANNEL_2: frozenset(
        {Family.RS, Family.MG, Family.RL, Family.CX, Family.TL}
    ),
    # V1.1.16 reg 13088: "MG5-12RL and SH3-10RL are not supported.
    # SH50~125CX are not supported."
    Capability.FEED_IN_LIMITATION_RATIO: frozenset({Family.MG, Family.RL, Family.CX}),
    # V1.1.16 reg 33208: "MG5-12RL and SH3-10RL are not supported.
    # SH50~125CX are not supported."
    # V1.1.17 adds "and MG10-25TL".
    Capability.FORCED_CHARGING: frozenset({Family.MG, Family.RL, Family.CX, Family.TL}),
    # V1.1.10: "Only SHT are supported."
    Capability.PV_POWER_LIMITATION: frozenset(
        {Family.RS, Family.MG, Family.RL, Family.CX, Family.RT, Family.K, Family.TL}
    ),
    # V1.1.16 reg 13017: "SH50~125CX are not supported."
    Capability.FORCED_STARTUP: frozenset({Family.CX}),
    # Single-phase families have no phase B or C.
    #
    # MG from a measurement, against the datasheet-derived table in
    # [ha-modbus-manager](https://github.com/TCzerny/ha-modbus-manager), which
    # gives `phases: 3` for MG5RL through MG12RL: the first MG read, an
    # anonymous MG6RL on BARITE-H P021, states single phase at register 5002
    # (2026-12-31, three readings). Sungrow's own Appendix 1 lists MPPT and
    # strings per model but not phases.
    #   mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan.json
    #
    # Behaviourally this costs nothing either way: no entry here gates
    # anything (`resolve`), and register 5002 states the output type
    # outright, so a real MG gets the right answer from the device. What
    # changes is the claim `doc/compatibility.md` publishes.
    Capability.THREE_PHASE: frozenset({Family.RS, Family.RL, Family.K, Family.MG}),
}

#: Where a capability is **measured** absent on one firmware, keyed by the ARM
#: version string in register 2582 (`sungrow_version_1`) -- the part a
#: firmware update changes, as opposed to the hardware strings beside it.
#:
#: The firmware twin of `ABSENT_IN`, with a stricter rule for getting in:
#: **a committed diagnosis, not a bug report.** Issue reports name firmware
#: that is wrong as often as right -- #756 blames 95.14 for refusing the meter
#: phase registers, and bar12 reads them on 95.14 -- and a gate keyed on a
#: version string hides entities from everyone on that version. So an entry
#: names the diagnoses it rests on, and a version is matched **exactly**:
#: the neighbouring versions are unmeasured, not implied.
#:
#: Unlike the family table this also stops the **read**, through
#: `device.FIRMWARE_GATED_COMPONENTS`. That is the point of it: these
#: registers are not refused with an exception but answered by **closing the
#: connection**, or not at all, so polling them costs a timeout (and a
#: reconnect) every time -- enough, on the firmware below, to keep an entry from
#: setting up at all.
ABSENT_ON_FIRMWARE: dict[str, frozenset[Capability]] = {
    # fwitten's SH10RT-V112 master and slave, both over their own LAN port,
    # 2026-09-07 and again 2026-09-25: the three firmware strings at 13250,
    # 13265 and 13280, and the second meter channel at 13200, each closed the
    # connection 3 of 3 while their neighbours answered in the same session
    # (`src/sungrow_modbus/hybrid_inverter/layout.py` says what it cost). Both
    # machines identically.
    #   sh10rt-v112-3p-fwitten-anon-334424-battery-none-direct-lan.json
    #   sh10rt-v112-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan.json
    # The same model reads all four on 95.13 (gerd's SH8.0RT-V112), as do an
    # SH10RT on 95.12 and an SH10RT-20 on 95.14, so it is the firmware.
    #
    "SAPPHIRE-H_01011.95.03": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    # The same four blocks, silent rather than hung up: each timed out 3 of 3
    # rounds over the inverter's own LAN port, every other block answering, on
    # an SH8.0RT (2026-12-22, #786) and on an SH10RT-V112 (2026-12-22, #813).
    # Behind a retrying Modbus proxy the silent 13250 cost the next read too,
    # and the #813 entry never set up. The YAML package's reports of 13250-13280
    # missing on 51.0x (#660, #673) name the series; only 51.05 is measured.
    #   sh80rt-3p-oliver-schlecht-anon-121076-battery-sbr096-meter-direct-lan.json
    "SAPPHIRE-H_01011.95.01": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    #   sh10rt-v112-3p-anonymous-anon-013954-battery-sbr128-meter-direct-lan.json
    "SAPPHIRE-H_01011.51.05": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    # The same four blocks once more, on an SH10RT-V112 over its own LAN port
    # behind a Modbus proxy (2026-12-25): none answered in 3 of 3 rounds.
    #   sh10rt-v112-3p-thesimplez-anon-558035-battery-sbr128-meter-direct-lan.json
    "SAPPHIRE-H_01011.71.21": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    # And on 51.04, the version before 51.05: JP's SH10RT-V112 over its own
    # LAN port behind a Modbus proxy (2026-12-27), each timed out 3 of 3
    # rounds, every other block answering.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan.json
    "SAPPHIRE-H_01011.51.04": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    # And on an SH15T, the oldest PEARL-H read, over RS485 through a Modbus
    # server (2026-12-26): each dropped the connection in 3 of 3 rounds.
    #   sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    "PEARL-H_01011.01.30": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
    # And on an SH5K-30, the first K family machine read, over its own LAN
    # port (2026-12-28 and 2026-12-29, the second time alone on the link): the
    # same four, and 5720-5746, the backup output with the meter's phases.
    # Each timed out in 3 of 3 rounds both times, every neighbour answering.
    #   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan.json
    #   sh5k-30-1p-scotchlinehome-anon-360583-battery-unknown-direct-lan-2.json
    "LCD_SH5K-30_V01_V01_U": frozenset(
        {
            Capability.FIRMWARE_VERSIONS,
            Capability.METER_CHANNEL_2,
            Capability.METER_PHASE_MEASUREMENTS,
        }
    ),
    # And on version O of the same model, an anonymous SH5K-30 with a BYD
    # battery over its own LAN port, no other poller (2026-12-30): the same
    # five blocks timed out 3 of 3 rounds, every neighbour answering.
    #   sh5k-30-1p-anonymous-anon-246263-battery-unknown-direct-lan.json
    "LCD_SH5K-30_V01_V01_O": frozenset(
        {
            Capability.FIRMWARE_VERSIONS,
            Capability.METER_CHANNEL_2,
            Capability.METER_PHASE_MEASUREMENTS,
        }
    ),
    # And on an SH5K-V13, the second K model read, over its own LAN port behind
    # a Modbus proxy (2026-12-30): the same blocks timed out 3 of 3 rounds, and
    # 5741 and 5744 got no answer, every neighbour answering.
    #   sh5k-v13-1p-wayne-anon-159613-battery-none-direct-lan.json
    "LCD_SH5K-V13_V40": frozenset(
        {
            Capability.FIRMWARE_VERSIONS,
            Capability.METER_CHANNEL_2,
            Capability.METER_PHASE_MEASUREMENTS,
        }
    ),
    # And on 51.08: Stefan's two SH6.0RT-V112, host and client, each over its
    # own LAN port behind a Modbus proxy (2026-12-30): 13200 and 13250-13280
    # dropped the connection 3 of 3 rounds on both, every other block answering.
    #   sh60rt-v112-3p-stefan-anon-722345-battery-sbr128-meter-direct-lan.json
    #   sh60rt-v112-3p-wr2-anon-616712-battery-none-direct-lan.json
    "SAPPHIRE-H_01011.51.08": frozenset(
        {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2}
    ),
}

#: 3P4L and 3P3L are both three-phase, so both resolve THREE_PHASE and get the
#: same entities. But they are **not** interchangeable, and one register table
#: entry says why:
#:
#:     22. A-B line voltage / phase A voltage   5019  U16  0.1V
#:         Refer to Output type (address: 5002)
#:         0: phase voltage; 1: phase voltage; 2: line voltage
#:
#: On 3P3L there is no neutral, so registers 5019-5021 report **line**
#: voltages -- A-B, B-C, C-A -- rather than phase-to-neutral. Same registers,
#: different measurement, and a value about 1.73x higher.
#:
#: **Not modelled.** The Home Assistant integration creates no phase voltages,
#: and no `phase_a_power` computed from one, on an inverter reporting this
#: type (`SungrowRuntimeData.serves`): under a phase name they would be line
#: quantities. Nobody has 3P3L hardware to test against, so what to create
#: instead waits for a diagnosis from such a system.
LINE_VOLTAGE_OUTPUT_TYPE = 2


def family_for(device_type_code: int | None) -> Family | None:
    """Return the product family for a device type code, if it is known.

    Resolved from the model name in `DEVICE_TYPES` rather than from the code,
    because the codes interleave -- see `_FAMILY_RULES`. A code that is not in
    that table returns None, which `known_absent` turns into "probe it".
    """
    if device_type_code is None:
        return None
    if device_type_code in _K_SERIES:
        return Family.K
    model = model_for(device_type_code)
    if model is None:
        return None
    # MG*RL before the bare RL rule, and RT before the bare T rule: both
    # suffixes are substrings of the other family's names.
    # TL before MG: the names start alike, and the specification does not
    # treat them as one group.
    if model.endswith("TL"):
        return Family.TL
    if model.startswith("MG"):
        return Family.MG
    if "RT" in model:
        return Family.RT
    for suffix, family in _FAMILY_RULES:
        if suffix in model:
            return family
    return None


def known_absent(
    device_type_code: int | None,
    firmware: str | Iterable[str | None] | None = None,
) -> frozenset[Capability]:
    """Return the capabilities this model, on this firmware, is known not to have.

    An unknown code returns nothing from the family table, which is
    deliberate: a model nobody has written down should be probed rather than
    assumed crippled. The same goes for firmware nobody has diagnosed.
    """
    by_firmware = absent_on_firmware(firmware)
    family = family_for(device_type_code)
    if family is None:
        return by_firmware
    return by_firmware | frozenset(
        capability for capability, families in ABSENT_IN.items() if family in families
    )


#: Firmware on which a write is **confirmed by its effect**, per capability.
#:
#: The positive twin of `ABSENT_ON_FIRMWARE`, and it has to be a separate
#: table. Absence is something the device says by answering 0xFFFF; permission
#: to write a register Sungrow never documented is not something any read can
#: establish. So a capability here is granted from evidence about the write --
#: the capability test's behavioural check, on that exact firmware -- and not from
#: the register merely answering.
#:
#: The same rules as the absence table: a version is matched **exactly**,
#: against either firmware string (`firmware_strings`), and every entry names
#: the diagnosis whose `capability_test` block carries the passing check. An
#: empty set means the entity waits; the read-only state still ships.
CONFIRMED_ON_FIRMWARE: dict[Capability, frozenset[str]] = {
    # gerd's SH8.0RT-V112 with an AC22E-01, 2026-11-14, over the cable and the
    # WiNet-S alike: charging off stopped the car within a second and on
    # started it, each mode was followed, the user current by 0.1 A, energy
    # purchase followed the app (wiki: gerd-wallbox-inverter-control-2026-11-14).
    # Josch's SH6.0RT-V112 with an AC011E-01, 2027-01-01, the managed wallbox test
    # through a WiNet-S: the car drew 9.8 A for 10 A in user-defined mode, stopped
    # 6 s after charging off and charged again 21 s after on. PV surplus,
    # scheduled charging and grid purchase were not written there.
    #   sh60rt-v112-b001v000p023-3p-josch-anon-120547-battery-sbr096-winet-lan.json
    Capability.EV_CHARGER_CONTROL: frozenset(
        {"SAPPHIRE-H_B001.V000.P022", "SAPPHIRE-H_B001.V000.P023"}
    ),
    # gerd's SH8.0RT-V112, 2026-12-13, no car: `ev_charger.window_words` as one
    # four-word write in mode 163, read back word for word, everything put back
    # (wiki raw: gerd-wallbox-window-2026-12-13).
    Capability.EV_CHARGER_WINDOW_CONTROL: frozenset({"SAPPHIRE-H_B001.V000.P022"}),
    # The maintainer's SH10RT, 2026-12-08 and 2026-12-14, over the cable: 60
    # and 900 were taken in External EMS and counted down once a second; at 0
    # the inverter cleared 13050, 13051 and 13052 itself and the charge ended
    # (wiki raw: mkaiser-ems-heartbeat-2026-12-08, mkaiser-ems-charge-2026-12-14).
    # bar12's SH10RT-20, 2026-12-18, the capability test over the cable: 40
    # written under External EMS ended a 1250 W charge 40 to 42 s later
    # (wiki raw: bar12-ems-heartbeat-2026-12-18). gerd's SH8.0RT-V112,
    # 2026-12-19, the same check: over 38 to 40 s later
    # (wiki raw: gerd-ems-heartbeat-2026-12-19). adelin's SH6.0RS through a
    # WiNet-S, 2026-12-21, the same check: over 40 to 42 s later.
    #   sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan.json
    # An anonymous SH15T on PEARL-H 01.30 over RS485, 2026-12-26, the same
    # check: a 1249 W charge ended 40 to 43 s later, EMS mode set to 0.
    #   sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    # JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2026-12-27, the same check: a 1255 W charge ended 39 to 41 s later, EMS
    # mode set to 0.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan.json
    # brucesm's SH15T on PEARL-H 01.31 through a WiNet-S, 2026-12-26, the same
    # check: a 1249 W charge ended 42 to 44 s later.
    #   sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan.json
    # The anonymous SH15T again, updated to P073, over RS485, 2026-12-28, the
    # same check: a 1249 W charge ended 37 to 40 s later, EMS mode set to 0.
    # An earlier run on P073 through a WiNet-S2 saw the charge go on (anon-400533);
    # a dongle cannot show the EMS mode, and this one read it.
    #   sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    # An anonymous SH10RT-V112 on 95.01 through a WiNet-S, 2026-12-29, the same
    # check: a 1255 W charge ended 39 to 41 s after 40 s was written.
    #   sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json
    # Rittek's SH8.0RT-V112 on 95.03 over the cable, 2026-12-30, the same
    # check: a 1249 W charge ended 43 to 45 s after 40 s was written, EMS mode
    # set to 0.
    #   sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
    # An anonymous MG6RL on BARITE-H P021 through a WiNet-S2, master/slave mode
    # off, 2027-01-02, the same check: the charge ended by itself 42 to 44 s
    # after 40 s was written. Keyed by version 1, as its MPP scan is.
    #   mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-5.json
    Capability.EMS_HEARTBEAT_CONTROL: frozenset(
        {
            "BARITE-H_01011.01.21",
            "PEARL-H_01011.01.30",
            "PEARL-H_01011.01.31",
            "PEARL-H_B000.V000.P073",
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.01",
            "SAPPHIRE-H_01011.95.03",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
            "SUNSTONE-H_B000.V001.P070",
        }
    ),
    # fwitten's SH10RT-V112 master over its own LAN port, 2026-10-29: DC power
    # 1213 W before, 0 W during, 1199 W after. A trace showed the ramp: 0 W
    # 20 s after 0xAA, back 8 s after 0x55.
    #   sh10rt-v112-b001v000p023-3p-fwitten-anon-864931-battery-sbr096-meter-direct-lan.json  # noqa: E501
    # gerd's SH8.0RT-V112 over its own LAN port, 2026-10-30: 2938 W before,
    # 0 W during, 1913 W after, judged by its bracket (`STOP_BRACKET_W`).
    #   sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan.json  # noqa: E501
    # Jam3s97's SH10RS through a WiNet-S, 2026-11-01: 3465 W before, 0 W
    # during, 3092 W after; the behavioural leg, which a dongle cannot spoil.
    #   sh10rs-b000v002p065-1p-jam3s97-anon-351225-battery-sbh300-winet-lan.json
    # ra1k_0's SH20T through a WiNet-S, 2026-11-01: 20421 W before, 28 W
    # during, 20395 W after; the behavioural leg again.
    #   sh20t-b000v000p071-3p-ra1k-0-anon-941258-battery-sbh400-winet-wlan-2.json
    # bigz2012's SH10RS through a WiNet-S2, 2026-11-17: 3467 W before, 0 W
    # during, 3641 W after. The dongle's readback is a stale cache there, so
    # the behavioural leg is the whole evidence -- which is what it is for.
    #   sh10rs-b000v002p067-1p-bigz2012-anon-100029-battery-sungrow-winet-lan.json
    # The same inverter updated to P073, 2026-12-29: 10046 W before, 68.5 W
    # during, 10027 W after; the behavioural leg again.
    #   sh10rs-b000v002p073-1p-bigz2012-anon-100029-battery-sungrow-winet-lan.json
    # icefest's SH6.0RS over RS485 through a Waveshare converter, 2026-11-20:
    # 811 W before, 0 W during, 576 W after; 31211 read 0x55 after each run.
    #   sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2.json  # noqa: E501
    # Mike Grant's SH15T through a WiNet-S2, 2026-11-29: 1828 W before, 2 W
    # during, 1762 W after; the behavioural leg again.
    #   sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan.json
    # BiergitKraft's SH10T through a WiNet-S2, 2026-11-21: 1344 W before, 1 W
    # during, 1338 W after; the behavioural leg again.
    #   sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2.json
    # adelin's SH6.0RS through a WiNet-S, 2026-12-22: 976 W before, 0 W
    # during, 819 W after; the behavioural leg again.
    #   sh60rs-b000v001p070-1p-adelin-anon-713131-battery-sungrow-winet-lan.json
    # jusmop's SH15T through a WiNet-S, 2026-12-24: 7580 W before, 30 W
    # during, 7411 W after; the behavioural leg again.
    #   sh15t-b000v000p069-3p-jusmop-anon-401780-battery-sbr224-winet-wlan.json
    # An anonymous SH15T on P073 through a WiNet-S, 2026-12-27: 1838 W
    # before, 1 W during, 1133 W after; the behavioural leg again.
    #   sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan.json
    Capability.PV_GENERATION_CUT_CONTROL: frozenset(
        {
            "PEARL-H_B000.V000.P067",
            "PEARL-H_B000.V000.P069",
            "PEARL-H_B001.V001.P038",
            "PEARL-H_B000.V000.P071",
            "PEARL-H_B000.V000.P073",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
            "SUNSTONE-H_B000.V001.P066",
            "SUNSTONE-H_B000.V001.P070",
            "SUNSTONE-H_B000.V002.P065",
            "SUNSTONE-H_B000.V002.P067",
            "SUNSTONE-H_B000.V002.P073",
        }
    ),
    # Watched at bar12 (SH10RT-20, P023), over the cable and through a
    # WiNet-S, at the maintainer's SH10RT (P020) and at gerd's SH8.0RT (P022)
    # over the cable: 0xAA woke the standby inverter, 0x55 put it back.
    # BiergitKraft's SH10T through a WiNet-S2 at a low battery, 2026-11-30:
    # out of standby 52 s after 0xAA, running after 166 s, back in standby
    # 12 s after 0x55.
    #   sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2.json
    Capability.FORCED_STARTUP_CONTROL: frozenset(
        {
            "PEARL-H_B001.V001.P038",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
        }
    ),
    # Watched writes of 32998 under a charge from the grid: the maintainer's
    # SH10RT on P020 (cable), gerd's SH8.0RT on P022 (cable and WiNet-S) and
    # bar12's SH10RT-20 on P023 (cable and WiNet-S, EMS and schedule); the
    # cap held each time (wiki: register-32998). And icefest's SH6.0RS on P066
    # over RS485, 2026-11-20: a 520 W cap took import from 1040 W to 528 W,
    # 1029 W after, the house's 10.0 kW read back after each run.
    #   sh60rs-b000v001p066-1p-icefest-anon-857531-battery-sbr192-meter-direct-lan-2.json  # noqa: E501
    # BiergitKraft's SH10T through a WiNet-S2, 2026-12-01: a 1190 W cap took
    # import from 1787 W to 1021 W, 1798 W after.
    #   sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2.json
    # Mike Grant's SH15T through a WiNet-S2, 2026-12-09: a 12720 W cap took
    # import from 13339 W to 12132 W, 13366 W after.
    #   sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan-5.json
    # adelin's SH6.0RS through a WiNet-S, 2026-12-21: a 720 W cap took import
    # from 1347 W to 728 W, 1346 W after.
    #   sh60rs-b000v001p070-1p-adelin-anon-524876-battery-sungrow-winet-lan.json
    # An anonymous SH15T on PEARL-H 01.30 over RS485, 2026-12-26: a 510 W cap
    # took import from 1035 W to 405 W, 1068 W after.
    #   sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    # JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2026-12-27: a 1650 W cap took import from 2279 W to 1604 W, 2302 W after.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan.json
    # The anonymous SH15T again, updated to P073, over RS485, 2026-12-28: a
    # 3720 W cap took import from 4311 W to 3368 W, 4344 W after.
    #   sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    # The anonymous SH10RT-V112 on 95.01 through a WiNet-S, 2026-12-29: a
    # 2000 W cap took import from 2652 W to 1967 W, 2655 W after.
    #   sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json
    # Rittek's SH8.0RT-V112 on 95.03 over the cable, 2026-12-30: a 1810 W cap
    # took import from 2426 W to 1787 W, 2445 W after.
    #   sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
    Capability.SITE_IMPORT_LIMIT_CONTROL: frozenset(
        {
            "PEARL-H_01011.01.30",
            "PEARL-H_B000.V000.P067",
            "PEARL-H_B000.V000.P073",
            "PEARL-H_B001.V001.P038",
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.01",
            "SAPPHIRE-H_01011.95.03",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
            "SUNSTONE-H_B000.V001.P066",
            "SUNSTONE-H_B000.V001.P070",
        }
    ),
    # The discharge windows, watched by moving every window away from now
    # and seeing the battery stop and come back (wiki: the capability test,
    # "the discharge window works on P020, P022, P023 and P067"):
    # gerd's SH8.0RT on P022 over the cable, 2026-10-30: 3799 W discharging,
    # 0 W while the windows were away, 3800 W after.
    #   sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-3.json  # noqa: E501
    # the maintainer's SH10RT on P020 over the cable, 2026-11-04: 722.5 W,
    # 0 W, 719 W, on a third-party battery at night; every schedule word read
    # back original afterwards.
    # firetribe's SH6.0RT-V112 on P023 over the cable, with an SBR096,
    # 2026-11-25: 958.5 W, 0 W, 993.5 W.
    #   sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2.json  # noqa: E501
    # All restored whole.
    # Mike Grant's SH15T through a WiNet-S2, 2026-11-29: 1889 W, 0 W, 1996 W.
    # The dongle cannot read the restored words back; the behaviour is the
    # evidence, and the battery discharged normally after (1524 W, 12-01).
    #   sh15t-b000v000p067-3p-mike-grant-anon-880830-battery-sbh200-winet-lan.json
    # BiergitKraft's SH10T through a WiNet-S2, 2026-12-02: 549.5 W, 0 W,
    # 628 W; the behaviour is the evidence, as at Mike Grant's.
    #   sh10t-b001v001p038-3p-biergitkraft-anon-384313-battery-sbh100-winet-lan-2.json
    # JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2026-12-27: 1754.5 W, 0 W, 1069.5 W.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan.json
    # swo14's SH10RT-20 on 95.03 over the cable behind a Modbus proxy,
    # 2026-11-24: 1726 W, 0 W, 1758.5 W.
    #   sh10rt-20-3p-swo14-anon-005410-battery-thirdparty-meter-direct-lan-4.json
    # Rittek's SH8.0RT-V112 on 95.03 over the cable, 2026-12-30: 1794.5 W,
    # 0 W, 1184 W.
    #   sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
    # The anonymous SH15T on P073 over RS485, 2026-12-30: 3599 W, 0 W,
    # 1334.5 W.
    #   sh15t-b000v000p073-3p-anonymous-anon-150953-battery-sbh100-meter-rs485.json
    Capability.DISCHARGE_SCHEDULE_CONTROL: frozenset(
        {
            "PEARL-H_B000.V000.P067",
            "PEARL-H_B000.V000.P073",
            "PEARL-H_B001.V001.P038",
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.03",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
        }
    ),
    # The forced-charging window, watched by opening one around now and seeing
    # the battery charge (wiki: the capability test, "the charge window works
    # on P020, P022 and P023"); every SH-T and SH-RS firmware tried refused it.
    # The maintainer's SH10RT on P020 over the cable, 2026-11-08: 4499 W while
    # the window was open, seven runs, every word restored.
    #   sh10rt-b001v000p020-3p-mkaiser-anon-373233-battery-thirdparty-meter-direct-lan-3.json  # noqa: E501
    # gerd's SH8.0RT on P022 over the cable, 2026-11-21: 645 W, 4399 W, 532 W.
    #   sh80rt-v112-b001v000p022-3p-gerd-anon-002678-battery-sbr096-meter-direct-lan-4.json  # noqa: E501
    # firetribe's SH6.0RT-V112 on P023 over the cable, 2026-11-25: 0 W,
    # 5394 W, 969 W.
    #   sh60rt-v112-b001v000p023-3p-firetribe-anon-563360-battery-sbr096-meter-direct-lan-2.json  # noqa: E501
    # JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2026-12-27: -694 W (discharging), 7295 W, -2137.5 W.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan.json
    # Rittek's SH8.0RT-V112 on 95.03 over the cable, 2026-12-30: -1140.5 W
    # (discharging), 1999 W, -2229 W.
    #   sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
    Capability.FORCED_CHARGING_CONTROL: frozenset(
        {
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.03",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
        }
    ),
    # Six watched scans, 2026-12-24: the maintainer's SH10RT on P020 (by hand
    # and by the capability test's check; wiki raw:
    # mkaiser-global-mpp-scan-2026-12-24), bar12's SH10RT-20 on P023 over the
    # cable and through its WiNet-S, fwitten's master and slave on P023 and
    # gerd's SH8.0RT on P022 (wiki raw: global-mpp-scan-sites-2026-12-24).
    # Every one swept both trackers and was back at full PV within 2.2 s.
    # An anonymous SH15T on PEARL-H 01.30 over RS485, 2026-12-26, the
    # capability test's check: tracker 2 swept from 81 V to 839 V.
    #   sh15t-3p-anonymous-anon-150953-battery-sbh100-meter-direct-lan.json
    # The same check, 2026-12-27: Oliver Graf's SH25T on P071 over RS485,
    # tracker 2 from 656 V to 323 V, and an anonymous SH15T on P073 through a
    # WiNet-S, tracker 1 from 608 V to 222 V.
    #   sh25t-b000v000p071-3p-oliver-graf-anon-112917-battery-sbh400-meter-rs485.json
    #   sh15t-b000v000p073-3p-anonymous-anon-400533-battery-sbh200-winet-lan.json
    # And brucesm's SH15T on PEARL-H 01.31 through a WiNet-S, 2026-12-26:
    # tracker 1 from 327 V to 780 V.
    #   sh15t-3p-brucesm-anon-307672-battery-sbh400-winet-wlan.json
    # And the anonymous SH10RT-V112 on 95.01 through a WiNet-S, 2026-12-29:
    # tracker 1 from 451 V to 274 V.
    #   sh10rt-v112-3p-anonymous-anon-927333-battery-sbr096-winet-wlan.json
    # And an anonymous MG6RL on BARITE-H P021 through a WiNet-S2, 2026-12-31,
    # the first MG read: tracker 2 from 297 V to 137 V. Keyed by version 1:
    # the integration's own read of 13250 is empty through that dongle.
    #   mg6rl-1p-anonymous-anon-985102-battery-unknown-winet-lan-3.json
    # And JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2027-01-02: tracker 2 from 423 V to 312 V. Keyed by version 1: 13250
    # never answers on 51.04.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2.json
    Capability.GLOBAL_MPP_SCAN_CONTROL: frozenset(
        {
            "BARITE-H_01011.01.21",
            "PEARL-H_01011.01.30",
            "PEARL-H_01011.01.31",
            "PEARL-H_B000.V000.P071",
            "PEARL-H_B000.V000.P073",
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.01",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
        }
    ),
    # The clock set a minute ahead in one write, running on from there, and set
    # back by its offset (the capability test's check):
    # the maintainer's SH10RT on P020 over the cable, 2026-12-29: 59.4 s of
    # 60 s, and back within 0.2 s (wiki raw: mkaiser-inverter-clock-2026-12-29).
    # Rittek's SH8.0RT-V112 on 95.03 over the cable, 2026-12-30: 59.5 s of
    # 60 s, running on from there.
    #   sh80rt-v112-3p-rittek-anon-763725-battery-sbr096-meter-direct-lan.json
    # gerd's SH8.0RT-V112 on P022 and bar12's SH10RT-20 on P023, both over the
    # cable, 2026-12-31: the clock moved 59 s and ran on for 12 s (gerd's
    # ...-meter-direct-lan-5.json, bar12's ...-meter-direct-lan-3.json; wiki
    # raw: hardware-session-2026-12-31).
    # Adam Grieger's SH25T on P071 through a WiNet-S2, 2027-01-02: 59 s of 60 s,
    # running on for 12 s, which a dongle's stale copy cannot (#839).
    #   sh25t-b000v000p071-3p-adam-grieger-anon-542140-battery-sungrow-winet-lan-3.json
    # JP's SH10RT-V112 on 51.04 over the cable behind a Modbus proxy,
    # 2027-01-02: 59.5 s of 60 s, running on for 12 s; keyed by version 1.
    #   sh10rt-v112-3p-jp-anon-035020-battery-sbr128-meter-winet-lan-2.json
    Capability.CLOCK_CONTROL: frozenset(
        {
            "PEARL-H_B000.V000.P071",
            "SAPPHIRE-H_01011.51.04",
            "SAPPHIRE-H_01011.95.03",
            "SAPPHIRE-H_B001.V000.P020",
            "SAPPHIRE-H_B001.V000.P022",
            "SAPPHIRE-H_B001.V000.P023",
        }
    ),
}

#: The read a confirmed write also needs, so a firmware entry can never grant
#: control over a register this particular device does not answer.
CONTROL_REQUIRES: dict[Capability, Capability] = {
    Capability.EV_CHARGER_CONTROL: Capability.EV_CHARGER,
    Capability.EV_CHARGER_WINDOW_CONTROL: Capability.EV_CHARGER,
    # 13080 sits in the block every inverter is polled for; what its running
    # out ends is a battery command.
    Capability.EMS_HEARTBEAT_CONTROL: Capability.BATTERY,
    Capability.PV_GENERATION_CUT_CONTROL: Capability.PV_GENERATION_CUT,
    Capability.FORCED_STARTUP_CONTROL: Capability.FORCED_STARTUP,
    Capability.SITE_IMPORT_LIMIT_CONTROL: Capability.SITE_IMPORT_LIMIT,
    Capability.FORCED_CHARGING_CONTROL: Capability.FORCED_CHARGING,
    Capability.DISCHARGE_SCHEDULE_CONTROL: Capability.DISCHARGE_SCHEDULE,
    Capability.GLOBAL_MPP_SCAN_CONTROL: Capability.GLOBAL_MPP_SCAN,
    Capability.CLOCK_CONTROL: Capability.CLOCK,
}


def firmware_strings(firmware: str | Iterable[str | None] | None) -> tuple[str, ...]:
    """Return the firmware strings worth matching, trimmed and non-empty.

    A device reports two that move independently: 2582
    (`SAPPHIRE-H_01011.95.14`) and 13250 (`SAPPHIRE-H_B001.V000.P023`). Their
    formats never coincide, so a table keyed by exact strings can mix both.
    """
    if firmware is None:
        return ()
    values = (firmware,) if isinstance(firmware, str) else tuple(firmware)
    return tuple(v.strip() for v in values if v and v.strip())


def absent_on_firmware(
    firmware: str | Iterable[str | None] | None,
) -> frozenset[Capability]:
    """Return what this firmware was measured not to have; see `ABSENT_ON_FIRMWARE`.

    Matched exactly after trimming, because the next version up is unmeasured.
    Either firmware string may match.
    """
    found: set[Capability] = set()
    for value in firmware_strings(firmware):
        found |= ABSENT_ON_FIRMWARE.get(value, frozenset())
    return frozenset(found)


def confirmed_on_firmware(
    firmware: str | Iterable[str | None] | None,
) -> frozenset[Capability]:
    """Return the writes confirmed on this firmware; see `CONFIRMED_ON_FIRMWARE`."""
    values = set(firmware_strings(firmware))
    return frozenset(
        capability
        for capability, versions in CONFIRMED_ON_FIRMWARE.items()
        if values & versions
    )


def awaiting_test(
    resolved: frozenset[Capability],
    firmware: str | Iterable[str | None] | None,
) -> frozenset[Capability]:
    """Return the controls this device lacks only for want of a watched write.

    Each is in `CONFIRMED_ON_FIRMWARE` on some other firmware (one with none
    yet is not awaited: nothing says the write works anywhere), and `resolve`
    would grant it here -- the read it acts on answered, nothing withholds
    it -- were this firmware among those a test watched it work on. What the
    dashboard counts when it asks for the extended test.
    """
    confirmed = confirmed_on_firmware(firmware)
    return frozenset(
        capability
        for capability, versions in CONFIRMED_ON_FIRMWARE.items()
        if versions
        and capability not in confirmed
        and CONTROL_REQUIRES.get(capability) in resolved
        and WITHHELD_FROM.get(capability) not in resolved
    )


#: A confirmed write withheld from a device that has the other capability,
#: whatever its firmware. At fwitten's cluster on P023, 32998 stored five caps
#: and limited nothing, on the master, the slave and both, while it held on
#: every lone inverter (wiki: register-32998). A control that is accepted and
#: ignored is worse than none, so a cluster member keeps the read-only sensor.
WITHHELD_FROM: dict[Capability, Capability] = {
    Capability.SITE_IMPORT_LIMIT_CONTROL: Capability.CLUSTER_MEMBER,
}


#: A capability to a register that is present only when it is. The
#: specification defines 0xFFFF as "unavailable", so a field decoding to None
#: is the device saying the feature is not there — which beats any table.
PROBES: dict[Capability, tuple[str, ...]] = {
    Capability.MPPT3: ("mppt3_voltage", "mppt3_current"),
    Capability.MPPT4: ("mppt4_voltage", "mppt4_current"),
    Capability.THREE_PHASE: ("phase_b_voltage", "phase_c_voltage"),
    Capability.BATTERY: ("battery_voltage", "battery_level"),
    Capability.METER_DIRECT: ("meter_phase_a_active_power",),
    # Voltage alone, and only phase A: a real meter on a live grid never reads
    # 0 V, where a current of 0 A is an ordinary night.
    Capability.METER_PHASE_MEASUREMENTS: ("meter_phase_a_voltage",),
    Capability.FIRMWARE_VERSIONS: ("inverter_firmware_version",),
    Capability.SUB_CONTROLLER_FIRMWARE: ("sungrow_version_3",),
    Capability.BATTERY_FIRMWARE: ("sungrow_version_4_sungrow_battery",),
    Capability.BATTERY_START_POWER: ("battery_charging_start_power",),
    Capability.ACTIVE_POWER_LIMIT: ("active_power_limitation_raw",),
    Capability.METER_CHANNEL_2: ("meter_channel_2_total_active_power",),
    Capability.FEED_IN_LIMITATION_RATIO: ("feed_in_limitation_ratio",),
    Capability.PV_POWER_LIMITATION: ("pv_power_limitation_raw",),
    Capability.FORCED_STARTUP: ("forced_startup_under_low_soc_raw",),
    Capability.PV_GENERATION_CUT: ("pv_generation_cut_raw",),
    Capability.SITE_IMPORT_LIMIT: ("site_import_power_limit",),
    Capability.CLUSTER_MEMBER: ("cluster_mode_raw",),
    Capability.EV_CHARGER: ("ev_charger_mode_raw",),
    Capability.EV_CHARGER_PORT: ("ev_charger_access_port_raw",),
    Capability.FORCED_CHARGING: ("forced_charging_raw",),
    Capability.DISCHARGE_SCHEDULE: ("weekend_discharge_raw",),
    Capability.GLOBAL_MPP_SCAN: ("global_mpp_scan_raw",),
    Capability.CLOCK: tuple(
        f"system_clock_{part}"
        for part in ("year", "month", "day", "hour", "minute", "second")
    ),
    Capability.ENERGY_HISTORY: tuple(
        f"pv_generation_month_{month:02d}" for month in range(1, 13)
    ),
}

#: The two codes every Sungrow mode register uses.
MODE_CODES: frozenset[int] = frozenset({MODE_ENABLED, MODE_DISABLED})

#: Capabilities granted only by one of a closed set of codes.
#:
#: Stricter than `ZERO_MEANS_ABSENT`, for registers outside the
#: specification: its sentinel is not promised there, and a dongle answers 0
#: where the inverter answers 0xFFFF. A mode register that holds neither mode
#: code is not one this integration knows how to drive; 0x55 in the cluster
#: register means "no"; a charging mode nobody has named, or the access port
#: at Off, says no wallbox is managed.
GRANTED_ONLY_BY: dict[Capability, frozenset[int]] = {
    Capability.PV_GENERATION_CUT: MODE_CODES,
    Capability.FORCED_CHARGING: MODE_CODES,
    Capability.DISCHARGE_SCHEDULE: MODE_CODES,
    Capability.GLOBAL_MPP_SCAN: MODE_CODES,
    Capability.CLUSTER_MEMBER: frozenset({MODE_ENABLED}),
    Capability.EV_CHARGER: frozenset(ev_charger.MODES),
    Capability.EV_CHARGER_PORT: frozenset(ev_charger.ACCESS_PORTS),
}


#: Capabilities that an all-zero answer must **not** grant.
#:
#: This is the numeric twin of the empty-string case `present()` handles: a
#: reading of nothing arriving as a value. Two independent sources of it have
#: been measured, and they need the same treatment for different reasons.
#:
#: **A cluster member with no hardware of its own answers zero.** Found on a
#: real master/slave pair, where the slave inverter has no battery and answers
#: 0 for voltage, level, temperature and capacity alike -- so the probe
#: granted `BATTERY` and the whole 13xxx block became entities reporting zero
#: forever. A lone inverter without storage answers 0xFFFF and never had the
#: problem, which is why only a cluster exposes it.
#:
#: **A WiNet-S substitutes zero for the specification's sentinel.** Measured
#: on one inverter read both ways on 2026-09-08: on its own LAN port MPPT3,
#: MPPT4 and the second meter channel all answered 0xFFFF, correctly absent;
#: through the dongle the same registers answered 0, which granted all three
#: and created **ten entities reporting zero forever**. Most users are behind
#: a dongle, so this is the wider of the two problems.
#:
#: Zero is only read as absence when **every** register of the capability is
#: zero. A flat battery reports level 0 at its nominal voltage, so level alone
#: must never decide it.
#:
#: For MPPT and meter channels, "absent" is a conclusion rather than a fact:
#: a real third tracker reads 0 V at night, and a real second meter channel
#: reads 0 W when nothing flows through it. Denying them is still right,
#: because the recovery is automatic and the alternative is not. Capabilities
#: are re-probed after every poll and the integration reloads when they
#: **grow**, so the first non-zero reading creates the entities -- an inverter
#: set up after dark gets its MPPT3 sensors at sunrise, and keeps them through
#: every later night (`KEPT_ONCE_SEEN`). Granting on zero has
#: no such recovery: nothing ever removes an entity, and a permanently empty
#: one is left for its owner to delete.
#:
#: Deliberately not conditional on the transport, though the transport is
#: knowable (register 6100). A rule that reads the same everywhere is easier
#: to reason about than one that changes behind a dongle, and the only cost of
#: applying it to a direct connection is the sunrise case above.
ZERO_MEANS_ABSENT: frozenset[Capability] = frozenset(
    {
        Capability.BATTERY,
        Capability.MPPT3,
        Capability.MPPT4,
        Capability.METER_CHANNEL_2,
        # A third source of the same zero, and the safest of them to read as
        # absence: the grid's own voltage is not zero while it is there.
        # See the capability's docstring for the five dongle paths.
        Capability.METER_PHASE_MEASUREMENTS,
        # Every month of this year at 0 kWh is a block that is not there.
        Capability.ENERGY_HISTORY,
        # There is no month 0.
        Capability.CLOCK,
        # 32998 refuses 0, so a 0 never came from the inverter.
        Capability.SITE_IMPORT_LIMIT,
    }
)


#: The trackers kept once they have carried a string. A third tracker reads
#: 0 V and 0 A every night, which `ZERO_MEANS_ABSENT` cannot tell from a
#: dongle's zero for a tracker that is not there, so an entry set up or
#: reloaded after dark lost its MPPT3 entities until sunrise (#831). Once the
#: probe has granted one, its owner keeps it (`seen`), and from then on an
#: all-zero answer is a night, not absence. The sentinel still is absence.
#: Not the battery, the second meter channel or the phase measurements: none
#: of them goes to zero on a schedule.
KEPT_ONCE_SEEN: frozenset[Capability] = frozenset({Capability.MPPT3, Capability.MPPT4})


#: A signed register of all ones, which is absence for the same capabilities.
#: An SH6.0RS answers 0xFFFFFFFF at all four registers of the second meter
#: channel it does not have (icefest's, P066), not the S32 sentinel
#: 0x7FFFFFFF. It is not declared a sentinel, because -1 W is a reading; a
#: channel that is there reads something else on the next poll.
ALL_ONES = -1


def probe(
    read: Callable[[str], object], seen: frozenset[Capability] = frozenset()
) -> frozenset[Capability]:
    """Return the capabilities whose registers actually answered.

    `read` returns a register's decoded value, or None where the inverter
    reported the specification's "unavailable" sentinel. A capability counts
    as present when every register it needs came back with a value: a
    two-tracker inverter answers 0xFFFF for MPPT3 forever, and that is the
    device telling us, which is better evidence than any table.

    Some hardware reports its absence as zeros instead of that sentinel; for
    the capabilities in `ZERO_MEANS_ABSENT`, an all-zero answer is therefore
    read as absence too -- except for a tracker in `seen` (`KEPT_ONCE_SEEN`),
    which has carried a string on this device before.
    """
    kept = seen & KEPT_ONCE_SEEN
    found: set[Capability] = set()
    for capability, fields in PROBES.items():
        try:
            values = [read(field) for field in fields]
        except AttributeError:
            continue
        if not values or any(v is None for v in values):
            continue
        if (
            capability in ZERO_MEANS_ABSENT
            and capability not in kept
            and all(v in (0, ALL_ONES) for v in values)
        ):
            continue
        codes = GRANTED_ONLY_BY.get(capability)
        if codes is not None and not all(v in codes for v in values):
            continue
        found.add(capability)
    return frozenset(found)


def resolve(
    output_type: int | None = None,
    probed: frozenset[Capability] | None = None,
    firmware: str | Iterable[str | None] | None = None,
    confirmed_here: frozenset[Capability] = frozenset(),
) -> frozenset[Capability]:
    """Work out what a device has, from what it said and what answered.

    What answered a probe is what the device has, and register 5002 decides
    the phases outright. The family table (`known_absent`) takes no part: it
    is a record of bug reports, not a specification, so it could only ever
    remove what a probe found, and a device that answers is the better
    authority. It is published beside the probe instead, in the diagnostics
    and `doc/compatibility.md`, where a contradiction is a finding.

    A write in `CONFIRMED_ON_FIRMWARE` is added last, and only where the read
    it acts on is among the result: a firmware entry says the write does what
    it should, and only the device can say the register is there. One in
    `WITHHELD_FROM` is left out where the device is known not to obey it.
    `confirmed_here` is what this device's own capability test watched work
    (`capability_test.unlock`), granted under the same two conditions.
    """
    resolved = set(probed or frozenset())
    if output_type is not None:
        if output_type in (1, 2):
            resolved.add(Capability.THREE_PHASE)
        else:
            resolved.discard(Capability.THREE_PHASE)
    return grant(frozenset(resolved), confirmed_on_firmware(firmware) | confirmed_here)


def grant(
    resolved: frozenset[Capability], controls: Iterable[Capability]
) -> frozenset[Capability]:
    """Add the confirmed controls whose read answered and nothing withholds."""
    granted = set(resolved)
    for capability in controls:
        if CONTROL_REQUIRES.get(capability) not in resolved:
            continue
        if WITHHELD_FROM.get(capability) in resolved:
            continue
        granted.add(capability)
    return frozenset(granted)


def with_sungrow_battery(
    capabilities: frozenset[Capability],
    *,
    pack_found: bool,
    capacity_kwh: float | None,
    battery_firmware: object = None,
) -> frozenset[Capability]:
    """Return `capabilities`, with `SUNGROW_BATTERY` where the model is proven.

    Two signals, both required: a pack answered on its own unit
    (`battery.probe_units`), and the inverter's capacity register names a
    model. Either alone is not enough -- a capacity alone fits a third-party
    pack of the same size, and a pack alone has no size. The battery's
    firmware string (13280) says which family to look in, and an SBH needs its
    word: two SBRs of different sizes can add up to an SBH's capacity. With
    it, a capacity above the family's largest model is parallel stacks
    (`is_sungrow_capacity`), which is how 5639 reports them.
    """
    if not pack_found or not is_sungrow_capacity(
        capacity_kwh, family_of(battery_firmware)
    ):
        return capabilities
    return capabilities | {Capability.SUNGROW_BATTERY}
