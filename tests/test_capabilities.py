"""What a device exposes, resolved from model, register and probe.

The reference diagnosis is the anchor: an SH10RT that reports three phases,
answers MPPT1 and MPPT2, returns 0xFFFF for MPPT3 and MPPT4, has a meter
directly wired and a third-party battery. If the model says one thing and that
machine says another, the machine wins.
"""

from __future__ import annotations

import pytest

from sungrow_modbus.const import DEVICE_TYPES
from sungrow_modbus.hybrid_inverter import registers
from sungrow_modbus.hybrid_inverter.capabilities import (
    ABSENT_ON_FIRMWARE,
    ZERO_MEANS_ABSENT,
    Capability,
    Family,
    awaiting_test,
    family_for,
    known_absent,
    probe,
    resolve,
)

SH10RT = 0x0E03
SH10RS = 0x0D1B
MG5RL = 0x0D27
SH15T = 0x0E25
SH5K_30 = 0x0D0C


@pytest.mark.parametrize(
    ("code", "family"),
    [
        (SH10RT, Family.RT),
        (SH10RS, Family.RS),
        (MG5RL, Family.MG),
        (SH15T, Family.T),
        (SH5K_30, Family.K),
        (0x0E0F, Family.RT),  # SH10RT-V112, a variant inside the RT block
        (0x0D2A, Family.MG),  # MG10RL, added to the specification in V1.1.11
        # The interleaved 0x0D2x block, which is the whole reason family is
        # resolved from the model name and not from a code range. MG runs to
        # 0x0D2A, SH*RL takes 0x0D2B-0x0D2E, and MG resumes above it.
        (0x0D2B, Family.RL),  # SH5RL, immediately after MG10RL
        (0x0D2E, Family.RL),  # SH10RL, immediately before MG12RL
        (0x0D2F, Family.MG),  # MG12RL, above the SH*RL block
        (0x0D31, Family.MG),  # MG7.5RL, higher still
        (0x0D41, Family.RL),  # SH3RL, a second SH*RL block
        (0x0E51, Family.CX),  # SH50CX
        (0x0E3D, Family.CX),  # SH125CX
        (0x0E53, Family.TL),  # MG10TL: an MG by name, a group of its own by remark
        (0x0E57, Family.TL),  # MG25TL
    ],
)
def test_families_are_recognised(code: int, family: Family) -> None:
    assert family_for(code) is family


def test_every_model_in_the_table_has_a_family() -> None:
    """No model may fall through the rules unclassified.

    This is the test the code-range classifier did not have. Nine models
    arrived between V1.1.12 and V1.1.16 outside every range it knew, and
    nothing failed -- they simply resolved to None and lost their capability
    gating silently.
    """
    unclassified = {
        f"0x{code:04X}": name
        for code, name in DEVICE_TYPES.items()
        if family_for(code) is None
    }
    assert not unclassified, f"models with no family: {unclassified}"


def test_no_single_phase_model_is_classified_three_phase() -> None:
    """The specific wrong answer a widened MG range would have given.

    SH5RL to SH10RL sit between MG10RL and MG12RL in the code space. Reaching
    MG12RL by extending the MG range would have swept them up, and MG is
    three-phase while SH*RL is not -- so four single-phase inverters would
    have been told they had a phase B and a phase C.
    """
    for code in (0x0D2B, 0x0D2C, 0x0D2D, 0x0D2E, 0x0D41, 0x0D42, 0x0D43):
        assert Capability.THREE_PHASE in known_absent(code), (
            f"0x{code:04X} ({DEVICE_TYPES[code]}) is single-phase"
        )
    # And the MG models around them keep their three phases.
    for code in (0x0D2A, 0x0D2F, 0x0D31):
        assert Capability.THREE_PHASE not in known_absent(code), (
            f"0x{code:04X} ({DEVICE_TYPES[code]}) is three-phase"
        )


def test_the_specifications_model_exclusions_are_recorded() -> None:
    """The remarks column of V1.1.16, which is where these facts live.

    Register 13089/13090 excludes "MG5-12RL and SH3-10RL" and "SH50~125CX" --
    and notably *not* the RS models, which another project gates to a
    different register pair on exactly those models.
    """
    for code in (0x0D31, 0x0D2D, 0x0E51):  # MG7.5RL, SH8RL, SH50CX
        assert Capability.ACTIVE_POWER_LIMIT in known_absent(code)
    for code in (0x0D1B, 0x0E03):  # SH10RS, SH10RT
        assert Capability.ACTIVE_POWER_LIMIT not in known_absent(code)
    # Reg 13017 excludes only the CX series.
    assert Capability.FORCED_STARTUP in known_absent(0x0E51)
    assert Capability.FORCED_STARTUP not in known_absent(0x0E03)


def test_an_unknown_code_has_no_family_and_no_assumptions() -> None:
    # A model nobody has written down should be probed, not assumed crippled.
    assert family_for(0xBEEF) is None
    assert known_absent(0xBEEF) == frozenset()
    assert known_absent(None) == frozenset()


def test_the_yaml_comments_became_gates() -> None:
    # "only for SH*T inverters with 3 MPPTs"
    assert Capability.MPPT3 in known_absent(SH10RT)
    assert Capability.MPPT3 not in known_absent(SH15T)
    # "only for inverters with 4 MPPTs (SH8|10RS)"
    assert Capability.MPPT4 not in known_absent(SH10RS)
    assert Capability.MPPT4 in known_absent(SH10RT)
    # "MG5-6RL is not supported."
    assert Capability.ACTIVE_POWER_LIMIT in known_absent(MG5RL)
    # "not available on SHxRS as per issue #743"
    assert Capability.BATTERY_START_POWER in known_absent(SH10RS)
    # "NOTE: SH3.0-10RS and MG5-6RL are NOT supported"
    assert Capability.FIRMWARE_VERSIONS in known_absent(SH10RS)
    assert Capability.FIRMWARE_VERSIONS in known_absent(MG5RL)
    assert Capability.FIRMWARE_VERSIONS not in known_absent(SH10RT)


def test_register_5002_decides_the_phases() -> None:
    # 3P4L and 3P3L are three-phase, whatever answered the phase probe.
    assert Capability.THREE_PHASE in resolve(output_type=1)
    assert Capability.THREE_PHASE in resolve(output_type=2)
    # And single phase is taken at its word over a probe that said otherwise.
    probed = frozenset({Capability.THREE_PHASE})
    assert Capability.THREE_PHASE not in resolve(output_type=0, probed=probed)


def test_the_family_table_never_removes_what_answered() -> None:
    # The table is a record of bug reports, not a specification: an RT is
    # recorded without a third tracker, and one that answers keeps it.
    assert Capability.MPPT3 in known_absent(SH10RT)
    assert Capability.MPPT3 in resolve(probed=frozenset({Capability.MPPT3}))


def test_a_mixed_family_is_not_recorded_without_a_third_tracker() -> None:
    # MG5RL and MG6RL have two trackers, MG7.5RL and up three.
    assert Capability.MPPT3 not in known_absent(MG5RL)


def test_the_reference_inverter_resolves_as_measured() -> None:
    # Read from the maintainer's SH10RT: three phase, two MPPTs, meter wired
    # directly, a battery present but a Pylontech rather than an SBR.
    probed = frozenset(
        {Capability.METER_DIRECT, Capability.BATTERY, Capability.FIRMWARE_VERSIONS}
    )
    resolved = resolve(output_type=1, probed=probed)

    assert Capability.THREE_PHASE in resolved
    assert Capability.METER_DIRECT in resolved
    assert Capability.BATTERY in resolved
    assert Capability.FIRMWARE_VERSIONS in resolved
    assert Capability.MPPT3 not in resolved
    assert Capability.MPPT4 not in resolved
    assert Capability.SUNGROW_BATTERY not in resolved


def _reads(values: dict[str, object]):
    """Return a `read` for `probe`, raising for a field the library lacks."""

    def read(field: str) -> object:
        if field not in values:
            raise AttributeError(field)
        return values[field]

    return read


def test_a_battery_that_answers_is_probed_as_present() -> None:
    probed = probe(_reads({"battery_voltage": 199.2, "battery_level": 100.0}))
    assert Capability.BATTERY in probed


def test_a_cluster_slave_reporting_all_zeros_has_no_battery() -> None:
    # Measured on a real master/slave pair of SH10RT-V112: the battery is
    # wired to the master, and the slave answers 0 for voltage, level,
    # temperature and capacity alike rather than the specification's 0xFFFF.
    # Zero decodes to a value, so taken as one it would grant BATTERY and
    # create the whole 13xxx block as entities reporting zero forever.
    probed = probe(_reads({"battery_voltage": 0.0, "battery_level": 0.0}))
    assert Capability.BATTERY not in probed


def test_a_second_meter_channel_of_all_ones_is_not_there() -> None:
    # icefest's SH6.0RS on P066: 0xFFFFFFFF, -1 W, at 13200-13207.
    field = registers.InverterMeterChannel2.meter_channel_2_total_active_power
    value = field.decode([0xFFFF, 0xFFFF])
    name = "meter_channel_2_total_active_power"
    assert Capability.METER_CHANNEL_2 not in probe(_reads({name: value}))
    assert Capability.METER_CHANNEL_2 in probe(_reads({name: -2}))


def test_an_active_power_limit_that_is_not_there_grants_nothing() -> None:
    # Every SH-RS diagnosed answers 0xFFFF at 13089 and 13090: a limit of
    # 6553.5 % before the sentinel was declared.
    block = registers.InverterFastHolding
    mode = block.active_power_limitation_raw.decode([0xFFFF])
    assert block.active_power_limitation_ratio_raw.decode([0xFFFF]) is None
    probed = probe(_reads({"active_power_limitation_raw": mode}))
    assert Capability.ACTIVE_POWER_LIMIT not in probed


def test_an_inverter_without_a_meter_has_no_meter_phases() -> None:
    # Measured at four houses: 0xFFFF for the voltages, 0x7FFF for the
    # currents, read as -0.1 V and 327.67 A before both were declared.
    block = registers.InverterBackupAndMeterPhases
    for phase in "abc":
        fields = block.declared_fields
        assert fields[f"meter_phase_{phase}_voltage"].decode([0xFFFF]) is None
        assert fields[f"meter_phase_{phase}_current"].decode([0x7FFF]) is None
    voltage = block.meter_phase_a_voltage
    probed = probe(_reads({"meter_phase_a_voltage": voltage.decode([0xFFFF])}))
    assert Capability.METER_PHASE_MEASUREMENTS not in probed


def test_a_single_phase_inverter_has_no_backup_power_on_phase_b() -> None:
    # icefest's SH6.0RS answers 0x7FFF for phases B and C, shown as 32767 W.
    fields = registers.InverterBackupAndMeterPhases.declared_fields
    assert fields["backup_phase_b_power"].decode([0x7FFF]) is None
    assert fields["backup_phase_b_power"].decode([0xFFFF]) == -1


def test_a_flat_battery_is_still_a_battery() -> None:
    # Level 0 is a reading, not an absence: a pack discharged to its floor
    # still reports its voltage. Only the whole block being zero is absence,
    # which is why level alone must never decide it.
    probed = probe(_reads({"battery_voltage": 180.4, "battery_level": 0.0}))
    assert Capability.BATTERY in probed


def test_the_unavailable_sentinel_is_still_how_a_lone_inverter_says_no() -> None:
    # The pre-existing path, unchanged: None is what the library decodes
    # 0xFFFF to, and an inverter fitted without storage answers that.
    probed = probe(_reads({"battery_voltage": None, "battery_level": None}))
    assert Capability.BATTERY not in probed


def test_a_slave_answering_zero_volts_beside_the_sentinel_has_no_battery() -> None:
    # fwitten's battery-less slave on SAPPHIRE-H_B001.V000.P023: voltage 0,
    # level 0xFFFF. Decoded through the real field, because the bug was the
    # field: without its sentinel 0xFFFF read 6553.5 % and granted BATTERY.
    level = registers.InverterMediumInput.battery_level
    assert level.decode([0xFFFF]) is None
    assert level.decode([1000]) == 100.0
    values = {"battery_voltage": 0.0, "battery_level": level.decode([0xFFFF])}
    assert Capability.BATTERY not in probe(_reads(values))


def test_zero_is_read_as_absence_only_where_it_was_measured_to_mean_that() -> None:
    # The rule is still confined to ZERO_MEANS_ABSENT rather than applied to
    # every probe -- three-phase output, the firmware strings and the power
    # limits all legitimately read zero.
    probed = probe(_reads({"phase_b_voltage": 0.0, "phase_c_voltage": 0.0}))
    assert Capability.THREE_PHASE in probed
    assert Capability.THREE_PHASE not in ZERO_MEANS_ABSENT


def test_a_dongles_zeros_do_not_invent_trackers_or_a_second_meter() -> None:
    """Measured on one inverter read both ways, 2026-09-08.

    On its own LAN port MPPT3, MPPT4 and the second meter channel answered
    0xFFFF -- correctly absent. Through its WiNet-S the same registers
    answered 0, which granted all three and created ten entities reporting
    zero forever. Most users are behind a dongle, so this is the common case
    rather than the exotic one.
    """
    probed = probe(
        _reads(
            {
                "mppt3_voltage": 0.0,
                "mppt3_current": 0.0,
                "mppt4_voltage": 0.0,
                "mppt4_current": 0.0,
                "meter_channel_2_total_active_power": 0,
            }
        )
    )

    assert Capability.MPPT3 not in probed
    assert Capability.MPPT4 not in probed
    assert Capability.METER_CHANNEL_2 not in probed


def test_a_tracker_at_zero_volts_is_denied_and_then_granted_at_sunrise() -> None:
    """The cost of the rule, and why it is affordable.

    A real third tracker reads 0 V at night, so an inverter set up after dark
    is denied MPPT3 -- which would be unacceptable if it were permanent. It is
    not: capabilities are re-probed after every poll and the entry reloads when
    they **grow**, so the first non-zero reading creates the entities.

    Granting on zero has no matching recovery. Nothing ever removes an entity,
    so a wrongly created one is permanent and manual to clean up, which is the
    asymmetry that decides this.
    """
    night = probe(_reads({"mppt3_voltage": 0.0, "mppt3_current": 0.0}))
    assert Capability.MPPT3 not in night

    morning = probe(_reads({"mppt3_voltage": 412.5, "mppt3_current": 3.1}))
    assert Capability.MPPT3 in morning
    # Growth is what the coordinator reloads on.
    assert morning - night == {Capability.MPPT3}


def test_a_tracker_seen_before_survives_a_night_of_zeros() -> None:
    """#831: an update after dark took an SH15T's MPPT3 away until sunrise.

    Once the entry has seen the tracker carry a string, a night's zeros are a
    night; the sentinel is still absence, and the rule holds only for trackers.
    """
    seen = frozenset({Capability.MPPT3, Capability.METER_CHANNEL_2})
    night = probe(
        _reads(
            {
                "mppt3_voltage": 0.0,
                "mppt3_current": 0.0,
                "meter_channel_2_total_active_power": 0,
            }
        ),
        seen,
    )
    assert Capability.MPPT3 in night
    assert Capability.METER_CHANNEL_2 not in night

    sentinel = probe(_reads({"mppt3_voltage": None, "mppt3_current": None}), seen)
    assert Capability.MPPT3 not in sentinel


def test_the_meter_phase_registers_read_zero_through_a_dongle() -> None:
    """Every WiNet-S path in the committed diagnoses, five houses.

    Read alone, 5741 and 5744 are refused; inside the pooled block the library
    actually reads, they answer zero -- six entities at 0 V and 0 A forever.
    A meter on a live grid does not read 0 V, so zero is safe to deny on.
    """
    dongle = probe(_reads({"meter_phase_a_voltage": 0.0}))
    cable = probe(_reads({"meter_phase_a_voltage": 231.7}))

    assert Capability.METER_PHASE_MEASUREMENTS not in dongle
    assert Capability.METER_PHASE_MEASUREMENTS in cable


def test_firmware_absence_is_an_exact_measured_version() -> None:
    """Keyed exactly: 95.13 is not 95.03, and undiagnosed firmware is not gated.

    #756 blames 95.14 for the meter phase registers, and bar12 reads them on
    95.14 -- the reason a bug report alone does not make an entry.
    """
    gated = known_absent(SH10RT, "SAPPHIRE-H_01011.95.03")
    assert {Capability.FIRMWARE_VERSIONS, Capability.METER_CHANNEL_2} <= gated
    assert Capability.FIRMWARE_VERSIONS not in known_absent(
        SH10RT, "SAPPHIRE-H_01011.95.13"
    )
    assert known_absent(None, None) == frozenset()
    # Not on the reports that blame a firmware (#756): only the K machines
    # measured never to answer the block, each in rounds of its own.
    assert {
        version
        for version, absent in ABSENT_ON_FIRMWARE.items()
        if Capability.METER_PHASE_MEASUREMENTS in absent
    } == {"LCD_SH5K-30_V01_V01_O", "LCD_SH5K-30_V01_V01_U", "LCD_SH5K-V13_V40"}


def test_every_firmware_entry_names_a_committed_document() -> None:
    """The rule for getting into the table, enforced: evidence, not a report."""
    from pathlib import Path

    source = (
        Path(__file__).resolve().parent.parent
        / "src/sungrow_modbus/hybrid_inverter/capabilities.py"
    ).read_text(encoding="utf-8")
    diagnoses = Path(__file__).resolve().parent.parent / "device-diagnosis" / "results"
    block = source.split("ABSENT_ON_FIRMWARE: dict", 1)[1].split("\n}\n", 1)[0]
    # Each entry cites the documents in the comment lines above it, back to
    # the entry before; every one of them has to carry that version.
    citations: dict[str, list[str]] = {}
    pending: list[str] = []
    for line in block.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") and stripped.endswith(".json"):
            pending.append(stripped.lstrip("#").strip())
        elif stripped.startswith('"'):
            citations[stripped.split('"')[1]] = pending
            pending = []
    assert set(citations) == set(ABSENT_ON_FIRMWARE)
    for version, cited in citations.items():
        assert cited, f"{version} cites no diagnosis"
        for name in cited:
            path = next(
                (
                    diagnoses / directory / name
                    for directory in ("inverter", "wallbox")
                    if (diagnoses / directory / name).exists()
                ),
                None,
            )
            assert path is not None, name
            assert version in path.read_text(encoding="utf-8"), name


SBR, SBH = "SBRBCU-S_22011.01.30", "SBHBCU-S_22011.04.09"


@pytest.mark.parametrize(
    ("pack_found", "capacity", "firmware", "granted"),
    [
        (True, 9.6, SBR, True),  # SBR096 on its own unit
        (True, 16.0, None, True),  # SBR160, its firmware unread
        (True, 20.27, SBH, True),  # Mike Grant's SBH200
        (True, 40.55, SBH, True),  # ra1k-0's SBH400
        (True, 25.34, SBH, True),  # bleughb's SBH250, beside an SBR256
        (True, 35.2, SBR, True),  # an SBR160 and an SBR192 in parallel, no SBH350
        (True, 38.4, SBR, True),  # Adam Grieger's two SBR192 (#839)
        (True, 35.2, None, False),  # an SBH needs the firmware's word
        (False, 9.6, SBR, False),  # no pack answered on a unit of its own
        (True, None, SBH, False),  # a pack, but 5639 did not read
        (True, 7.1, SBR, False),  # a pack whose capacity names no model
    ],
)
def test_sungrow_battery_is_granted_where_the_model_is_proven(
    pack_found, capacity, firmware, granted
) -> None:
    from sungrow_modbus.hybrid_inverter.capabilities import with_sungrow_battery

    base = frozenset({Capability.BATTERY})
    result = with_sungrow_battery(
        base, pack_found=pack_found, capacity_kwh=capacity, battery_firmware=firmware
    )

    assert (Capability.SUNGROW_BATTERY in result) is granted
    assert base <= result


def test_a_tl_is_known_absent_only_where_the_specification_says() -> None:
    """V1.1.17: three registers name "MG10-25TL"; two of the MG*RL's do not.

    So a TL is not an MG: it keeps the active power limit and the feed-in
    ratio, which "MG5-12RL and SH3-10RL" lack, and it has MPPT3 (Appendix 1:
    three trackers). Nothing is vetoed on the registers the document is silent
    about, so they are probed like an unknown model's.
    """
    absent = known_absent(0x0E53)  # MG10TL

    assert absent == {
        Capability.FIRMWARE_VERSIONS,
        Capability.METER_CHANNEL_2,
        Capability.FORCED_CHARGING,
        Capability.MPPT4,
        Capability.PV_POWER_LIMITATION,
    }
    assert not absent & {
        Capability.ACTIVE_POWER_LIMIT,
        Capability.FEED_IN_LIMITATION_RATIO,
        Capability.MPPT3,
    }


def test_a_control_awaits_a_test_only_where_resolve_would_grant_it() -> None:
    """Counted where the read answered and nothing withholds it, not elsewhere."""
    unmeasured = "SAPPHIRE-H_B001.V000.P999"
    has = frozenset({Capability.BATTERY, Capability.SITE_IMPORT_LIMIT})
    assert awaiting_test(has, unmeasured) == {
        Capability.EMS_HEARTBEAT_CONTROL,
        Capability.SITE_IMPORT_LIMIT_CONTROL,
    }
    # Already granted on the firmware a test watched it on.
    on_p023 = awaiting_test(has, "SAPPHIRE-H_B001.V000.P023")
    assert Capability.EMS_HEARTBEAT_CONTROL not in on_p023
    # A cluster member keeps the sensor whatever a test shows.
    member = has | {Capability.CLUSTER_MEMBER}
    assert Capability.SITE_IMPORT_LIMIT_CONTROL not in awaiting_test(member, unmeasured)
    assert awaiting_test(frozenset(), unmeasured) == frozenset()
