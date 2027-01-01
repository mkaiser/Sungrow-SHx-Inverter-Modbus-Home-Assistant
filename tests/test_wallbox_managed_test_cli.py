"""The managed wallbox test's driver: consent, files, and the exit code.

`sungrow_managed_wallbox_test.py` is the terminal's side of
`sungrow_modbus.wallbox.managed_test`, driven here with the fake house of
`test_wallbox_managed_test.py`.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
import sys

from modbus_connection import IllegalDataAddressError
import pytest

from sungrow_modbus.hybrid_inverter import ev_charger as ev

from .conftest import FakeClock
from .test_prober import INVERTER, Held
from .wallbox_fakes import FakeHouse, WallboxSide

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "device-diagnosis"
    / "scripts"
    / "python"
    / "sungrow_managed_wallbox_test.py"
)
sys.path.insert(0, str(SCRIPT.parent))

#: An address that must never reach a file.
HOST = "10.0.0.17"


@pytest.fixture
def cli(tmp_path, monkeypatch):
    """Load the script as a module, writing its files under `tmp_path`."""
    spec = importlib.util.spec_from_file_location("sungrow_managed_wt", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_workspace", lambda: tmp_path)
    return module


def _args(cli, *argv: str):
    return cli._parser().parse_args([HOST, *argv])


async def _go(cli, house: FakeHouse, *argv: str) -> int:
    return await cli._run(_args(cli, *argv), house, WallboxSide(house), FakeClock())


async def test_without_leave_it_is_a_dry_run_that_writes_nothing(cli, tmp_path, capsys):
    house = FakeHouse()
    code = await _go(cli, house)

    assert code == 0
    assert house.writes == []
    assert "dry run" in capsys.readouterr().err
    assert not list(tmp_path.glob("*snapshot*"))


async def test_leave_with_nobody_at_a_terminal_is_a_no(cli, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    house = FakeHouse()
    code = await _go(cli, house, "--leave")

    assert code == cli.CANCELLED
    assert house.writes == []


async def test_a_run_puts_the_house_back_and_keeps_no_address(cli, tmp_path):
    house = FakeHouse()
    code = await _go(cli, house, "--leave", "--yes", "--start-stop")

    assert code == 0
    assert house.block == house.original
    assert house.session
    assert not list(tmp_path.glob("*snapshot*"))
    (report,) = tmp_path.glob("*-managed-wallbox-capability-test.json")
    text = report.read_text()
    assert HOST not in text
    data = json.loads(text)
    assert data["restored"] is True
    assert {step["verdict"] for step in data["steps"]} == {"the car did as it was told"}


async def test_a_house_not_put_back_keeps_its_snapshot_and_exits_5(
    cli, tmp_path, capsys
):
    house = FakeHouse(sleeps_after_stop=True)
    code = await _go(cli, house, "--leave", "--yes", "--start-stop", "--no-floor")

    assert code == 5
    (snapshot,) = tmp_path.glob("*-managed-wallbox-snapshot.json")
    assert json.loads(snapshot.read_text())["raw"][str(ev.MODE)] == ev.FAST
    assert "NOT PUT BACK" in capsys.readouterr().err


async def test_restore_puts_a_saved_snapshot_back(cli, tmp_path):
    house = FakeHouse()
    # A run that died in user-defined mode at 6 A, the charge still on.
    await house.write(ev.MODE, ev.USER_DEFINED)
    await house.write(ev.USER_CURRENT, 60)
    saved = tmp_path / "x-managed-wallbox-snapshot.json"
    saved.write_text(
        json.dumps(
            {
                "raw": {
                    str(ev.CHARGING): ev.ON,
                    str(ev.MODE): ev.FAST,
                    str(ev.USER_CURRENT): 160,
                },
                "charging_at_start": True,
                "touched": [ev.MODE, ev.USER_CURRENT],
            }
        )
    )
    code = await _go(cli, house, "--restore", str(saved))

    assert code == 0
    assert house.block[ev.MODE] == ev.FAST
    assert house.block[ev.USER_CURRENT] == 160
    assert house.session


@pytest.mark.parametrize(
    "text",
    ["{not json", json.dumps({"touched": []}), json.dumps({"raw": {"x": 1}})],
)
async def test_a_snapshot_that_cannot_be_read_is_exit_5_not_a_traceback(
    cli, tmp_path, capsys, text
):
    """It was written before the run's first write: the house may be changed."""
    house = FakeHouse()
    saved = tmp_path / "x-managed-wallbox-snapshot.json"
    saved.write_text(text)

    assert await _go(cli, house, "--restore", str(saved)) == 5

    assert house.writes == []
    assert saved.exists()
    assert "cannot be read as a snapshot" in capsys.readouterr().err


async def test_a_ctrl_c_while_the_wallbox_is_looked_for_names_the_restore(
    cli, tmp_path, monkeypatch
):
    """The snapshot given to --restore still describes the house: exit 5."""
    saved = tmp_path / "x-managed-wallbox-snapshot.json"
    saved.write_text("{}")

    async def interrupted(_connection, _inverter_unit):
        raise asyncio.CancelledError

    monkeypatch.setattr(cli, "_find_wallbox_unit", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [])

    with pytest.raises(asyncio.CancelledError):
        await cli._run(_args(cli, "--restore", str(saved)))

    assert [saved] == cli._SNAPSHOTS


class _Unit:
    """One unit behind a fake path: refuses, or answers a model name."""

    def __init__(self, name: str | None) -> None:
        self.name = name

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        if self.name is None:
            raise IllegalDataAddressError(message="no such unit")
        raw = self.name.encode().ljust(count * 2, b"\0")
        return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, count * 2, 2)]


class _Path:
    """A WiNet-S whose wallbox is at `wallbox`; every other unit refuses."""

    def __init__(self, wallbox: int) -> None:
        self.wallbox = wallbox
        self.asked: list[int] = []

    def for_unit(self, unit: int) -> _Unit:
        self.asked.append(unit)
        return _Unit("AC22E-01" if unit == self.wallbox else None)


@pytest.mark.parametrize("unit", [3, 2, 4])
async def test_a_wallbox_is_found_at_unit_3_2_or_4(cli, unit) -> None:
    path = _Path(unit)

    assert await cli._find_wallbox_unit(path, 1) == unit
    assert 248 not in path.asked


async def test_no_wallbox_behind_the_path_is_none(cli) -> None:
    assert await cli._find_wallbox_unit(_Path(99), 1) is None


async def test_the_search_leaves_a_link_that_answers(cli) -> None:
    """A proxy holds the link after a silent unit; the inverter is asked next."""
    link = Held({1: INVERTER})

    class Path:
        for_unit = staticmethod(link)

    assert await cli._find_wallbox_unit(Path(), 1) is None
    assert await link(1).read_input_registers(4999, 1) == [INVERTER[4999]]


def test_the_inverter_unit_is_1_unless_given(cli) -> None:
    assert _args(cli).unit == 1
    assert _args(cli, "--unit", "2").unit == 2
    assert _args(cli).wallbox_unit is None


def test_an_interrupt_names_the_snapshot_it_leaves(cli, tmp_path, monkeypatch, capsys):
    """Exit 5 and the restore option where a snapshot is left, else exit 1."""
    saved = tmp_path / "x-managed-wallbox-snapshot.json"

    def interrupted(coroutine):
        coroutine.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [saved])

    assert cli.main([HOST, "--leave"]) == 1
    saved.write_text("{}")
    assert cli.main([HOST, "--leave"]) == 5
    assert f"--restore {saved}" in capsys.readouterr().err
    spaced = tmp_path / "My Documents"
    spaced.mkdir()
    saved = spaced / saved.name
    saved.write_text("{}")
    monkeypatch.setattr(cli, "_SNAPSHOTS", [saved])
    assert cli.main([HOST, "--leave"]) == 5
    assert f"--restore '{saved}'" in capsys.readouterr().err


def test_a_snapshot_that_is_not_there_is_said_before_anything_runs(
    cli, tmp_path, capsys
):
    assert cli.main([HOST, "--restore", str(tmp_path / "missing.json")]) == 2
    assert "--restore: no such file" in capsys.readouterr().err


@pytest.mark.parametrize(("restore", "code"), [(True, 5), (False, 1)])
async def test_a_restore_that_finds_no_wallbox_is_not_nothing_ran(
    cli, tmp_path, monkeypatch, restore, code
):
    """The house may still carry the test's values, so it is exit 5."""

    async def nothing(_connection, _inverter_unit):
        return None

    monkeypatch.setattr(cli, "_find_wallbox_unit", nothing)
    saved = tmp_path / "x-managed-wallbox-snapshot.json"
    saved.write_text("{}")
    flags = ["--restore", str(saved)] if restore else []

    assert await cli._run(_args(cli, *flags)) == code
