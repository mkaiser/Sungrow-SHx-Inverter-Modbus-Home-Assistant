"""Ctrl+C from a terminal cannot cut a restore short (`probe.run`).

`asyncio.run` raises `KeyboardInterrupt` inside the loop on the second Ctrl+C,
which no shield absorbs. The scripts' own runner cancels once and afterwards
only says that a restore is going on. Driven here with real signals.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
from pathlib import Path
import signal
import sys
from types import ModuleType

import pytest

from sungrow_modbus.shield import shielded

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


def _ctrl_c() -> None:
    os.kill(os.getpid(), signal.SIGINT)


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
