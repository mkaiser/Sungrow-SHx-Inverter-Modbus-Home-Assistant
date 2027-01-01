"""What is known of a Sungrow microinverter's registers: how to recognise one.

The S450S, S800S, S1000S and S1600S answer Modbus TCP on port 502 at unit 1,
off by default, and offline at night (Sungrow's manual Ver15-202511). Sungrow
publishes no register list for them. So this declares only what recognising
one takes, and the diagnosis reads the rest raw (`BANDS`):

* input 2516, three words: the model as text. Only a model in `MODELS`
  makes a microinverter, so nothing else is taken for one.
* input 5378, six words: the serial, the entry's unique id. Never published:
  `document` masks it and keeps a stand-in.
* input 2582, ten words: a firmware text, as on a hybrid. Declared so the text
  guard leaves it in the document.

2516 and 5378 are from an owner's list found by scanning, and two S1600S
diagnoses read the model at 2516 and a firmware text at 2582
(`.wiki/wiki/entities/device-s1600s.md`). The power-limit step watches input
5506 and 5509 and holding 31204 and 31206, from the owner's overview
(`MicroInverterPowerLimit`, `MicroInverterPowerLimitSetting`); nothing else
of it is used.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from modbus_connection.model import Component, integer

from ..addresses import reg
from ..model import string

#: Where a microinverter answers.
UNIT = 1

#: The models Sungrow's datasheet V10 names, as their text at input 2516 is
#: expected to read: one MPP input on the S450S, two on the S800S and S1000S,
#: four on the S1600S.
MODELS: tuple[str, ...] = ("S450S", "S800S", "S1000S", "S1600S")

#: The model text: protocol address and words.
MODEL_ADDRESS, MODEL_COUNT = reg(2516), 3

#: The serial: protocol address and words.
SERIAL_ADDRESS, SERIAL_COUNT = reg(5378), 6


class MicroInverterIdentity(Component):
    """What it is, as text. The serial is read apart and never declared here."""

    register_space = "input"

    model = string(MODEL_ADDRESS, MODEL_COUNT)
    """S450S, S800S, S1000S or S1600S."""

    firmware = string(reg(2582), 10)
    """A firmware text, at the hybrid's address: `PEARL-S_03001.02.04` on two S1600S."""


class MicroInverterPowerLimit(Component):
    """The power limitation's readback, input 5506 to 5509, by the owner's overview.

    Not in `COMPONENTS`: nothing polls it and no entity shows it until the
    power-limit step (`interactive_diagnosis.py`) has read it against a limit
    the owner set in the app. Both diagnoses so far read 0 and 800. The
    settings themselves are holding 31204 and 31206, by the same overview.
    """

    register_space = "input"

    power_limit_status_raw = integer(reg(5506), signed=False, nan=65535)
    """The power limitation's state: 0 off and 2 on, by the owner's overview."""

    power_limit_raw = integer(reg(5509), signed=False, nan=65535)
    """The power limit in W: 800 against the app's 800 W, by the owner's overview."""


class MicroInverterPowerLimitSetting(Component):
    """The power limitation's settings, holding 31204 and 31206, by an owner.

    Where a write would go: 31204 followed the app's switch both ways, 31206
    held 8000 beside an 800 W limit. Only read, by the power-limit step, until
    that step has watched them follow a limit the owner set in the app; nothing
    writes them.
    """

    register_space = "holding"

    power_limitation_raw = integer(reg(31204), signed=False, nan=65535)
    """The switch: 0xAA on, 0x55 off, by the owner's overview."""

    power_limit_setting_raw = integer(reg(31206), signed=False, nan=65535)
    """The limit, in 0.1 W by one value (8000 at 800 W) in the owner's overview."""


#: The components, by the name a document groups them under.
COMPONENTS: dict[str, type[Component]] = {"identity": MicroInverterIdentity}

#: Which source each published field rests on.
CONFIDENCE: dict[str, str] = {
    "model": "an owner's scan, read on two S1600S",
    "firmware": "the hybrid's address, read on two S1600S",
}


def model_of(text: str) -> str | None:
    """Return the model a text at input 2516 names, or None if it is no micro's.

    Exact, after the NUL padding and spaces: a hybrid's or an SG's text there
    is something else, and a guess would hand somebody a diagnosis-only entry
    for an inverter the integration can read.
    """
    word = text.replace("\x00", " ").strip().upper()
    return word if word in MODELS else None
