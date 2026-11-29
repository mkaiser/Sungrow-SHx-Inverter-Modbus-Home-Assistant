"""The screenshot script's guards, read from its source.

`scripts/dev/screenshot.py` runs on a Playwright venv of its own, so it is
not imported here: its constants are read from the file.
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "dev" / "screenshot.py"
sys.path.insert(0, str(REPO / "scripts" / "generate"))

from generate_simulator_registers import STRINGS  # noqa: E402

from sungrow_modbus.addresses import field_address  # noqa: E402


def _constant(name: str) -> object:
    for node in ast.parse(SCRIPT.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.AnnAssign | ast.Assign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(getattr(t, "id", None) == name for t in targets):
                return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is not in {SCRIPT.name}")


def test_the_simulator_serial_is_the_one_the_simulator_answers() -> None:
    """The guard before a run that writes knows the simulator by its serial."""
    serial = STRINGS[field_address("serial_number").address]
    assert _constant("SIMULATOR_SERIAL") == serial


def test_the_default_port_is_no_make_targets() -> None:
    """:8123 is `make dev`'s, :8125 `make dev-real`'s, :8124 and :8126 the testbeds'."""
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    port = _constant("PORT")
    assert port not in {8123, 8124, 8125, 8126}
    assert f":{port}" not in makefile
