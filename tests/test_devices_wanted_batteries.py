"""The wanted list's third-party count comes from what owners said.

No register names a battery's make, so the filename never says
`battery-thirdparty` and the count reads the owner's answer instead
(`generate_devices_wanted.third_party_said`), the way owners write it.
"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "generate"))

from generate_devices_wanted import third_party_said


@pytest.mark.parametrize(
    "said",
    [
        "Pylontech Force H1, 14.4kWh",
        "BYD HVM 11kWh",
        "BYD Battery-Box Premium HVS 10.2",
    ],
)
def test_a_pack_of_another_make_counts(said: str) -> None:
    assert third_party_said(said)


@pytest.mark.parametrize(
    "said",
    [
        "",
        "none",
        "none at this inverter (connected to the master)",
        "SBR160",
        "SBR 096",
        "SB096",
        "SHB100 v11",
        "SBH400-V11",
        "2 x Sungrow SBR224",
        "SBH25- Sungrow",
    ],
)
def test_a_sungrow_pack_or_no_answer_does_not(said: str) -> None:
    assert not third_party_said(said)
