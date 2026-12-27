"""Folding a write result into a published diagnosis, from the terminal.

`device-diagnosis/scripts/python/sungrow_capability_test.py --merge-into` edits
a document in
`device-diagnosis/`, which is public. So the merge is held to two
things: it never publishes what identifies a house, and the document's schema
number keeps saying what the document can carry.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import sys

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus.diagnosis_document import SCHEMA
from sungrow_modbus.hybrid_inverter import export_scale
from sungrow_modbus.hybrid_inverter.export_scale import Result

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "device-diagnosis"
    / "scripts"
    / "python"
    / "sungrow_capability_test.py"
)

# The script imports its siblings (`probe`, ...) as a launcher run finds them.
sys.path.insert(0, str(SCRIPT.parent))


@pytest.fixture(scope="module")
def cli():
    """Load the script as a module, the way it is run."""
    spec = importlib.util.spec_from_file_location("sungrow_capability_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _block() -> dict:
    return export_scale.document(
        Result(
            1,
            "this firmware stores a written word as handed",
            held=11880,
            wrote=11880,
            response="accepted",
        )
    )


def _document(tmp_path: Path, schema: int) -> Path:
    path = tmp_path / "diagnosis_document.json"
    path.write_text(json.dumps({"schema": schema, "device": {}}))
    return path


def test_an_export_scale_block_stamps_the_schema_that_admits_it(cli, tmp_path):
    """A document carrying the block claims the number that defines it."""
    path = _document(tmp_path, cli.EXPORT_SCALE_SCHEMA - 1)

    cli._merge(path, "export_scale", _block(), "A123456789", "192.0.2.10")

    document = json.loads(path.read_text())
    assert document["schema"] == cli.EXPORT_SCALE_SCHEMA
    assert document["export_scale"]["write_units_per_count"] == 1
    assert document["export_scale"]["answer"] == "stores a written word as handed"


def test_a_newer_document_keeps_its_own_number(cli, tmp_path):
    """Stamping the newest number would claim what the merge did not record.

    Schema 24 says a document without `steps_lost` lost no step, which a
    document from 23 never recorded either way.
    """
    path = _document(tmp_path, SCHEMA - 1)

    cli._merge(path, "export_scale", _block(), "A123456789", "192.0.2.10")

    assert json.loads(path.read_text())["schema"] == SCHEMA - 1


def test_a_document_too_old_for_the_number_is_refused(cli, tmp_path):
    """Stamping 20 on a document from before 19 would claim fields it lacks."""
    path = _document(tmp_path, cli.EXPORT_SCALE_SCHEMA - 2)
    before = path.read_text()

    with pytest.raises(ValueError, match="too old"):
        cli._merge(path, "export_scale", _block(), "A123456789", "192.0.2.10")

    assert path.read_text() == before


def test_a_capability_test_block_leaves_the_schema_alone(cli, tmp_path):
    """`capability_test` has been admitted since 19; merging it changes no claim."""
    path = _document(tmp_path, SCHEMA - 1)

    cli._merge(path, "capability_test", {"schema": 2}, "A123456789", "192.0.2.10")

    assert json.loads(path.read_text())["schema"] == SCHEMA - 1


def test_a_block_carrying_the_serial_is_never_written(cli, tmp_path):
    """The block is anonymous by construction; the merge checks anyway."""
    path = _document(tmp_path, SCHEMA - 1)
    block = {**_block(), "reason": "read A123456789"}

    with pytest.raises(ValueError, match="serial"):
        cli._merge(path, "export_scale", block, "A123456789", "192.0.2.10")

    assert "A123456789" not in path.read_text()


def _run_block(direct: bool = True, check: str = "forced charge") -> dict:
    return {
        "schema": 2,
        "outcome": 0,
        "conditions": {"direct_connection": direct},
        "readback": [],
        "effects": [{"check": check, "verdict": "the inverter did as it was told"}],
        "restored": [],
        "not_established": [],
    }


def test_a_second_run_is_folded_beside_the_first(cli, tmp_path):
    """A run at noon and one after dark, merged into one file, are both kept."""
    path = _document(tmp_path, SCHEMA - 1)
    document = json.loads(path.read_text())
    document["read_at"] = "2026-11-08T11:00:00+00:00"
    document["capability_test"] = _run_block()
    path.write_text(json.dumps(document))

    cli._merge(
        path,
        "capability_test",
        _run_block(check="site import limit"),
        "A123456789",
        "192.0.2.10",
    )
    cli._merge(path, "capability_test", _run_block(), "A123456789", "192.0.2.10")

    block = json.loads(path.read_text())["capability_test"]
    assert block["schema"] == 3
    assert len(block["runs"]) == 3
    # The block that was there has no date of its own; the reading's is used.
    assert block["runs"][0]["read_at"] == "2026-11-08T11:00:00+00:00"
    assert {row["check"] for row in block["effects"]} == {
        "forced charge",
        "site import limit",
    }


def test_a_run_on_another_path_is_refused_unless_replaced(cli, tmp_path):
    """A dongle's readback is its cache; it never folds beside a cable's."""
    path = _document(tmp_path, SCHEMA - 1)
    cli._merge(path, "capability_test", _run_block(), "A123456789", "192.0.2.10")
    before = path.read_text()

    with pytest.raises(ValueError, match="--replace"):
        cli._merge(
            path,
            "capability_test",
            _run_block(direct=False),
            "A123456789",
            "192.0.2.10",
        )
    assert path.read_text() == before

    cli._merge(
        path,
        "capability_test",
        _run_block(direct=False),
        "A123456789",
        "192.0.2.10",
        replace=True,
    )
    assert json.loads(path.read_text())["capability_test"]["schema"] == 2


def test_a_block_under_the_old_key_is_folded_and_not_left_behind(cli, tmp_path):
    """Before schema 25 the block was `control_test`."""
    path = _document(tmp_path, 24)
    document = json.loads(path.read_text())
    document["control_test"] = _run_block()
    path.write_text(json.dumps(document))

    cli._merge(path, "capability_test", _run_block(), "A123456789", "192.0.2.10")

    document = json.loads(path.read_text())
    assert "control_test" not in document
    assert len(document["capability_test"]["runs"]) == 2


# -- the two prompts before the first write ----------------------------------


def _at_a_terminal(monkeypatch, cli, answers: list[str | type[BaseException]]):
    """Make the script believe a person is typing these answers."""
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    queue = list(answers)

    def typed(_prompt: str = "") -> str:
        answer = queue.pop(0)
        if isinstance(answer, type):
            raise answer
        return answer

    monkeypatch.setattr("builtins.input", typed)


def test_the_restart_is_asked_as_a_permission(cli, monkeypatch, capsys) -> None:
    prompts: list[str] = []
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(
        "builtins.input", lambda prompt="": prompts.append(prompt) or "y"
    )

    assert cli._ask_restart(None) is True
    assert "Do you permit the test to stop and restart the inverter?" in prompts[0]
    # The measured times, not the guess that was there before measuring.
    assert "3 to 4 minutes" in capsys.readouterr().err


def test_enter_starts_the_run(cli, monkeypatch) -> None:
    _at_a_terminal(monkeypatch, cli, [""])
    assert cli._ready(dry_run=False) is True


@pytest.mark.parametrize("stop", [KeyboardInterrupt, EOFError])
def test_cancelling_at_the_last_prompt_writes_nothing(
    cli, monkeypatch, capsys, stop
) -> None:
    _at_a_terminal(monkeypatch, cli, [stop])
    assert cli._ready(dry_run=False) is False
    assert "Nothing was written" in capsys.readouterr().err


def test_nobody_at_a_terminal_is_not_waited_for(cli, monkeypatch) -> None:
    """A scripted run answers the questions with flags and goes ahead."""
    monkeypatch.setattr(cli.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr("builtins.input", lambda *_: pytest.fail("asked anyway"))
    assert cli._ready(dry_run=False) is True
    assert cli._ask_restart(None) is False


def test_a_run_writes_beside_itself(cli, tmp_path, monkeypatch) -> None:
    """Beside the launcher, whatever folder the run was started from."""
    monkeypatch.chdir(tmp_path)
    assert cli._workspace() == SCRIPT.parents[2]


# -- the snapshot: written before the first write, gone once all is back ------


class _Clock:
    """Advance instead of waiting, so a ten-minute budget costs no time."""

    def __init__(self) -> None:
        self.now = 0.0

    def monotonic(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.now += seconds


class _NoPack:
    """A unit nothing answers on: the house has no Sungrow pack."""

    async def read_input_registers(self, *_args):
        raise ModbusTimeoutError("Response timeout")


class _Connection:
    def for_unit(self, _unit_id: int) -> _NoPack:
        return _NoPack()

    async def close(self) -> None:
        pass


def _args(**overrides) -> argparse.Namespace:
    values = {
        "host": "192.0.2.10",
        "port": 502,
        "unit": 1,
        "timeout": 1.0,
        "dry_run": False,
        "allow_dark": False,
        "enable_export_limit": False,
        "cut_pv": False,
        "restart": False,
        "start_only": False,
        "restart_only": False,
        "export_scale": False,
        "simulated": True,
        "restore": None,
        "merge_into": None,
        "replace": False,
        "yes": False,
    }
    return argparse.Namespace(**{**values, **overrides})


@pytest.fixture
def wired(cli, monkeypatch, tmp_path, sungrow_unit: MockModbusUnit):
    """Point `_run` at a mock inverter and a temporary folder.

    Returns a list the snapshot paths are recorded in as they are written, so a
    test can tell "never written" from "written and then removed".
    """
    sungrow_unit.input[5621] = 0
    sungrow_unit.input[5622] = 1000
    sungrow_unit.input[5627] = 50

    async def connect(*_args):
        return _Connection(), sungrow_unit

    written: list[Path] = []

    class Recording(cli.CapabilityTest):
        def __init__(self, *args, on_snapshot=None, **kwargs):
            async def record(snapshot):
                await on_snapshot(snapshot)
                written.extend(tmp_path.glob("*-snapshot.json"))

            super().__init__(
                *args,
                clock=_Clock(),
                on_snapshot=None if on_snapshot is None else record,
                **kwargs,
            )

    monkeypatch.setattr(cli, "_connect", connect)
    monkeypatch.setattr(cli, "_workspace", lambda: tmp_path)
    monkeypatch.setattr(cli, "CapabilityTest", Recording)
    return written


async def test_a_clean_run_removes_its_snapshot(cli, wired, tmp_path) -> None:
    code = await cli._run(_args())

    assert code != 5
    assert wired, "the snapshot is written before the first write"
    assert not list(tmp_path.glob("*-snapshot.json"))
    assert list(tmp_path.glob("*-capability_test.json"))


async def test_the_snapshot_reaches_the_disk_before_the_first_write(
    cli, wired, tmp_path, monkeypatch
) -> None:
    """Through `_save`, which fsyncs: a cached file is lost with the power."""
    synced: list[str] = []
    real_fsync = cli.os.fsync

    def fsync(fd: int) -> None:
        # Match by inode rather than `/proc/self/fd`, which only Linux has.
        inode = cli.os.fstat(fd).st_ino
        for entry in tmp_path.iterdir():
            if entry.stat().st_ino == inode:
                synced.append(entry.name)
                break
        real_fsync(fd)

    monkeypatch.setattr(cli.os, "fsync", fsync)
    await cli._run(_args())

    assert any(name.endswith("-snapshot.json") for name in synced), synced


def test_a_snapshot_that_cannot_be_saved_again_keeps_the_one_before(
    cli, tmp_path, monkeypatch
) -> None:
    """Written in place, a full disk left an empty file and no way back."""
    saved = cli._save(tmp_path, "x", "snapshot.json", '{"raw": {"a": 1}}')

    def full(fd: int) -> None:
        raise OSError("no space left on device")

    monkeypatch.setattr(cli.os, "fsync", full)
    with pytest.raises(OSError, match="no space"):
        cli._save(tmp_path, "x", "snapshot.json", '{"raw": {"a": 2}}')

    assert json.loads(saved.read_text()) == {"raw": {"a": 1}}
    assert [path.name for path in tmp_path.iterdir()] == [saved.name]


def test_a_bare_host_name_is_no_address(cli, tmp_path) -> None:
    """Every block says "inverter", so a host of that name refused every merge."""
    path = _document(tmp_path, SCHEMA - 1)

    cli._merge(path, "capability_test", _run_block(), "A123456789", "inverter")

    assert "capability_test" in json.loads(path.read_text())


@pytest.mark.parametrize("host", ["192.0.2.10", "wr.example.org", "fe80::1"])
def test_an_address_in_the_block_is_never_merged(cli, tmp_path, host) -> None:
    path = _document(tmp_path, SCHEMA - 1)
    before = path.read_text()

    with pytest.raises(ValueError, match="address"):
        cli._merge(path, "export_scale", {"reason": f"lost {host}"}, None, host)

    assert path.read_text() == before


async def test_a_refused_merge_does_not_hide_what_was_left_changed(
    cli, wired, tmp_path, monkeypatch, capsys
) -> None:
    """The refusal ended the process: exit 1, and no restore command."""
    target = _document(tmp_path, SCHEMA - 1)
    original = cli.CapabilityTest

    class Stubborn(original):
        async def async_run(self):
            outcome = await super().async_run()
            stuck = outcome.restores[0]._replace(restored=False)
            return outcome._replace(code=5, restores=(stuck, *outcome.restores[1:]))

    monkeypatch.setattr(cli, "CapabilityTest", Stubborn)
    monkeypatch.setattr(cli.probe, "names_address", lambda text, host: True)

    code = await cli._run(_args(merge_into=str(target)))

    assert code == 5
    said = capsys.readouterr().err
    assert "refusing to merge" in said
    assert "--restore " in said


async def test_a_run_that_left_something_keeps_its_snapshot(
    cli, wired, tmp_path, monkeypatch, capsys
) -> None:
    """The snapshot is the way out, so it stays until the house is back."""
    original = cli.CapabilityTest

    class Stubborn(original):
        async def async_run(self):
            outcome = await super().async_run()
            stuck = outcome.restores[0]._replace(restored=False)
            return outcome._replace(code=5, restores=(stuck, *outcome.restores[1:]))

    monkeypatch.setattr(cli, "CapabilityTest", Stubborn)

    code = await cli._run(_args())

    assert code == 5
    (snapshot,) = tmp_path.glob("*-snapshot.json")
    assert f"--restore {snapshot}" in capsys.readouterr().err


def _snapshot_file(cli, tmp_path: Path) -> Path:
    """Write the snapshot of a run that died with both SoC bounds moved."""
    path = tmp_path / "x-snapshot.json"
    snapshot = cli.Snapshot(
        taken_at=0.0, values={"battery_min_soc": 10.0, "battery_max_soc": 95.0}
    )
    path.write_text(json.dumps(snapshot.to_dict()))
    return path


async def test_a_restore_reads_identity_and_the_battery_settings_only(
    cli, wired, tmp_path, monkeypatch, sungrow_unit
) -> None:
    """The full poll's minutes of back-off are minutes the house stays changed.

    The restore needs identity and the battery settings, where `soc_pair_order`
    finds the current bounds; every control it re-reads itself.
    """

    async def full_poll(_self):
        pytest.fail("a restore ran the full poll")

    monkeypatch.setattr(cli.SungrowInverter, "async_update", full_poll)
    snapshot = _snapshot_file(cli, tmp_path)

    code = await cli._run(_args(restore=str(snapshot)))

    assert code == cli.RESTORED
    assert not snapshot.exists()
    assert sungrow_unit.holding[13057] == 950
    assert sungrow_unit.holding[13058] == 100


class _Unreachable:
    """A unit whose every read loses the link, as a session-starved inverter does."""

    def __getattr__(self, _name: str):
        async def lost(*_args, **_kwargs):
            raise ConnectionResetError("Connection lost before response was received")

        return lost


async def test_a_restore_that_cannot_connect_exits_5_and_keeps_its_snapshot(
    cli, wired, tmp_path, monkeypatch, capsys
) -> None:
    """Exit 1 says nothing ran; a snapshot on disk says the house may be changed."""

    async def connect(*_args):
        return _Connection(), _Unreachable()

    monkeypatch.setattr(cli, "_connect", connect)
    monkeypatch.setattr(cli, "OPENING_BACKOFF", ())
    snapshot = _snapshot_file(cli, tmp_path)

    code = await cli._run(_args(restore=str(snapshot)))

    assert code == 5
    assert snapshot.exists()
    assert (
        "./diagnosis.sh tests 192.0.2.10 --port 502 --unit 1 "
        f"--restore {snapshot}" in capsys.readouterr().err
    )


async def test_a_dry_run_never_writes_a_snapshot(cli, wired, tmp_path) -> None:
    await cli._run(_args(dry_run=True))

    assert not wired
    assert not list(tmp_path.glob("*-snapshot.json"))


async def test_a_dry_run_does_not_claim_its_checks_ran(cli, wired, tmp_path) -> None:
    """A dry run's 0 says "the plan resolved", never "every check ran".

    Measured: a dry run against a real inverter printed "every planned check
    ran and every readback matched (exit 0)" over a table of "not run" rows.
    """
    import json

    from sungrow_modbus import capability_test

    assert cli.DRY_RUN_MEANS == capability_test.DRY_RUN_MEANS
    code = await cli._run(_args(dry_run=True))

    assert code == 0
    (result,) = tmp_path.glob("*-capability_test.json")
    document = json.loads(result.read_text())
    assert document["outcome_means"] == capability_test.DRY_RUN_MEANS
    assert cli._means(0, True) == capability_test.DRY_RUN_MEANS
    assert cli._means(0, False) == capability_test.CODES[0]


def test_a_relative_document_is_the_callers_and_a_missing_one_stops_the_run(
    cli, tmp_path, monkeypatch, capsys
) -> None:
    """The launchers change into their own folder, so a relative path was theirs.

    Measured on fwitten's slave: a whole run, restart included, then
    `--merge-into device-diagnosis/...` failed to open and was reported as
    "nothing ran -- could not connect". Now resolved against the caller's
    directory, and a file that is not there ends the run before it connects.
    """
    document = tmp_path / "doc.json"
    document.write_text("{}")
    monkeypatch.setenv("SUNGROW_CALLER_DIR", str(tmp_path))
    assert cli._caller_path("doc.json") == document
    assert cli._caller_path(str(document)) == document

    connected: list[str] = []

    async def no_run(args) -> int:
        connected.append(args.merge_into)
        return 0

    monkeypatch.setattr(cli, "_run", no_run)
    monkeypatch.setattr(
        cli.sys, "argv", ["x", "192.0.2.1", "--merge-into", "missing.json"]
    )
    assert cli.main() == 2
    assert not connected
    assert "no such file" in capsys.readouterr().err

    monkeypatch.setattr(cli.sys, "argv", ["x", "192.0.2.1", "--merge-into", "doc.json"])
    assert cli.main() == 0
    assert connected == [str(document)]


async def test_a_document_that_cannot_be_written_is_not_a_failed_link(
    cli, wired, tmp_path, capsys
) -> None:
    """After a complete run, a failed merge says so and keeps the run's code.

    Let out to the handler built for a link that never came up, it would
    print "exit 1: nothing ran -- could not connect" beneath a whole report.
    The measured result must survive it, beside the script.
    """
    gone = tmp_path / "removed-since-the-run-started.json"

    code = await cli._run(_args(merge_into=str(gone)))

    assert code not in (1, 5)
    (result,) = tmp_path.glob("*-capability_test.json")
    err = capsys.readouterr().err
    assert f"NOT WRITTEN: the merge into {gone}" in err
    assert f"the result is in {result}" in err


async def test_leave_given_beforehand_does_not_wait_for_enter(
    cli, wired, monkeypatch
) -> None:
    """The diagnosis asks among its questions; the run then needs nobody at the keys."""
    monkeypatch.setattr(cli, "_ready", lambda _dry: pytest.fail("waited for Enter"))

    code = await cli._run(_args(simulated=False, yes=True, allow_dark=True))

    assert code != 5


def test_the_parser_is_what_the_diagnosis_builds_its_run_from(cli) -> None:
    args = cli._parser().parse_args(["192.0.2.1", "--yes", "--restart"])

    assert args.yes is True
    assert args.restart is True
    assert args.enable_export_limit is False


@pytest.mark.parametrize("on_disk", [False, True])
def test_an_interrupt_exits_5_only_with_a_snapshot_on_disk(
    cli, monkeypatch, tmp_path, capsys, on_disk: bool
) -> None:
    """Exit 5 means a house may be left changed: a snapshot says so, or nothing.

    Interrupted at a prompt, or before the first write, there is no snapshot,
    and 5 would make the one code that means a changed house mean nothing.
    """
    snapshot = tmp_path / "x-snapshot.json"
    if on_disk:
        snapshot.write_text("{}")

    def interrupted(coroutine: object, *_args: object) -> int:
        coroutine.close()  # type: ignore[attr-defined]
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "_resolve_paths", lambda _args: True)
    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [snapshot])

    code = cli.main(["192.0.2.1"])

    assert code == (5 if on_disk else cli.COULD_NOT_RUN)
    assert ("--restore" in capsys.readouterr().err) is on_disk


def test_the_restore_commands_paste_from_a_folder_with_a_space(cli, tmp_path) -> None:
    """The one command exit 5 points to has to survive a paste."""
    snapshot = tmp_path / "My Documents" / "x-snapshot.json"
    args = argparse.Namespace(host="192.0.2.1", port=502, unit=1)

    assert cli._restore_command(args, snapshot).endswith(f"--restore '{snapshot}'")
    assert cli.interrupted_command(snapshot).endswith(f"--restore '{snapshot}'")


@pytest.mark.parametrize(
    ("state", "code"), [("never reached", 1), ("put back", 1), ("left", 5)]
)
def test_the_diagnosis_interrupted_reads_the_capability_test_s_snapshot(
    monkeypatch, tmp_path, state: str, code: int
) -> None:
    """Leave given at the prompt is not on `args`; the snapshot file decides."""
    import sys

    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location(
        "sungrow_diagnosis", SCRIPT.parent / "sungrow_diagnosis.py"
    )
    assert spec and spec.loader
    diagnosis = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diagnosis)
    test = sys.modules["sungrow_capability_test"]

    snapshot = tmp_path / "x-snapshot.json"
    started = [] if state == "never reached" else [snapshot]
    if state == "left":
        snapshot.write_text("{}")

    def interrupted(coroutine: object, *_args: object) -> int:
        coroutine.close()  # type: ignore[attr-defined]
        raise KeyboardInterrupt

    monkeypatch.setattr(diagnosis.probe, "run", interrupted)
    monkeypatch.setattr(test, "_SNAPSHOTS", started)

    assert diagnosis.main(["192.0.2.1"]) == code


@pytest.mark.parametrize(
    ("raised", "expected"),
    [
        ("timeout", "NoAnswer"),
        ("lost", "NoAnswer"),
        ("busy", "NoAnswer"),
        ("refused", None),
        ("zeros", None),
        ("name", "Found"),
    ],
)
async def test_a_wallbox_probe_tells_a_lost_read_from_a_refusal(
    monkeypatch, raised: str, expected: str | None
) -> None:
    """A TLS read the link lost is no answer, not "no wallbox here".

    Raised by the unit's own read: `wallbox.probe_units` answers None for a
    lost read and a refusal alike, so going through it read both as absence.
    """
    from modbus_connection import (
        IllegalFunctionError,
        ModbusConnectionError,
        ModbusTimeoutError,
        ServerDeviceBusyError,
    )

    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location(
        "wallbox_direct", SCRIPT.parent / "wallbox_direct.py"
    )
    assert spec and spec.loader
    direct = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(direct)

    errors = {
        "timeout": ModbusTimeoutError("no answer"),
        "lost": ModbusConnectionError("the session dropped"),
        "busy": ServerDeviceBusyError(message="server device busy"),
        "refused": IllegalFunctionError(message="refused"),
    }
    length = direct.wallbox_reader.MODEL_NAME.length
    name = [int.from_bytes(b"AC", "big"), int.from_bytes(b"22", "big")]
    name += [int.from_bytes(b"E-", "big"), int.from_bytes(b"01", "big")]
    words = {"zeros": [0] * length, "name": name + [0] * (length - len(name))}

    class Unit:
        async def read_input_registers(self, _address: int, _count: int) -> list[int]:
            if raised in errors:
                raise errors[raised]
            return words[raised]

        read_holding_registers = read_input_registers

    class Connection:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        def for_unit(self, _unit: int) -> object:
            return Unit()

        async def close(self) -> None:
            pass

    monkeypatch.setattr(direct, "ModbusConnection", Connection)

    found = await direct.async_identify("192.0.2.1")

    if expected is None:
        assert found is None
    else:
        assert type(found).__name__ == expected


@pytest.mark.parametrize(
    ("effects", "dry_run", "said"),
    [
        ((object(),), False, "no readback to count"),
        ((object(),), True, "nothing was written"),
        ((), False, "nothing was written"),
    ],
)
def test_a_run_without_readbacks_does_not_claim_it_wrote_nothing(
    cli, effects, dry_run: bool, said: str
) -> None:
    """The forced startup writes 13017 and has no readback row."""
    outcome = argparse.Namespace(
        probes=(), effects=effects, conditions={"dry_run": dry_run}
    )
    assert cli.summarise(outcome) == said


@pytest.mark.parametrize(
    ("conditions", "says"),
    [
        ({"direct_connection": True}, "read back at its original value"),
        ({"direct_connection": False}, "Nothing could be read back to prove it"),
        ({"direct_connection": None}, "Nothing could be read back to prove it"),
        ({"direct_connection": False, "dry_run": True}, "nothing was written"),
    ],
)
def test_the_report_claims_a_readback_only_over_a_cable(
    cli, conditions: dict[str, bool | None], says: str
) -> None:
    """At bar12 it said "read back" of five words the restore had zeroed."""
    from sungrow_modbus.capability_test.records import Outcome

    outcome = Outcome(0, (), (), (), None, conditions, ())
    text = cli.report(outcome, title="t")
    section = text.split("## What is still changed", 1)[1].split("\n## ", 1)[0]
    assert says in section
    assert ("read back at its" in section) is (
        conditions == {"direct_connection": True}
    )


def test_a_restore_has_no_dry_run(cli, tmp_path, capsys) -> None:
    """Through a dongle it claimed every register back and wrote none."""
    saved = tmp_path / "x-snapshot.json"
    saved.write_text("{}")

    with pytest.raises(SystemExit) as stopped:
        cli.main(["192.0.2.1", "--restore", str(saved), "--dry-run"])

    assert stopped.value.code == 2
    assert "no dry run" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("rows", "stopped_at", "back"),
    [
        (None, None, False),  # no restore ran: nothing is known to be back
        ([True, True], None, True),
        ([True, False], None, False),
        ([True], 12.5, False),  # every setting back, the inverter still stopped
        ([], None, True),
    ],
)
def test_an_interrupted_run_is_judged_by_its_finished_restore(
    cli, rows, stopped_at, back
) -> None:
    """After a Ctrl+C the snapshot goes only where everything went back."""
    from types import SimpleNamespace

    run = SimpleNamespace(
        last_restores=None
        if rows is None
        else [SimpleNamespace(restored=row) for row in rows],
        snapshot=SimpleNamespace(stopped_at=stopped_at),
    )
    assert cli._all_back(run) is back


def test_an_interrupt_after_an_export_scale_write_exits_5(
    cli, monkeypatch, capsys
) -> None:
    """`--export-scale` keeps no snapshot, so its write is remembered instead.

    Cancelled after the write, the probe's `left_changed` never arrives, and
    "nothing is left changed" would be a sentence about a house nobody read.
    """

    def interrupted(coroutine: object, *_args: object) -> int:
        coroutine.close()  # type: ignore[attr-defined]
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.probe, "run", interrupted)
    monkeypatch.setattr(cli, "_SNAPSHOTS", [])
    monkeypatch.setattr(cli, "_UNSNAPSHOTTED", ["13074 held 10000 W."])

    code = cli.main(["192.0.2.1", "--export-scale"])

    said = capsys.readouterr().err
    assert code == 5
    assert "13074 held 10000 W." in said
    assert "Nothing is left changed" not in said


async def test_an_export_scale_probe_that_returned_has_said_everything(
    cli, wired, monkeypatch
) -> None:
    """Once the probe is back, `left_changed` decides, and nothing is pending."""

    async def probed(_device, *, on_write, **_kwargs) -> Result:
        on_write("13074 held 10000 W.")
        return Result(1, "as handed", held=10000, wrote=10000, response="accepted")

    monkeypatch.setattr(cli, "_UNSNAPSHOTTED", [])
    monkeypatch.setattr(cli.export_scale, "async_probe", probed)

    assert await cli._run(_args(export_scale=True)) == 0
    assert cli._UNSNAPSHOTTED == []


async def test_an_export_scale_probe_that_died_after_its_write_exits_5(
    cli, wired, monkeypatch, capsys
) -> None:
    """An error after the write is not "nothing ran -- could not connect"."""

    async def died(_device, *, on_write, **_kwargs) -> Result:
        on_write("13074 held 10000 W.")
        raise ModbusTimeoutError("no answer")

    monkeypatch.setattr(cli, "_UNSNAPSHOTTED", [])
    monkeypatch.setattr(cli.export_scale, "async_probe", died)

    assert await cli._run(_args(export_scale=True)) == 5
    assert "13074 held 10000 W." in capsys.readouterr().err


def test_a_simulators_export_scale_is_never_merged(cli, tmp_path, capsys) -> None:
    """A simulator stores raw words; its answer is no measurement of a firmware."""
    document = _document(tmp_path, cli.EXPORT_SCALE_SCHEMA)

    with pytest.raises(SystemExit) as stopped:
        cli.main(
            [
                "192.0.2.1",
                "--export-scale",
                "--simulated",
                "--merge-into",
                str(document),
            ]
        )

    assert stopped.value.code == 2
    assert "simulated" in capsys.readouterr().err
    assert "export_scale" not in json.loads(document.read_text())


@pytest.mark.parametrize("content", ["{not json", "[]", '{"values": 3}'])
async def test_a_damaged_snapshot_ends_in_a_sentence_and_exit_5(
    cli, wired, tmp_path, capsys, content: str
) -> None:
    """The file says a house may be changed; unreadable, it still says that."""
    snapshot = tmp_path / "x-snapshot.json"
    snapshot.write_text(content)

    code = await cli._run(_args(restore=str(snapshot)))

    assert code == 5
    assert snapshot.exists()
    assert "cannot be read as a snapshot" in capsys.readouterr().err


def test_a_printed_command_is_one_windows_can_paste(cli, monkeypatch, tmp_path) -> None:
    """`cmd.exe` knows neither `./diagnosis.sh` nor a single-quoted path."""
    import types

    monkeypatch.setattr(cli.probe, "os", types.SimpleNamespace(name="nt"))
    args = argparse.Namespace(host="192.0.2.1", port=502, unit=1)

    command = cli._restore_command(args, r"C:\Users\Jo Doe\x-snapshot.json")

    assert command.startswith("diagnosis.cmd tests 192.0.2.1 ")
    assert command.endswith(r'--restore "C:\Users\Jo Doe\x-snapshot.json"')
    assert cli.probe.quoted("plain.json") == "plain.json"
    assert cli.probe.quoted('say "hi"\\') == r'"say \"hi\"\\"'
    assert cli.probe.joined(["--unit", 1, "a b"]) == '--unit 1 "a b"'
