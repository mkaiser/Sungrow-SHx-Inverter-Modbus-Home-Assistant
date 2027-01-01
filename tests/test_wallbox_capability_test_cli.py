"""The wallbox capability test's driver: consent, files, and what it never publishes.

`sungrow_wallbox_capability_test.py` is the terminal's side of
`sungrow_modbus.wallbox.capability_test`. What it adds is what a library has no
business doing: asking, writing files and choosing an exit code. These tests
drive it with the fake wallbox of `test_wallbox_capability_test.py`.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

import pytest

from sungrow_modbus.wallbox import capability_test as wct

from .conftest import FakeClock
from .wallbox_fakes import FakeWallbox

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "device-diagnosis"
    / "scripts"
    / "python"
    / "sungrow_wallbox_capability_test.py"
)
sys.path.insert(0, str(SCRIPT.parent))

#: An address that must never reach a file.
HOST = "192.0.2.123"


@pytest.fixture
def cli(tmp_path, monkeypatch):
    """Load the script as a module, writing its files under `tmp_path`."""
    spec = importlib.util.spec_from_file_location("sungrow_wallbox_ct", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "_workspace", lambda: tmp_path)
    return module


def _args(cli, *argv: str):
    return cli._parser().parse_args([HOST, *argv])


async def test_without_leave_it_is_a_dry_run_that_writes_nothing(cli, tmp_path, capsys):
    box = FakeWallbox()
    code = await cli._run(_args(cli), box, FakeClock())

    assert code == 0
    assert box.writes == []
    assert "dry run" in capsys.readouterr().err
    assert not list(tmp_path.glob("*snapshot*"))


async def test_leave_without_standalone_writes_nothing(cli, capsys):
    """Refused by the script itself, before the last question is asked."""
    box = FakeWallbox()
    code = await cli._run(_args(cli, "--leave", "--yes"), box, FakeClock())

    assert code == cli.REFUSED_HERE
    assert box.writes == []
    assert "--standalone" in capsys.readouterr().err


async def test_leave_with_nobody_at_a_terminal_is_a_no(cli, monkeypatch, capsys):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    box = FakeWallbox()
    code = await cli._run(_args(cli, "--leave", "--standalone"), box, FakeClock())

    assert code == cli.CANCELLED
    assert box.writes == []
    assert "no --yes" in capsys.readouterr().err


async def test_a_declined_question_writes_nothing(cli, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt="": "")
    box = FakeWallbox()
    code = await cli._run(_args(cli, "--leave", "--standalone"), box, FakeClock())

    assert code == cli.CANCELLED
    assert box.writes == []


async def test_a_run_with_leave_restores_and_keeps_no_address(cli, tmp_path):
    box = FakeWallbox()
    code = await cli._run(
        _args(cli, "--leave", "--standalone", "--yes"), box, FakeClock()
    )

    assert code == 0
    assert box.holding == box.original
    # The snapshot did its job and is gone; the report is what is left.
    assert not list(tmp_path.glob("*snapshot*"))
    (report,) = tmp_path.glob("*-wallbox-capability-test.json")
    text = report.read_text()
    assert HOST not in text
    document = json.loads(text)
    assert document["document"] == "wallbox_capability_test"
    assert document["code"] == 0
    assert document["leave"] is True


async def test_the_snapshot_is_on_disk_before_the_first_write(cli, tmp_path):
    """Seen from inside the first write: the file is already there."""
    box = FakeWallbox()
    seen: list[bool] = []
    real_write = box.write

    async def write(address: int, word: int) -> None:
        seen.append(bool(list(tmp_path.glob("*-wallbox-snapshot.json"))))
        await real_write(address, word)

    box.write = write  # type: ignore[method-assign]
    await cli._run(_args(cli, "--leave", "--standalone", "--yes"), box, FakeClock())

    assert seen
    assert seen[0] is True


async def test_a_run_that_cannot_restore_keeps_its_snapshot_and_exits_5(cli, tmp_path):
    box = FakeWallbox(restore_fails=True)
    code = await cli._run(
        _args(cli, "--leave", "--standalone", "--yes"), box, FakeClock()
    )

    assert code == 5
    assert list(tmp_path.glob("*-wallbox-snapshot.json"))


async def test_a_result_that_cannot_be_written_keeps_the_outcome(
    cli, tmp_path, monkeypatch, capsys
):
    """It ended in a traceback, before the line that names the before-state."""
    save = cli.probe.save_file

    def full(path, text):
        if path.name.endswith("-test.json"):
            raise OSError("no space left on device")
        return save(path, text)

    monkeypatch.setattr(cli.probe, "save_file", full)
    code = await cli._run(
        _args(cli, "--leave", "--standalone", "--yes"),
        FakeWallbox(restore_fails=True),
        FakeClock(),
    )

    assert code == 5
    said = capsys.readouterr().err
    assert "NOT WRITTEN" in said
    assert "--restore takes it" in said


async def test_restore_mode_puts_a_saved_snapshot_back(cli, tmp_path):
    box = FakeWallbox()
    box.holding[wct.OUTPUT_CURRENT] = 100  # left behind by a run that died
    saved = tmp_path / "snapshot.json"
    saved.write_text(
        json.dumps(
            {
                "raw": {str(wct.OUTPUT_CURRENT): 160},
                "touched": [wct.OUTPUT_CURRENT],
            }
        )
    )
    args = _args(cli, "--restore", str(saved))
    code = await cli._run(args, box, FakeClock())

    assert code == 0
    assert box.holding[wct.OUTPUT_CURRENT] == 160


async def test_restore_mode_writes_nothing_a_run_did_not_touch(cli, tmp_path):
    """A run that died before its first write left a snapshot touching nothing.

    The empty list was falsy and read as "no list", so every snapshotted
    register was written back over whatever was set since.
    """
    box = FakeWallbox()
    box.holding[wct.OUTPUT_CURRENT] = 100  # set by somebody else since
    saved = tmp_path / "snapshot.json"
    saved.write_text(json.dumps({"raw": {str(wct.OUTPUT_CURRENT): 160}, "touched": []}))

    assert await cli._run(_args(cli, "--restore", str(saved)), box, FakeClock()) == 0

    assert box.writes == []
    assert box.holding[wct.OUTPUT_CURRENT] == 100


async def test_restore_mode_exits_5_while_the_car_does_not_charge(cli, tmp_path):
    """The file says a car was charging; the register alone would read as back."""
    clock = FakeClock()
    box = FakeWallbox(clock=clock, resumes_after_starts=99)
    await box.write(wct.START_STOP, wct.STOP_WORD)
    saved = tmp_path / "snapshot.json"
    data = {
        "raw": {str(wct.START_STOP): wct.START_WORD},
        "touched": [wct.START_STOP],
        "charging_at_start": True,
    }
    saved.write_text(json.dumps(data))

    with patch.object(wct, "RealClock", lambda: clock):
        assert await cli._run(_args(cli, "--restore", str(saved)), box, clock) == 5

    assert box.holding[wct.START_STOP] == wct.START_WORD


def test_a_failed_reconnect_does_not_put_the_address_in_the_document(cli):
    """A step that failed is kept in the error's own words, which name the host."""
    text = f"ModbusConnectionError: could not connect to {HOST}:516"
    outcome = wct.Outcome(
        3,
        (wct.Step("current 6 A", wct.DROPPED, text),),
        (),
        {"model": "AC22E-01", "refusals": {21202: text}, "guard": text},
        (),
    )

    document = json.dumps(cli.document(outcome, _args(cli, "--leave")))

    assert HOST not in document
    assert "could not connect to the device" in document


def test_the_last_question_names_every_write_the_run_was_given(cli):
    """Leave is given to what the question says, so it says what will be written."""
    asked = cli.question(
        _args(cli, "--leave", "--follow", "--fallback", "--enable", "--max-amps", "13")
    )

    assert "from 6 A up to 13 A (--follow)" in asked
    assert "--fallback" in asked
    assert "--enable" not in asked, "it writes nothing"
    assert "--phase" not in cli.question(_args(cli, "--leave"))


def test_the_address_is_required(cli):
    with pytest.raises(SystemExit):
        cli.main([])


def test_the_default_cap_is_the_librarys(cli):
    assert _args(cli).max_amps == wct.DEFAULT_MAX_AMPS
    assert _args(cli).leave is False


@pytest.mark.parametrize(
    "text", ["{not json", json.dumps({"touched": [21202]}), json.dumps([1, 2])]
)
async def test_a_snapshot_that_cannot_be_read_is_exit_5_not_a_traceback(
    cli, tmp_path, capsys, text
):
    """It was written before the run's first write: the house may be changed."""
    box = FakeWallbox()
    saved = tmp_path / "snapshot.json"
    saved.write_text(text)

    assert await cli._run(_args(cli, "--restore", str(saved)), box, FakeClock()) == 5

    assert box.writes == []
    assert saved.exists()
    assert "cannot be read as a snapshot" in capsys.readouterr().err


def test_an_interrupt_names_the_snapshot_it_leaves(cli, tmp_path, monkeypatch, capsys):
    """Exit 5 and the restore option where a snapshot is left, else exit 1."""
    saved = tmp_path / "x-wallbox-snapshot.json"

    def interrupted(coroutine):
        coroutine.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [saved])

    assert cli.main([HOST, "--leave"]) == 1
    saved.write_text("{}")
    assert cli.main([HOST, "--leave"]) == 5
    assert f"--restore {saved}" in capsys.readouterr().err


def test_an_interrupt_before_the_first_write_left_nothing(
    cli, tmp_path, monkeypatch, capsys
):
    """The snapshot is saved before any write: touching nothing, it is no alarm."""
    saved = tmp_path / "x-wallbox-snapshot.json"
    saved.write_text(json.dumps({"raw": {"21202": 160}, "touched": []}))

    def interrupted(coroutine):
        coroutine.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [saved])

    assert cli.main([HOST, "--leave"]) == 1
    assert "Nothing is left changed" in capsys.readouterr().err
    saved.write_text(json.dumps({"raw": {"21202": 160}, "touched": [21202]}))
    assert cli.main([HOST, "--leave"]) == 5


def test_the_restore_command_pastes_from_a_folder_with_a_space(
    cli, tmp_path, monkeypatch, capsys
):
    """The one command exit 5 points to has to survive a paste."""
    folder = tmp_path / "My Documents"
    folder.mkdir()
    saved = folder / "x-wallbox-snapshot.json"
    saved.write_text("{}")

    def interrupted(coroutine):
        coroutine.close()
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [saved])

    assert cli.main([HOST, "--leave"]) == 5
    assert f"--restore '{saved}'" in capsys.readouterr().err


@pytest.mark.parametrize("option", ["--restore", "--merge-into"])
def test_a_file_that_is_not_there_is_said_before_anything_runs(
    cli, tmp_path, capsys, option
):
    missing = tmp_path / "missing.json"

    assert cli.main([HOST, option, str(missing)]) == 2
    assert f"{option}: no such file" in capsys.readouterr().err


def test_a_run_declined_is_not_a_negative_exit_code(cli, monkeypatch):
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)

    assert cli.main([HOST, "--leave", "--standalone"]) == 1


async def test_a_document_that_cannot_take_the_run_keeps_the_runs_own_file(
    cli, tmp_path, capsys
):
    """The merge came first, and its traceback took the result with it."""
    target = tmp_path / "diagnosis.json"
    target.write_text("not a document")
    code = await cli._run(
        _args(cli, "--leave", "--standalone", "--yes", "--merge-into", str(target)),
        FakeWallbox(),
        FakeClock(),
    )

    assert code == 0
    assert list(tmp_path.glob("*-wallbox-capability-test.json"))
    assert not list(tmp_path.glob("*-wallbox-snapshot.json"))
    assert "NOT merged" in capsys.readouterr().err


async def test_a_ctrl_c_whose_restore_put_everything_back_leaves_no_snapshot(
    cli, tmp_path
) -> None:
    """The finished restore decides, not the cancellation that threw its result away.

    A Ctrl+C cancels the run once; the restore runs to its end behind its
    shield. That used to end in exit 5 and an instruction to restore a house
    that was already back.
    """
    box = FakeWallbox()
    real = box.write
    task: asyncio.Task[int]

    async def write(address: int, word: int) -> None:
        await real(address, word)
        if len(box.writes) == 1:
            task.cancel()

    box.write = write  # type: ignore[method-assign]
    task = asyncio.ensure_future(
        cli._run(_args(cli, "--leave", "--standalone", "--yes"), box, FakeClock())
    )
    with pytest.raises(asyncio.CancelledError):
        await task

    assert box.holding == box.original
    assert not list(tmp_path.glob("*-wallbox-snapshot.json"))


async def test_a_ctrl_c_whose_restore_failed_keeps_the_snapshot(cli, tmp_path) -> None:
    box = FakeWallbox(restore_fails=True)
    real = box.write
    task: asyncio.Task[int]

    async def write(address: int, word: int) -> None:
        await real(address, word)
        if len(box.writes) == 1:
            task.cancel()

    box.write = write  # type: ignore[method-assign]
    task = asyncio.ensure_future(
        cli._run(_args(cli, "--leave", "--standalone", "--yes"), box, FakeClock())
    )
    with pytest.raises(asyncio.CancelledError):
        await task

    assert list(tmp_path.glob("*-wallbox-snapshot.json"))
