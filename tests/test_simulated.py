"""A run against the development simulator is stamped, wherever it starts.

A simulator stores the word it is handed and computes no power flows, so it
cannot produce a finding. The terminal script is told; the integration tells
by the placeholder serial (`sungrow_modbus.simulated`), on any host.
The suite's own entries carry it and stand for devices
(`conftest._entries_stand_for_devices`), so the tests here are marked.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.sungrow_modbus import (
    documented_capability_test as dct,
    wallbox_capability_test as wbt,
)
from custom_components.sungrow_modbus.capability_test import CapabilityTestRunner
from custom_components.sungrow_modbus.diagnosis_settings import on_a_simulator
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from sungrow_modbus import simulated
from sungrow_modbus.capability_test import documented_ledger, ledger
from sungrow_modbus.wallbox import ledger as wallbox_ledger

from .capability_test_helpers import setup_capability_entry

pytestmark = pytest.mark.simulator

REPO = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("serial", "counts"),
    [
        (simulated.PLACEHOLDER_SERIAL, True),
        (simulated.SECOND_PLACEHOLDER_SERIAL, True),
        (" A123456789 ", True),
        ("anon-864931", False),
        (None, False),
    ],
)
def test_a_simulator_is_told_by_its_serial(serial: str | None, counts: bool) -> None:
    assert (simulated.why(serial) is not None) is counts


def test_the_simulator_answers_no_serial_but_a_placeholder() -> None:
    """The serial is the only sign, so the simulator can offer no other."""
    spec = importlib.util.spec_from_file_location(
        "simulator", REPO / "scripts/dev/simulator.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.PLACEHOLDER_SERIALS == simulated.PLACEHOLDER_SERIALS


def test_the_guard_knows_every_placeholder_as_invented() -> None:
    """`check_privacy.py` lets these two through; no real serial may join them."""
    spec = importlib.util.spec_from_file_location(
        "check_privacy", REPO / "scripts/dev/check_privacy.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.FABRICATED.keys() >= simulated.PLACEHOLDER_SERIALS


def test_the_seed_answers_the_placeholder() -> None:
    """The simulator and the check share the constant."""
    import json

    seed = json.loads((REPO / "scripts/dev/simulator_registers.json").read_text())
    words = seed["input"]["4989"]
    text = b"".join(int(word).to_bytes(2, "big") for word in words)
    assert text.decode("ascii").strip("\0") == simulated.PLACEHOLDER_SERIAL


def _entry(serial: str | None, host: str) -> Any:
    return SimpleNamespace(unique_id=serial, data={CONF_HOST: host}, options={})


def test_a_real_serial_is_a_device_on_any_host() -> None:
    """The placeholder is the simulator wherever it answers.

    A Modbus proxy on the Home Assistant machine serves a real serial on
    127.0.0.1 (#845).
    """
    assert not on_a_simulator(_entry("anon-864931", "192.168.1.20"))
    assert not on_a_simulator(_entry("anon-864931", "127.0.0.1"))
    assert not on_a_simulator(_entry("anon-864931", "localhost"))
    assert on_a_simulator(_entry(simulated.PLACEHOLDER_SERIAL, "192.168.1.20"))
    assert on_a_simulator(_entry(simulated.PLACEHOLDER_SERIAL, "127.0.0.1"))


async def test_the_inverter_s_run_from_home_assistant_is_stamped(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """The suite's entry: the placeholder serial, on 127.0.0.1."""
    entry = await setup_capability_entry(hass, ready_unit)

    assert CapabilityTestRunner(hass, entry)._options().simulated is True


def test_the_wallbox_s_runs_are_stamped() -> None:
    entry = _entry(simulated.PLACEHOLDER_SERIAL, "127.0.0.1")

    assert wbt.run_options(entry).simulated is True
    assert wbt.managed_run_options(entry).simulated is True


def test_a_stamped_run_is_kept_apart_from_a_device_s() -> None:
    """In all three ledgers, as a dry run is in the inverter's."""
    stamped = {"conditions": {"simulated": simulated.MEANS}}
    real: dict[str, Any] = {"conditions": {}}

    assert documented_ledger.fold_key(stamped) != documented_ledger.fold_key(real)
    assert wallbox_ledger.fold_key(stamped) != wallbox_ledger.fold_key(real)
    assert not ledger.can_fold(
        [
            ledger.fold_key({"conditions": {"simulated": True}}),
            ledger.fold_key({"conditions": {"simulated": False}}),
        ]
    )


async def test_a_stamped_documented_run_starts_the_ledger_again(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A device's kept runs do not count for a simulator, nor the other way."""
    saved: list[Any] = []
    kept = [{"leave": True, "conditions": {}, "read_at": "t0"}]

    async def stored(*_args: Any) -> tuple[str, list[dict[str, Any]]]:
        return "firmware", list(kept)

    store = SimpleNamespace(async_save=lambda data: _keep(saved, data))
    monkeypatch.setattr(dct, "async_ledger", stored)
    monkeypatch.setattr(dct, "ledger_store", lambda *_args: store)
    monkeypatch.setattr(dct, "to_keep", lambda _under, runs: runs)
    stamped = {"leave": True, "conditions": {"simulated": simulated.MEANS}}
    entry: Any = object()

    assert await dct._async_ledger_add(hass, entry, "firmware", stamped) == [stamped]
    assert saved == [[stamped]]
    # Beside its own kind it is kept.
    kept[:] = [stamped]
    assert len(await dct._async_ledger_add(hass, entry, "firmware", stamped)) == 2


async def _keep(saved: list[Any], data: Any) -> None:
    saved.append(data)
