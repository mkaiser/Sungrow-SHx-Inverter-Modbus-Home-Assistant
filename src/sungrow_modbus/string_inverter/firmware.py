"""What an SG's evidence is kept for, and where a watched write grants a control.

An SG reports no inverter firmware string, only its ARM and DSP, and those do
not tell models apart: an SG10RT and an SG15RT read the same two, and an
SG15RT-P2 with the same ARM refuses the registers. So the type code is part
of the key, and a finding on one key says nothing about another.
"""

from __future__ import annotations

from typing import Any

#: Where the power limitation (holding 5007 / 5008) was watched limiting the
#: output: the SG's `CONFIRMED_ON_FIRMWARE` (`hybrid_inverter.capabilities`),
#: with the same rules. Matched exactly, and every entry names its diagnosis.
#:
#: nicklas-la's SG15RT through a WiNet-S, 2026-12-04: 627 W before, 295 W under
#: a limit of 2.1 % (315 W), the output back once the limit was put back; the
#: setting read back as written on ten runs.
#:   sg15rt-3p-nicklas-la-anon-40465845536-6.json
POWER_LIMITATION_CONFIRMED: frozenset[str] = frozenset(
    {"0x2435/LCD_BERYL-S_V11_V01_A/MDSP_BERYL-S_V11_V01_A"}
)


def firmware_key(device: Any) -> str:
    """Return what an SG's evidence is kept for: type code, ARM and DSP."""
    identity = device.identity
    code = device.device_type_code
    return "/".join(
        (
            f"{code:#06x}" if code is not None else "unknown",
            str(getattr(identity, "arm_software", None) or "").strip(),
            str(getattr(identity, "dsp_software", None) or "").strip(),
        )
    )
