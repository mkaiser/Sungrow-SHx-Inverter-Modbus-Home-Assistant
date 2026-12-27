"""The capability test's restore under an entry that unloads while it has written.

Through core's own connection sharing (`homeassistant.components.modbus.
connection`), not a patched `async_get_unit`: the entry's hold on the shared
connection is released by its unload, the release of the last hold closes the
connection for good, and a restore whose connection is closed puts nothing
back. So the run holds the connection itself until its restore is over.
"""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import patch

from modbus_connection import ClientClosedError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.capability_test import async_leftover
from custom_components.sungrow_modbus.const import CONF_MODE, DOMAIN, MODE_DIAGNOSTICS
from custom_components.sungrow_modbus.write_owner import run_holds
from homeassistant.core import HomeAssistant

from .capability_test_helpers import ANSWERED, ENTRY_DATA, REFUSED
from .conftest import SERIAL, InstantClock

MODE = "select.sh10rt_diagnosis_mode"
START = "button.sh10rt_diagnosis_start"


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every wait in the procedure pass at once (`test_capability_test_ha.py`)."""
    from sungrow_modbus.capability_test import base

    monkeypatch.setattr(base, "RealClock", InstantClock)


def _close_for_good(unit: MockModbusUnit) -> None:
    """Make the mock's close what the real one is: no request after it."""
    connection = unit._conn
    close = connection.close

    async def closed() -> None:
        await close()
        unit.fail_requests(ClientClosedError("the connection is closed"))

    connection.close = closed  # type: ignore[method-assign]


async def _setup_on_cores_connection(
    hass: HomeAssistant, unit: MockModbusUnit
) -> MockConfigEntry:
    """Set an entry up on core's shared connection, the mock behind it."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: MODE_DIAGNOSTICS},
        options={**REFUSED, **ANSWERED},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_a_reload_while_part_b_has_written_still_puts_everything_back(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """An options change reloads the entry; the house must not keep the test's words."""
    _close_for_good(ready_unit)
    with patch(
        "homeassistant.components.modbus.connection.ModbusConnection",
        side_effect=lambda _params: ready_unit._conn,
    ):
        entry = await _setup_on_cores_connection(hass, ready_unit)
        runner = entry.runtime_data.diagnosis
        before = dict(ready_unit.holding)
        reload: Any = None
        writes = 0

        def reload_after_a_write(_event: Any) -> None:
            # The tenth write is in the middle of part B's readback, with a
            # word of the house's changed. Not an earlier one: the mock never
            # suspends, so the run's first writes happen inside the eager
            # start of its task, before the entry knows a task to cancel.
            nonlocal reload, writes
            writes += 1
            if writes == 10 and reload is None:
                reload = hass.async_create_task(
                    hass.config_entries.async_reload(entry.entry_id)
                )

        ready_unit.on_write(reload_after_a_write)
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": MODE, "option": "extended"},
            blocking=True,
        )
        await hass.services.async_call(
            "button", "press", {"entity_id": START}, blocking=True
        )
        task = runner._task
        assert task is not None
        await asyncio.wait([task])
        assert reload is not None, "part B never reached a write"
        await reload
        await hass.async_block_till_done()

    changed = {
        address: (before.get(address, 0), word)
        for address, word in ready_unit.holding.items()
        if before.get(address, 0) != word
    }
    assert changed == {}, "every word is back"
    assert await async_leftover(hass, entry) is None
    assert not run_holds(hass, entry), "the setup that waited may go on"
