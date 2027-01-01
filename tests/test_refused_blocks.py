"""A block the device refuses from the start is not asked again, nor warned about.

Through a WiNet-S an SH15T refuses 2612, the history from 6196 and the pack's
cells and modules with exception 0x02 on every poll, and the integration used
to ask again at each interval and warn at every start (GalKar83, #786). An
exception response is an answer (`.wiki/wiki/concepts/failed-read-is-not-refusal.md`),
so these fixtures raise the real type, and a timeout is never taken for one.
"""

from __future__ import annotations

import logging
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.coordinator import TransitionLog
from homeassistant.core import HomeAssistant
from sungrow_modbus import UpdateReport
from sungrow_modbus.device import SILENT_AFTER
from sungrow_modbus.hybrid_inverter.device import SungrowInverter

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA

#: Protocol address of input 6227, where the monthly PV yields start: a block
#: a WiNet-S refuses, polled in the slowest tier.
HISTORY = 6226
BLOCK = "pv_generation_history"


def _refuse(unit: MockModbusUnit, error: Exception | None) -> None:
    unit.fail_read(HISTORY, error, register_type="input")


async def _slowest(inverter: SungrowInverter) -> UpdateReport:
    return await inverter.async_update_tier("slowest")


async def test_a_block_refused_from_the_start_is_not_asked_again(
    sungrow_unit: MockModbusUnit,
) -> None:
    inverter = SungrowInverter(sungrow_unit)
    inverter.skip_refused = True
    _refuse(sungrow_unit, IllegalDataAddressError())

    first = await _slowest(inverter)
    assert isinstance(first.failed[BLOCK], IllegalDataAddressError)
    second = await _slowest(inverter)
    assert BLOCK not in second.failed
    assert BLOCK not in second.updated

    # A new object -- what a reload builds -- asks again.
    _refuse(sungrow_unit, None)
    fresh = SungrowInverter(sungrow_unit)
    fresh.skip_refused = True
    assert BLOCK in (await _slowest(fresh)).updated


async def test_exception_zero_has_to_repeat_to_count_as_a_refusal(
    sungrow_unit: MockModbusUnit,
) -> None:
    """One WiNet-S refuses with 0x00, which the protocol gives no meaning."""
    inverter = SungrowInverter(sungrow_unit)
    inverter.skip_refused = True
    _refuse(sungrow_unit, ModbusExceptionError(0))
    for _poll in range(SILENT_AFTER):
        assert BLOCK in (await _slowest(inverter)).failed
    assert BLOCK not in (await _slowest(inverter)).failed
    # Refused, not silent: nobody is asked for a diagnosis over it.
    assert not inverter.silent_components


async def test_another_failure_between_two_zeros_starts_the_count_again(
    sungrow_unit: MockModbusUnit,
) -> None:
    inverter = SungrowInverter(sungrow_unit)
    inverter.skip_refused = True
    for error in (0, 0, 4, 0, 0):
        _refuse(sungrow_unit, ModbusExceptionError(error))
        assert BLOCK in (await _slowest(inverter)).failed
    assert BLOCK in (await _slowest(inverter)).failed
    assert BLOCK not in (await _slowest(inverter)).failed


async def test_a_diagnosis_keeps_asking(sungrow_unit: MockModbusUnit) -> None:
    """Off by default: a diagnosis and its recording report every refusal."""
    inverter = SungrowInverter(sungrow_unit)
    _refuse(sungrow_unit, IllegalDataAddressError())
    await _slowest(inverter)
    assert BLOCK in (await _slowest(inverter)).failed


async def test_a_block_that_answered_once_is_always_asked(
    sungrow_unit: MockModbusUnit,
) -> None:
    inverter = SungrowInverter(sungrow_unit)
    inverter.skip_refused = True
    assert BLOCK in (await _slowest(inverter)).updated
    _refuse(sungrow_unit, IllegalDataAddressError())
    await _slowest(inverter)
    assert BLOCK in (await _slowest(inverter)).failed


async def test_a_timeout_is_not_a_refusal(sungrow_unit: MockModbusUnit) -> None:
    inverter = SungrowInverter(sungrow_unit)
    inverter.skip_refused = True
    _refuse(sungrow_unit, ModbusTimeoutError("no answer"))
    await _slowest(inverter)
    assert BLOCK in (await _slowest(inverter)).failed


class _Log(TransitionLog):
    def __init__(self) -> None:
        self.name = "test"
        self.logger = logging.getLogger(__name__)
        self._init_transitions()

    def poll(self, updated: set[str], failed: dict[str, ModbusError]) -> None:
        self._log_transitions(UpdateReport(frozenset(updated), failed))


@pytest.mark.parametrize("error", [IllegalDataAddressError(), ModbusExceptionError(0)])
def test_a_refusal_from_the_start_is_logged_at_debug(
    caplog: pytest.LogCaptureFixture, error: ModbusError
) -> None:
    log = _Log()
    with caplog.at_level(logging.DEBUG):
        log.poll(set(), {BLOCK: error})
    assert not log.answering(BLOCK)
    assert [r.levelno for r in caplog.records if BLOCK in r.getMessage()] == [
        logging.DEBUG
    ]


def test_a_refusal_after_an_answer_is_still_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    log = _Log()
    log.poll({BLOCK}, {})
    log.poll(set(), {BLOCK: IllegalDataAddressError()})
    assert any(
        r.levelno == logging.WARNING and BLOCK in r.getMessage() for r in caplog.records
    )


async def test_setup_behind_a_refusal_warns_about_nothing(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    _refuse(sungrow_unit, IllegalDataAddressError())
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        await entry.runtime_data.coordinator_for(BLOCK).async_refresh()
        await hass.async_block_till_done()
    assert not [
        r
        for r in caplog.records
        if r.levelno >= logging.WARNING and BLOCK in r.getMessage()
    ]
