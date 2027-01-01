"""Ctrl+C from a terminal cannot cut a restore short (`probe.run`).

`asyncio.run` raises `KeyboardInterrupt` inside the loop on the second Ctrl+C,
which no shield absorbs. The scripts' own runner cancels once and afterwards
only says that a restore is going on. At a question, which comes before any
write, a Ctrl+C stops there (`probe_asking.prompt`). Driven here with real
signals.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
from pathlib import Path
import signal
import sys
import threading
from types import ModuleType

import pytest

from sungrow_modbus.shield import shielded

from .conftest import FakeClock
from .wallbox_fakes import FakeWallbox

SCRIPTS = (
    Path(__file__).resolve().parents[1] / "device-diagnosis" / "scripts" / "python"
)

pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="sends itself a signal with os.kill"
)


@pytest.fixture(scope="module")
def probe() -> ModuleType:
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(
            "probe_under_interrupt", SCRIPTS / "probe.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(SCRIPTS))
    return module


def _load(name: str) -> ModuleType:
    """Load a script as its launcher finds it, its siblings importable."""
    sys.path.insert(0, str(SCRIPTS))
    try:
        spec = importlib.util.spec_from_file_location(
            f"{name}_under_interrupt", SCRIPTS / f"{name}.py"
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(SCRIPTS))
    return module


@pytest.fixture(scope="module")
def asking() -> ModuleType:
    return _load("probe_asking")


def _ctrl_c() -> None:
    os.kill(os.getpid(), signal.SIGINT)


def _ctrl_c_at_the_question(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Play a person at a terminal who presses Ctrl+C at every question.

    Returns the questions asked. The answer after the Ctrl+C is what the old
    handler let through once Enter was pressed.
    """
    monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
    asked: list[str] = []

    def typed(question: str = "") -> str:
        asked.append(question)
        _ctrl_c()
        return "y"

    monkeypatch.setattr("builtins.input", typed)
    return asked


def test_ctrl_c_twice_lets_the_restore_finish(
    probe: ModuleType, capfd: pytest.CaptureFixture[str]
) -> None:
    done: list[str] = []

    async def restore() -> None:
        await asyncio.sleep(0.3)
        done.append("restored")

    async def run() -> None:
        loop = asyncio.get_running_loop()
        loop.call_later(0.05, _ctrl_c)
        loop.call_later(0.10, _ctrl_c)
        loop.call_later(0.15, _ctrl_c)
        try:
            await asyncio.sleep(10)
        finally:
            await shielded(restore(), "test")
        done.append("the run went on after its restore")

    before = signal.getsignal(signal.SIGINT)
    with pytest.raises(KeyboardInterrupt):
        probe.run(run())

    assert done == ["restored"]
    assert capfd.readouterr().err.count("restoring, please wait") == 2
    assert signal.getsignal(signal.SIGINT) is before


def test_a_run_nobody_interrupts_returns_its_value(probe: ModuleType) -> None:
    async def run() -> int:
        return 7

    before = signal.getsignal(signal.SIGINT)
    assert probe.run(run()) == 7
    assert signal.getsignal(signal.SIGINT) is before


@pytest.mark.parametrize("back", [True, False])
async def test_the_finished_restore_decides_what_an_interrupt_left(
    probe: ModuleType, back: bool
) -> None:
    settled: list[bool] = []
    with (
        pytest.raises(asyncio.CancelledError),
        probe.interrupted(lambda: back, lambda: settled.append(True)),
    ):
        raise asyncio.CancelledError
    assert settled == ([True] if back else [])


async def test_a_run_that_was_not_interrupted_settles_nothing(
    probe: ModuleType,
) -> None:
    with probe.interrupted(lambda: True, lambda: pytest.fail("settled")):
        pass


# -- a Ctrl+C at a question ---------------------------------------------------


def test_ctrl_c_at_a_question_stops_there(
    probe: ModuleType,
    asking: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    """Not after Enter, under the run's handler, with 'restoring' on a second one."""
    _ctrl_c_at_the_question(monkeypatch)
    answers: list[str] = []

    async def run() -> None:
        answers.append(asking.prompt("Do you permit the test to write? "))

    before = signal.getsignal(signal.SIGINT)
    with pytest.raises(KeyboardInterrupt):
        probe.run(run())

    assert answers == []
    assert "restoring" not in capfd.readouterr().err
    assert signal.getsignal(signal.SIGINT) is before


def test_after_a_question_the_run_keeps_its_own_handler(
    probe: ModuleType, asking: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("builtins.input", lambda _question="": "y")

    async def run() -> bool:
        during = signal.getsignal(signal.SIGINT)
        asking.prompt("Carry on? ")
        after = signal.getsignal(signal.SIGINT)
        return after is during and after is not signal.default_int_handler

    assert probe.run(run()) is True


def test_off_the_main_thread_a_question_is_plain_input(
    asking: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`signal.signal` raises there; the question is asked all the same."""
    monkeypatch.setattr("builtins.input", lambda _question="": "y")
    before = signal.getsignal(signal.SIGINT)
    answers: list[str] = []
    thread = threading.Thread(target=lambda: answers.append(asking.prompt("? ")))
    thread.start()
    thread.join()

    assert answers == ["y"]
    assert signal.getsignal(signal.SIGINT) is before


def test_the_diagnosis_s_questions_stop_at_ctrl_c(
    probe: ModuleType,
    asking: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    """Its `main` then says nothing was written (no snapshot on disk)."""
    asked = _ctrl_c_at_the_question(monkeypatch)

    async def run() -> str:
        return asking._ask("Your name, or an alias", "anonymous")

    with pytest.raises(KeyboardInterrupt):
        probe.run(run())
    assert len(asked) == 1
    assert "restoring" not in capfd.readouterr().err


@pytest.mark.parametrize("question", ["_ask_restart", "_ready"])
def test_the_capability_test_s_questions_cancel_at_ctrl_c(
    probe: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    question: str,
) -> None:
    """Either cancels the run: `_run` returns CANCELLED before the first write."""
    cli = _load("sungrow_capability_test")
    asked = _ctrl_c_at_the_question(monkeypatch)
    ask = {
        "_ask_restart": lambda: cli._ask_restart(None),
        "_ready": lambda: cli._ready(dry_run=False),
    }[question]

    async def run() -> bool | None:
        return ask()

    assert probe.run(run()) in (None, False)
    assert len(asked) == 1
    err = capfd.readouterr().err
    assert "Nothing was written to the inverter" in err
    assert "restoring" not in err


def test_the_managed_wallbox_test_s_question_is_a_no_at_ctrl_c(
    probe: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    cli = _load("sungrow_managed_wallbox_test")
    asked = _ctrl_c_at_the_question(monkeypatch)
    args = cli._parser().parse_args(["192.0.2.1", "--leave"])

    async def run() -> bool:
        return cli._ready(args)

    assert probe.run(run()) is False
    assert len(asked) == 1
    assert "restoring" not in capfd.readouterr().err


def test_the_wallbox_test_cancels_at_ctrl_c_with_nothing_written(
    probe: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    """The whole run: asked, cancelled, no write, no snapshot."""
    cli = _load("sungrow_wallbox_capability_test")
    monkeypatch.setattr(cli, "_workspace", lambda: tmp_path)
    asked = _ctrl_c_at_the_question(monkeypatch)
    box = FakeWallbox()
    args = cli._parser().parse_args(["192.0.2.1", "--leave", "--standalone"])

    try:
        code = probe.run(cli._run(args, box, FakeClock()))
    except KeyboardInterrupt:
        # What the old handler did: the answer went through, the cancel after.
        pytest.fail("the Ctrl+C at the question ended the run after it")
    assert code == cli.CANCELLED
    assert len(asked) == 1
    assert box.writes == []
    assert not list(tmp_path.glob("*snapshot*"))
    err = capfd.readouterr().err
    assert "Cancelled. Nothing was written to the wallbox." in err
    assert "restoring" not in err
