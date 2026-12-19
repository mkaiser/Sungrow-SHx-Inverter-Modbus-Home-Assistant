"""Where a diagnosis puts its files, and the line that repeats it."""

from __future__ import annotations

import argparse
from pathlib import Path
import shlex

import probe


def _workspace() -> tuple[Path, Path]:
    """Return where the document and the transcript go: `device-diagnosis/`.

    Anchored on the script, not the working directory, so the launcher, `make
    scan` and a plain `python` from anywhere all land in the same place --
    the folder above the launcher a person double-clicked, under visible
    names, with the summary saying which file is which. Inside a checkout
    `.gitignore` covers both names, which matters because the transcript
    carries the real serial.
    """
    return probe.HERE, probe.HERE


#: The flags that answer a question, in the order the questions come. Each is
#: written even when its value is empty -- `--comment ''` -- because an absent
#: flag means "ask", and the point of the line is that nothing is asked.
REPLAY_FLAGS: tuple[tuple[str, str], ...] = (
    ("--unit", "unit"),
    ("--pollers", "pollers"),
    ("--transport", "transport"),
    ("--proxy", "proxy"),
    ("--other-inverter", "other_inverter"),
    ("--other-inverter-detail", "other_inverter_detail"),
    ("--address", "address"),
    ("--reporter", "reporter"),
    ("--comment", "comment"),
    ("--battery", "battery"),
    ("--capability-test", "capability_test"),
)


#: What a person runs, whichever module of the diagnosis is asked.
SCRIPT_FILE = "sungrow_diagnosis.py"


def _script_name() -> str:
    """Return the diagnosis script the way the person running it would type it.

    The repository path inside a checkout, the bare name in a downloaded copy
    of the folder, where there is no `scripts/` above it. The launchers pass
    every argument through, so `diagnosis.sh` takes the same line.
    """
    here = Path(__file__).resolve().with_name(SCRIPT_FILE)
    if here.parent.name == "python":
        return f"python/{here.name}"
    return here.name


def replay_command(answers: argparse.Namespace, host: str = "<host>") -> str:
    """Return the diagnosis command that repeats a run without asking anything.

    **The host is a placeholder** unless the caller hands the real one, which
    only the screen does: the document is built around not carrying the
    address. Values are shell-quoted, so a comment with an apostrophe pastes
    back intact. `--port`, `--timeout` and `--passes` appear only where they
    differ from the defaults, since they shape the reading but answer nothing.
    """
    # The placeholder bare, as every published line has it; a real host quoted.
    parts = [_script_name(), host if host == "<host>" else shlex.quote(host)]
    for flag, attribute, default in (
        ("--port", "port", 502),
        ("--timeout", "timeout", 10.0),
        ("--passes", "passes", 8),
    ):
        value = getattr(answers, attribute, default)
        if value != default:
            parts += [flag, f"{value:g}" if isinstance(value, float) else str(value)]
    address_tail = getattr(answers, "address_tail", None)
    if address_tail:
        parts += ["--address-tail", shlex.quote(str(address_tail))]
    for flag, attribute in REPLAY_FLAGS:
        value = getattr(answers, attribute, None)
        if value is None:
            continue
        if attribute == "other_inverter_detail" and not value:
            continue
        parts += [flag, shlex.quote(str(value))]
    return " ".join(parts)


def _echo_replay(echo, line: str) -> None:
    """Print the replay line, and how to hand it to the launcher."""
    _script, _, rest = line.partition(" ")
    echo("  To repeat this diagnosis without the questions:")
    echo(f"    {line}")
    echo("  or through the launcher, with the same arguments:")
    echo(f"    ./diagnosis.sh {rest}")
