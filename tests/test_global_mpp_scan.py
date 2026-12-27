"""Register 30230, the global MPP scan (#819): a button, and the check that unlocks it.

0xAA starts one scan and the inverter writes 0x55 back itself, watched on the
maintainer's SH10RT on P020 (wiki raw: mkaiser-global-mpp-scan-2026-12-24):
both trackers swept their voltage within 1.6 s. A command, so the button is
offered only where a scan was watched, and the check judges it by the
trackers' voltage, never by a readback.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection import ServerDeviceFailureError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from sungrow_modbus import SungrowInverter
from sungrow_modbus.capability_test import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
    CapabilityTest,
    Options,
    Sample,
    unlock,
)
from sungrow_modbus.capability_test.effects_scan import CHECK
from sungrow_modbus.capability_test.probes import GLOBAL_MPP_SCAN, NEVER_SNAPSHOTTED
from sungrow_modbus.capability_test.thresholds import SCAN_SWEEP_S
from sungrow_modbus.hybrid_inverter import capabilities
from sungrow_modbus.hybrid_inverter.capabilities import Capability, resolve

from .conftest import SERIAL, FakeClock, encode_string

#: Protocol addresses, one below the register numbers 30230, 5011 and 5013.
SCAN_ADDRESS = 30229
MPPT1_ADDRESS = 5010
MPPT2_ADDRESS = 5012
INVERTER_FIRMWARE_ADDRESS = 13249
FIRMWARE = "SAPPHIRE-H_B001.V000.P020"
#: A firmware no scan was watched on.
UNWATCHED = "PEARL-H_B000.V000.P069"
ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}


def _house(unit: MockModbusUnit, *, sweeps: bool) -> list[int]:
    """Trackers at 414 V and 471 V, and 30230 at 0x55, as measured.

    A write of 0xAA moves MPPT1 to 358 V where the inverter `sweeps`, and is
    put back to 0x55 by the inverter either way. Returns the words written.
    """
    unit.holding[SCAN_ADDRESS] = 0x55
    unit.input[MPPT1_ADDRESS] = 4140
    unit.input[MPPT2_ADDRESS] = 4710
    written: list[int] = []
    plain = unit.write_register

    async def write_register(address: int, value: int) -> None:
        await plain(address, value)
        if address == SCAN_ADDRESS:
            written.append(value)
            unit.holding[SCAN_ADDRESS] = 0x55
            if sweeps and value == 0xAA:
                unit.input[MPPT1_ADDRESS] = 3585

    unit.write_register = write_register  # type: ignore[method-assign]
    return written


async def _run(
    unit: MockModbusUnit, *, pv: float = 220.0, **options: Any
) -> CapabilityTest:
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    await run._preflight()

    async def sample() -> Sample:
        return Sample(
            at=run.clock.monotonic(), pv=pv, battery=0.0, export=0.0, load=0.0, soc=50.0
        )

    run._sample = sample  # type: ignore[method-assign]
    return run


# -- the check ---------------------------------------------------------------


async def test_a_sweep_after_the_write_confirms_it(
    sungrow_unit: MockModbusUnit,
) -> None:
    written = _house(sungrow_unit, sweeps=True)
    run = await _run(sungrow_unit)
    assert Capability.GLOBAL_MPP_SCAN in run.capabilities

    [row] = await run._global_mpp_scan_effect()

    assert row.check == CHECK
    assert row.verdict == CONFIRMED
    assert row.before == pytest.approx(414.0)
    assert row.during == pytest.approx(358.5)
    assert "mppt1_voltage" in row.detail
    assert written == [0xAA]


async def test_no_sweep_over_a_cable_is_no_effect(sungrow_unit: MockModbusUnit) -> None:
    _house(sungrow_unit, sweeps=False)
    run = await _run(sungrow_unit)
    run.direct = True

    [row] = await run._global_mpp_scan_effect()

    assert row.verdict == NO_EFFECT


async def test_a_sweep_nothing_read_is_not_a_sweep_not_seen(
    sungrow_unit: MockModbusUnit,
) -> None:
    """Every reading came after the sweep was over: none of them saw it."""
    written = _house(sungrow_unit, sweeps=False)
    run = await _run(sungrow_unit)
    run.direct = True
    refresh = run._refresh
    wrote: list[float] = []

    async def lost_in_the_sweep(*names: str) -> bool:
        if written and not wrote:
            wrote.append(run.clock.monotonic())
        if wrote and run.clock.monotonic() - wrote[0] <= SCAN_SWEEP_S:
            return False
        return await refresh(*names)

    run._refresh = lost_in_the_sweep  # type: ignore[method-assign]

    [row] = await run._global_mpp_scan_effect()

    assert row.verdict == INCONCLUSIVE
    assert "0 of them in its first" in row.detail


async def test_no_sweep_through_a_dongle_settles_nothing(
    sungrow_unit: MockModbusUnit,
) -> None:
    """A WiNet-S may answer from a cache that did not refresh inside the sweep."""
    _house(sungrow_unit, sweeps=False)
    run = await _run(sungrow_unit)
    run.direct = False

    [row] = await run._global_mpp_scan_effect()

    assert row.verdict == INCONCLUSIVE


async def test_a_refusal_over_a_cable_is_the_device_s_answer(
    sungrow_unit: MockModbusUnit,
) -> None:
    _house(sungrow_unit, sweeps=False)

    async def refuse(address: int, value: int) -> None:
        raise ServerDeviceFailureError

    run = await _run(sungrow_unit)
    run.direct = True
    sungrow_unit.write_register = refuse  # type: ignore[method-assign]

    [row] = await run._global_mpp_scan_effect()

    assert row.verdict == REFUSED


async def test_without_pv_nothing_is_written(sungrow_unit: MockModbusUnit) -> None:
    written = _house(sungrow_unit, sweeps=True)
    run = await _run(sungrow_unit, pv=40.0)

    assert await run._global_mpp_scan_effect() == []
    assert written == []
    assert any("no global MPP scan check" in note for note in run.unestablished)


async def test_a_dry_run_writes_nothing(sungrow_unit: MockModbusUnit) -> None:
    written = _house(sungrow_unit, sweeps=True)
    run = await _run(sungrow_unit, dry_run=True)

    [row] = await run._global_mpp_scan_effect()

    assert row.verdict == SKIPPED
    assert written == []


async def test_an_inverter_without_it_is_not_asked(
    sungrow_unit: MockModbusUnit,
) -> None:
    written = _house(sungrow_unit, sweeps=True)
    sungrow_unit.holding[SCAN_ADDRESS] = 0xFFFF
    run = await _run(sungrow_unit)

    assert Capability.GLOBAL_MPP_SCAN not in run.capabilities
    assert await run._global_mpp_scan_effect() == []
    assert written == []


def test_nothing_is_put_back() -> None:
    """The inverter ends the scan itself; a restore would only start another."""
    assert GLOBAL_MPP_SCAN.field in NEVER_SNAPSHOTTED


def test_a_confirmed_scan_unlocks_the_button_here() -> None:
    assert unlock.CONFIRMS[CHECK] is Capability.GLOBAL_MPP_SCAN_CONTROL


# -- the capability ----------------------------------------------------------


@pytest.mark.parametrize(("word", "granted"), [(0x55, True), (0xAA, True), (0, False)])
def test_only_a_mode_code_says_the_register_is_there(word: int, granted: bool) -> None:
    """A dongle answers 0 where the inverter answers 0xFFFF."""
    found = capabilities.probe(
        lambda name: word if name == "global_mpp_scan_raw" else None
    )
    assert (Capability.GLOBAL_MPP_SCAN in found) is granted


def test_only_watched_firmware_is_confirmed() -> None:
    confirmed = capabilities.CONFIRMED_ON_FIRMWARE[Capability.GLOBAL_MPP_SCAN_CONTROL]
    assert FIRMWARE in confirmed
    assert UNWATCHED not in confirmed
    resolved = resolve(1, frozenset({Capability.GLOBAL_MPP_SCAN}), UNWATCHED)
    assert Capability.GLOBAL_MPP_SCAN_CONTROL not in resolved


# -- the button --------------------------------------------------------------


async def _setup(hass: HomeAssistant, unit: MockModbusUnit) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _button(hass: HomeAssistant) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{SERIAL}_global_mpp_scan"
    )


async def test_no_button_where_no_scan_was_watched(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _house(sungrow_unit, sweeps=True)
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(UNWATCHED, 15)
    await _setup(hass, sungrow_unit)

    assert _button(hass) is None


async def test_a_press_starts_one_scan_where_one_was_watched(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    written = _house(sungrow_unit, sweeps=True)
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(FIRMWARE, 15)
    await _setup(hass, sungrow_unit)
    button_id = _button(hass)
    assert button_id is not None

    await hass.services.async_call(
        "button", "press", {"entity_id": button_id}, blocking=True
    )

    assert written == [0xAA]
