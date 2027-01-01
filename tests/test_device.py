"""Decoding tests for the Sungrow SHx device library.

These run entirely against the in-memory mock backend that ships with
modbus-connection, so they need no inverter and no network.
"""

from __future__ import annotations

from modbus_connection import (
    ModbusConnectionError,
    ModbusProtocolError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import Capability, SungrowInverter, model_for
from sungrow_modbus.hybrid_inverter import registers

# "A123456789" left-padded the way the inverter reports it, as 16-bit words.
SERIAL = "A123456789"


def _words(text: str, length: int) -> list[int]:
    """Encode an ASCII string into `length` null-padded registers."""
    raw = text.encode("ascii").ljust(length * 2, b"\x00")
    return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, length * 2, 2)]


@pytest.fixture
def unit(mock_modbus_unit: MockModbusUnit) -> MockModbusUnit:
    """Return a mock unit answering like an SH10RT."""
    mock_modbus_unit.input = {
        4951: [0x0002, 0x0000],  # protocol version, low word first
        4953: _words("SAPPHIRE-H_01011.95.12", 15),
        4968: _words("SAPPHIRE-H_03011.95.12", 15),
        4989: _words(SERIAL, 10),
        4999: 0x0E03,  # SH10RT
        5000: 100,  # x100 -> 10000 W rated
        5016: [0x1B58, 0x0000],  # 7000 W total DC power, low word first
    }
    return mock_modbus_unit


async def test_identity_decodes(unit: MockModbusUnit) -> None:
    """Serial, model code and rated power come back decoded."""
    inverter = SungrowInverter(unit)
    await inverter.async_update_identity()

    assert inverter.serial_number == SERIAL
    assert inverter.device_type_code == 0x0E03
    assert inverter.model == "SH10RT"
    assert inverter.identity.nominal_output_power == 10000
    assert inverter.identity.arm_software == "SAPPHIRE-H_01011.95.12"


async def test_identity_is_one_block_read(unit: MockModbusUnit) -> None:
    """The identity fields pool into a single input-register read."""
    inverter = SungrowInverter(unit)
    await inverter.async_update_identity()

    assert len(unit.read_events) == 1
    event = unit.read_events[0]
    assert event.register_type == "input"
    assert event.address == 4951
    # 4951 to 5001 inclusive: the block grew by one when the output type
    # register was added, and is still a single read.
    assert event.count == 51


async def test_total_dc_power_is_word_swapped(unit: MockModbusUnit) -> None:
    """A 32-bit Sungrow value arrives low word first."""
    inverter = SungrowInverter(unit)
    report = await inverter.async_update_tier("fast")

    assert inverter.fast_input.total_dc_power == 7000
    # Tier 10 covers both the input and holding components.
    assert "fast_input" in report.updated
    assert not report.failed


async def test_unknown_device_type_has_no_model(unit: MockModbusUnit) -> None:
    """An unrecognised code leaves the model unset rather than guessing."""
    unit.input[4999] = 0xBEEF
    inverter = SungrowInverter(unit)
    await inverter.async_update_identity()

    assert inverter.device_type_code == 0xBEEF
    assert inverter.model is None
    assert model_for(None) is None


async def test_failed_component_is_reported_not_raised(
    unit: MockModbusUnit,
) -> None:
    """A block that times out is recorded against its component."""
    unit.fail_read(5016, ModbusTimeoutError("no answer"), register_type="input")
    inverter = SungrowInverter(unit)

    report = await inverter.async_update_tier("fast")

    assert "fast_input" not in report.updated
    assert "fast_input" in report.failed


async def test_an_absent_register_does_not_empty_its_whole_tier(
    unit: MockModbusUnit,
) -> None:
    """Registers 2611 and beyond are unreadable on the reference SH10RT.

    Not silent, not sentinel-valued: a single-register read of 2612 fails with
    a protocol error. They hold two firmware strings, and while they were
    pooled into `slowest_input`'s one 58-register read, those two absent
    registers left all 36 other slowest-tier fields permanently empty -- on
    the maintainer's own inverter.
    `src/sungrow_modbus/hybrid_inverter/layout.py` now reads each on its own,
    so the cost of an absent register is that register.
    """
    for address in (2612, 2628):
        unit.fail_read(
            address,
            ModbusProtocolError("no such register"),
            register_type="input",
        )
    inverter = SungrowInverter(unit)

    report = await inverter.async_update_tier("slowest")

    assert set(report.failed) == {"sub_controller_firmware", "battery_firmware"}
    assert "slowest_input" in report.updated
    # The point of the fix: the tier's other fields carry values.
    assert inverter.slowest_input.sungrow_version_1 is not None


async def test_a_session_closed_after_a_timeout_does_not_abandon_the_tier(
    unit: MockModbusUnit,
) -> None:
    """An SH10RT-V112 at fwitten closes the session after each firmware timeout.

    On its own LAN port, inputs 13249, 13264 and 13279 time out, and the
    inverter then drops the connection, so the *next* read reports a lost
    connection. Read as a dead link, that abandoned the whole slowest tier and
    kept a 0.1.0a5 entry from ever setting up. The read after the drop is
    retried on a fresh connection instead.
    """
    hangs = {13249, 13264, 13279}
    closed = False
    read = unit.read_input_registers

    async def read_like_fwitten(address: int, count: int) -> list[int]:
        nonlocal closed
        if closed:
            closed = False
            raise ModbusConnectionError("Connection lost before response")
        if address in hangs:
            closed = True
            raise ModbusTimeoutError("Response timeout after 10 seconds")
        return await read(address, count)

    unit.read_input_registers = read_like_fwitten  # type: ignore[method-assign]
    inverter = SungrowInverter(unit)

    report = await inverter.async_update_tier("slowest")

    assert set(report.failed) == {
        "firmware_block_battery",
        "firmware_block_communication_module",
        "firmware_block_inverter",
    }
    assert {
        "slowest_input",
        "battery_firmware",
        "sub_controller_firmware",
    } <= report.updated


async def test_a_dead_link_still_fails_the_whole_poll(unit: MockModbusUnit) -> None:
    """One retry per component, and a link that fails it too ends the poll."""
    unit.fail_requests(ModbusConnectionError("connection refused"))
    inverter = SungrowInverter(unit)

    with pytest.raises(ModbusConnectionError):
        await inverter.async_update_tier("slowest")


async def test_a_proxy_holding_the_link_costs_one_block(
    unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The block after a silent one is not lost with it (#813).

    A Modbus proxy repeats a question nobody answers and holds the link
    meanwhile, so whatever is asked next times out as well, although the
    inverter would answer it.
    """
    read = unit.read_input_registers
    held = 0

    async def behind_a_proxy(address: int, count: int) -> list[int]:
        nonlocal held
        if address == 13249:
            held = 1
            raise ModbusTimeoutError("no answer")
        if held:
            held -= 1
            raise ModbusTimeoutError("the proxy still waits for 13249")
        return await read(address, count)

    monkeypatch.setattr(unit, "read_input_registers", behind_a_proxy)
    inverter = SungrowInverter(unit)

    firmware = await inverter.async_update_firmware()
    realtime = await inverter.async_update_tier("realtime")

    assert set(firmware.failed) == {"firmware_block_inverter"}
    assert realtime.updated == {"realtime_input"}
    assert not realtime.failed


async def test_a_reset_session_is_asked_again_in_the_same_poll(
    unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lone session reset costs no reading (#826).

    An SH10RT-V112 on P023 times out a read every few minutes and resets the
    session: the next request meets the reset. A block that answered before is
    asked once more on the new session, so the poll reads it after all.
    """
    inverter = SungrowInverter(unit)
    assert "realtime_input" in (await inverter.async_update_tier("realtime")).updated
    read = unit.read_input_registers
    script = ["timeout", "reset"]

    async def resetting(address: int, count: int) -> list[int]:
        if script:
            step = script.pop(0)
            if step == "timeout":
                raise ModbusTimeoutError("Response timeout after 10.0 seconds")
            raise ModbusConnectionError("Connection reset by peer")
        return await read(address, count)

    monkeypatch.setattr(unit, "read_input_registers", resetting)

    report = await inverter.async_update_tier("realtime")

    assert report.updated == {"realtime_input"}
    assert not report.failed


async def test_a_block_that_never_answered_is_asked_once(
    unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """No second ask for a block with no answer on record.

    Behind a proxy each costs the other clients 20 s (#813).
    """
    read = unit.read_input_registers
    asked: list[int] = []

    async def silent_13249(address: int, count: int) -> list[int]:
        asked.append(address)
        if address == 13249:
            raise ModbusTimeoutError("no answer")
        return await read(address, count)

    monkeypatch.setattr(unit, "read_input_registers", silent_13249)
    inverter = SungrowInverter(unit)

    report = await inverter.async_update_firmware()

    assert set(report.failed) == {"firmware_block_inverter"}
    assert asked.count(13249) == 1


async def test_a_block_that_answered_and_stays_silent_fails_after_one_more_ask(
    unit: MockModbusUnit, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Asked twice, then failed alone while the inverter answers 5000."""
    inverter = SungrowInverter(unit)
    assert "realtime_input" in (await inverter.async_update_tier("realtime")).updated
    read = unit.read_input_registers
    asked: list[int] = []

    async def silent_12999(address: int, count: int) -> list[int]:
        asked.append(address)
        if address == 12999:
            raise ModbusTimeoutError("no answer")
        return await read(address, count)

    monkeypatch.setattr(unit, "read_input_registers", silent_12999)

    report = await inverter.async_update_tier("realtime")

    assert set(report.failed) == {"realtime_input"}
    assert isinstance(report.failed["realtime_input"], ModbusTimeoutError)
    assert asked.count(12999) == 2


async def test_an_all_null_string_reads_as_no_value(unit: MockModbusUnit) -> None:
    """Sungrow fills a UTF-8 field it has nothing for with 0x00.

    The reference SH10RT does exactly that for the battery firmware string,
    having a Pylontech rather than a Sungrow pack. Decoded literally that is
    "", which would reach Home Assistant as a reading and, worse, count as
    evidence of a battery firmware when capabilities are probed.
    """
    unit.input[2581] = _words("SAPPHIRE-H_01011.95.12", 11)
    unit.input[2628] = [0] * 15
    inverter = SungrowInverter(unit)

    await inverter.async_update_tier("slowest")

    assert inverter.field("sungrow_version_4_sungrow_battery") is None
    assert Capability.BATTERY_FIRMWARE not in inverter.capabilities()
    # A string that is present still arrives intact.
    assert inverter.field("sungrow_version_1") == "SAPPHIRE-H_01011.95.12"


@pytest.mark.parametrize(
    "firmware",
    [
        "SAPPHIRE-H_01011.95.03",
        "SAPPHIRE-H_01011.95.01",
        "SAPPHIRE-H_01011.51.05",
        "SAPPHIRE-H_01011.51.04",
        "SAPPHIRE-H_01011.71.21",
        "PEARL-H_01011.01.30",
    ],
)
async def test_firmware_that_hangs_up_on_a_block_is_never_asked(
    unit: MockModbusUnit, firmware: str
) -> None:
    """Firmware that hangs up on 13250-13280 and 13200, or never answers them.

    95.03 at fwitten and PEARL-H 01.30 close the connection; 95.01, 51.05
    (#813), 51.04 and 71.21 time out.
    `capabilities.ABSENT_ON_FIRMWARE` records it, and the device stops asking:
    not one read reaches those addresses once the firmware string is known,
    and nothing is reported as failed, because nothing was tried. It is learned
    in the same tier: `slowest_input` carries the string and is read first.
    """
    unit.input[2581] = _words(firmware, 11)
    asked: list[int] = []
    read = unit.read_input_registers

    async def recording(address: int, count: int) -> list[int]:
        asked.append(address)
        return await read(address, count)

    unit.read_input_registers = recording  # type: ignore[method-assign]
    inverter = SungrowInverter(unit)

    firmware_read = await inverter.async_update_firmware()
    slowest = await inverter.async_update_tier("slowest")
    fast = await inverter.async_update_tier("fast")

    assert inverter.firmware == firmware
    assert not firmware_read.failed
    assert not {13249, 13264, 13279, 13199} & set(asked)
    gated = {
        "firmware_block_inverter",
        "firmware_block_communication_module",
        "firmware_block_battery",
        "meter_channel_2",
    }
    assert not gated & (set(slowest.failed) | set(fast.failed))
    assert not gated & (slowest.updated | fast.updated)
    assert Capability.FIRMWARE_VERSIONS not in inverter.capabilities()
    assert Capability.METER_CHANNEL_2 not in inverter.capabilities()


async def test_a_k_family_inverter_keeps_its_battery(unit: MockModbusUnit) -> None:
    """An SH5K-30 never answers 5720-5746; its silence cost it the battery.

    Read with the trackers and 13020 in one component, the block emptied
    them all (ScotchlineHome's, #786). Even on firmware no table names, it
    fails alone now; on the measured one it is not asked at all.
    """
    unit.fail_read(5719, ModbusTimeoutError("no answer"), register_type="input")
    unit.input[2581] = _words("LCD_SH5K-30_V01_V01_X", 11)
    unit.input[13019], unit.input[13022] = 545, 990
    inverter = SungrowInverter(unit)
    await inverter.async_update_tier("slowest")
    fast = await inverter.async_update_tier("fast")
    await inverter.async_update_tier("medium")
    assert "backup_and_meter_phases" in fast.failed
    assert "fast_input" in fast.updated
    assert Capability.BATTERY in inverter.capabilities()

    unit.input[2581] = _words("LCD_SH5K-30_V01_V01_U", 11)
    measured = SungrowInverter(unit)
    await measured.async_update_tier("slowest")
    fast = await measured.async_update_tier("fast")
    assert not fast.failed
    assert "backup_and_meter_phases" not in fast.updated


def test_a_battery_limit_of_all_ones_is_no_limit() -> None:
    """The same machine answers 0xFFFF at all five: not 655 kW, nor 65535 A."""
    holding = registers.InverterBatteryPowerLimits.declared_fields
    slowest = registers.InverterSlowestInput.declared_fields
    for field in (
        holding["battery_max_charge_power"],
        holding["battery_max_discharge_power"],
        slowest["bdc_rated_power"],
        slowest["bms_max_charging_current"],
        slowest["bms_max_discharging_current"],
    ):
        assert field.decode([0xFFFF]) is None
        assert field.decode([100]) is not None


async def test_other_firmware_is_still_asked(unit: MockModbusUnit) -> None:
    """The gate is an exact match: 95.13 on the same model reads all four."""
    unit.input[2581] = _words("SAPPHIRE-H_01011.95.13", 11)
    inverter = SungrowInverter(unit)

    await inverter.async_update_tier("slowest")

    assert inverter.skipped_components() == frozenset()


def test_a_later_pass_settles_a_component_either_way() -> None:
    """Merged reports never name one component both updated and failed."""
    from modbus_connection import ModbusTimeoutError

    from sungrow_modbus import UpdateReport

    lost = ModbusTimeoutError("no answer")
    first = UpdateReport(updated=frozenset({"a"}), failed={"b": lost})
    second = UpdateReport(updated=frozenset({"b"}), failed={"a": lost})
    merged = first | second
    assert merged.updated == {"b"}
    assert merged.failed == {"a": lost}


UNMEASURED = "SAPPHIRE-H_01011.99.99"


@pytest.mark.parametrize(
    "silence",
    [
        ModbusTimeoutError("Response timeout after 10 seconds"),
        ModbusConnectionError("Connection lost before response was received"),
    ],
)
async def test_a_block_an_unmeasured_firmware_never_answers_is_learned(
    unit: MockModbusUnit, silence: Exception
) -> None:
    """Silent or hung up three polls running, the link answering after each.

    The firmware is in no table, so nothing gates 13250 in advance (#824, PR
    #823). The polling device stops asking it, as it would a refusal.
    """
    unit.input[2581] = _words(UNMEASURED, 11)
    unit.fail_read(13249, silence, register_type="input")
    inverter = SungrowInverter(unit)
    inverter.skip_refused = True

    for _poll in range(3):
        report = await inverter.async_update_firmware()
        assert "firmware_block_inverter" in report.failed
    assert inverter.silent_components == {"firmware_block_inverter"}

    asked: list[int] = []
    read = unit.read_input_registers

    async def recording(address: int, count: int) -> list[int]:
        asked.append(address)
        return await read(address, count)

    unit.read_input_registers = recording  # type: ignore[method-assign]
    report = await inverter.async_update_firmware()
    assert 13249 not in asked
    assert "firmware_block_inverter" not in report.failed


async def test_two_silent_polls_are_not_enough(unit: MockModbusUnit) -> None:
    unit.input[2581] = _words(UNMEASURED, 11)
    unit.fail_read(13249, ModbusTimeoutError("no answer"), register_type="input")
    inverter = SungrowInverter(unit)
    inverter.skip_refused = True
    for _poll in range(2):
        await inverter.async_update_firmware()
    assert not inverter.silent_components


async def test_a_block_that_ever_answered_is_never_learned_silent(
    unit: MockModbusUnit,
) -> None:
    """Silence after an answer is news (a busy link, a restart), not absence."""
    unit.input[2581] = _words(UNMEASURED, 11)
    inverter = SungrowInverter(unit)
    inverter.skip_refused = True
    assert "firmware_block_inverter" in (await inverter.async_update_firmware()).updated
    unit.fail_read(13249, ModbusTimeoutError("no answer"), register_type="input")
    for _poll in range(5):
        await inverter.async_update_firmware()
    assert not inverter.silent_components


async def test_a_diagnosis_keeps_asking_a_silent_block(unit: MockModbusUnit) -> None:
    """Without `skip_refused` (a diagnosis) it is counted, but asked every time."""
    unit.input[2581] = _words(UNMEASURED, 11)
    unit.fail_read(13249, ModbusTimeoutError("no answer"), register_type="input")
    inverter = SungrowInverter(unit)
    for _poll in range(4):
        report = await inverter.async_update_firmware()
    assert inverter.silent_components == {"firmware_block_inverter"}
    assert "firmware_block_inverter" in report.failed
