"""`scripts/dev/managed_wallbox_field.py scan`: a busy answer is not a refusal.

A WiNet-S other clients poll answers 0x04 or 0x06 to registers it holds
(`sungrow_modbus.model.SETTLES_NOTHING`), and a lost answer says nothing about
the register either. The scan asks the first again and writes down
"unsettled", writes down the second and goes on.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
)
import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "scripts" / "dev" / "managed_wallbox_field.py"
)


@pytest.fixture
def field() -> Any:
    """Load the script as a module, the way it is run."""
    spec = importlib.util.spec_from_file_location("managed_wallbox_field", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop(spec.name, None)


class Inverter:
    """Holding reads that answer by block: busy twice, silent, refused or fine."""

    def __init__(self, field: Any) -> None:
        """Pick the three blocks that misbehave."""
        self.busy_block = field.SCAN_FROM
        self.silent_block = field.SCAN_FROM + 10
        self.refused = field.SCAN_FROM + 25
        self.busy_left = 2
        self.reads: list[tuple[int, int]] = []

    async def read_holding_registers(self, address: int, count: int) -> list[int]:
        """Answer as a busy WiNet-S with one register it does not have."""
        self.reads.append((address, count))
        if address == self.busy_block and self.busy_left:
            self.busy_left -= 1
            raise ServerDeviceBusyError(message="server device busy")
        if address == self.silent_block:
            raise ModbusTimeoutError("no answer")
        if address <= self.refused < address + count:
            raise IllegalDataAddressError(message="illegal data address")
        return [7] * count


class House:
    """The script's `House`, without a network."""

    def __init__(self, field: Any) -> None:
        """One fake inverter; the wallbox answers nothing interesting."""
        self.inverter = Inverter(field)
        self.reopened = 0

    async def reopen_inverter(self) -> None:
        """Count fresh sessions."""
        self.reopened += 1

    async def phases(self) -> dict[str, int]:
        """No phase registers here."""
        return {}

    async def car(self) -> dict[str, Any]:
        """No car here."""
        return {}


async def test_busy_is_asked_again_and_silence_does_not_end_the_scan(
    field: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def no_wait(_seconds: float) -> None:
        return None

    monkeypatch.setattr(asyncio, "sleep", no_wait)
    monkeypatch.chdir(tmp_path)
    house = House(field)

    assert await field.cmd_scan(house, argparse.Namespace(label="t")) == 0

    words = {
        int(key): value
        for key, value in json.loads((tmp_path / "scan_t.json").read_text())[
            "inverter_holding"
        ].items()
    }
    first = field.SCAN_FROM + 1
    assert words[first] == 7, "busy twice, then answered on the third ask"
    assert all(words[first + 10 + i].startswith("no answer") for i in range(10)), (
        "a lost block is written down, not a refusal"
    )
    assert house.reopened == 1
    assert str(words[house.inverter.refused + 1]).startswith("refused")
    assert words[house.inverter.refused + 2] == 7
    assert words[field.SCAN_TO] == 7, "the scan went on to its last register"
