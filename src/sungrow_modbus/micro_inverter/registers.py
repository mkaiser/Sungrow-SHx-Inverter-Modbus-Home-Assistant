"""A Sungrow microinverter's registers: how to recognise one, and its readings.

The S450S, S800S, S1000S and S1600S answer Modbus TCP on port 502 at unit 1,
off by default, and offline at night (Sungrow's manual Ver15-202511). Sungrow
publishes no register list for them. **The map is PVSonnenfreund's**, an owner
who read two S1600S against the app and iSolarCloud and gave leave to use it
(`.wiki/raw/s1600s-register-overview-pvsonnenfreund-2026-12-30.md`); five
diagnoses of those two units fit it (`device-diagnosis/results/micro_inverter/`).
`CONFIDENCE` says what each field rests on.

**Recognising one** takes input 2516 (the model as text; only one in `MODELS`
makes a microinverter) and input 5378, the serial, the entry's unique id. It is
never published: `document` masks it and keeps a stand-in.

**A 32-bit value is low word first**, as on every Sungrow, and unproven here:
each high word has read 0 so far.

**Left out**, because nothing proves them: the reactive power at 5234, never
seen other than 0; 5246, always 2, in the app an insulation resistance in kOhm
that no working unit has; 5656, a mask of the inputs. None of the holding
registers is polled: what 31204 and 31206 set, input 5506 and 5509 read back,
and the power-limit step (`interactive_diagnosis.py`) is what reads them.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from modbus_connection.model import Component, gauge, integer, uint32

from ..addresses import reg
from ..model import energy_counter, meaning, string

#: Where a microinverter answers.
UNIT = 1

#: The models Sungrow's datasheet V10 names, as their text at input 2516 is
#: expected to read: one MPP input on the S450S, two on the S800S and S1000S,
#: four on the S1600S.
MODELS: tuple[str, ...] = ("S450S", "S800S", "S1000S", "S1600S")

#: How many PV inputs each model has, each with an MPP tracker of its own.
MPPT_COUNTS: dict[str, int] = {"S450S": 1, "S800S": 2, "S1000S": 2, "S1600S": 4}

#: Register 5221, by the owner's switching tests and iSolarCloud.
OPERATING_STATE: dict[int, str] = {
    0x0000: "Running",
    0x8200: "Running, power limited",
    0x1300: "Stopped",
    0x1400: "Standby",
    0x1600: "Starting",
}

#: Register 5506. 32, 256 and 8192 were seen too; 32 is probably the ramp
#: after a start, and none of the three is shown as a state.
POWER_LIMITATION: dict[int, str] = {0: "off", 2: "on"}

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


class MicroInverterRating(Component):
    """What it is rated for."""

    register_space = "input"

    rated_active_power = gauge(reg(5623), 0.01, signed=False, nan=0xFFFF, unit="kW")
    """160 on an S1600S."""


class MicroInverterOutput(Component):
    """What it feeds in, and how it is doing."""

    register_space = "input"

    operating_state_raw = integer(reg(5221), signed=False, nan=0xFFFF)

    active_power = uint32(reg(5232), word_order="little", nan=0xFFFFFFFF, unit="W")
    """Feed-in only: 0 while the unit draws from the grid."""

    total_dc_power = uint32(reg(5236), word_order="little", nan=0xFFFFFFFF, unit="W")
    """The trackers' powers summed."""

    apparent_power = uint32(reg(5238), word_order="little", nan=0xFFFFFFFF, unit="VA")

    power_factor = gauge(reg(5241), 0.001)
    """Signed, negative while it draws from the grid. No unavailable value is known."""

    grid_frequency = gauge(reg(5242), 0.01, signed=False, nan=0xFFFF, unit="Hz")

    device_temperature = gauge(reg(5245), 0.1, unit="°C")
    """0xFFFF is -0.1 °C here, so nothing stands for "unavailable"."""

    grid_voltage = gauge(reg(5247), 0.1, signed=False, nan=0xFFFF, unit="V")
    grid_current = gauge(reg(5250), 0.1, signed=False, nan=0xFFFF, unit="A")

    @property
    def operating_state(self) -> str | None:
        """What 5221 means, or None for a code nobody has seen."""
        return meaning(OPERATING_STATE, self.operating_state_raw)


class MicroInverterInputs(Component):
    """Voltage and current of each PV input. One unused reads 30.0 V and 0 A."""

    register_space = "input"

    mppt1_voltage = gauge(reg(5333), 0.1, signed=False, nan=0xFFFF, unit="V")
    mppt1_current = gauge(reg(5334), 0.1, signed=False, nan=0xFFFF, unit="A")
    mppt2_voltage = gauge(reg(5335), 0.1, signed=False, nan=0xFFFF, unit="V")
    mppt2_current = gauge(reg(5336), 0.1, signed=False, nan=0xFFFF, unit="A")
    mppt3_voltage = gauge(reg(5337), 0.1, signed=False, nan=0xFFFF, unit="V")
    mppt3_current = gauge(reg(5338), 0.1, signed=False, nan=0xFFFF, unit="A")
    mppt4_voltage = gauge(reg(5339), 0.1, signed=False, nan=0xFFFF, unit="V")
    mppt4_current = gauge(reg(5340), 0.1, signed=False, nan=0xFFFF, unit="A")


class MicroInverterInputPower(Component):
    """DC power of each PV input; the sum matches 5236."""

    register_space = "input"

    mppt1_power = uint32(reg(5644), word_order="little", nan=0xFFFFFFFF, unit="W")
    mppt2_power = uint32(reg(5646), word_order="little", nan=0xFFFFFFFF, unit="W")
    mppt3_power = uint32(reg(5648), word_order="little", nan=0xFFFFFFFF, unit="W")
    mppt4_power = uint32(reg(5650), word_order="little", nan=0xFFFFFFFF, unit="W")


class MicroInverterYield(Component):
    """What it has fed in since it was installed. No daily counter was found."""

    register_space = "input"

    total_yield = energy_counter(reg(5228), scale=0.1, nan=0xFFFFFFFF)


class MicroInverterInputYield(Component):
    """What each PV input has yielded, on the DC side.

    So their sum is above `total_yield`: +1.09 kWh beside +1.0 kWh between two
    diagnoses a day apart.
    """

    register_space = "input"

    mppt1_yield = energy_counter(reg(6008), scale=0.01, nan=0xFFFFFFFF)
    mppt2_yield = energy_counter(reg(6010), scale=0.01, nan=0xFFFFFFFF)
    mppt3_yield = energy_counter(reg(6012), scale=0.01, nan=0xFFFFFFFF)
    mppt4_yield = energy_counter(reg(6014), scale=0.01, nan=0xFFFFFFFF)


class MicroInverterPowerLimit(Component):
    """The power limitation's readback, input 5506 to 5509.

    Settled by three diagnoses with the limit changed in the app between them
    (#841): 5509 read 800 and 600 beside limits of 800 W and 600 W.
    """

    register_space = "input"

    power_limit_status_raw = integer(reg(5506), signed=False, nan=65535)
    """The power limitation's state: see `POWER_LIMITATION`."""

    power_limit_raw = integer(reg(5509), signed=False, nan=65535)
    """The power limit in W."""

    @property
    def power_limitation(self) -> str | None:
        """Whether the limitation is on, or None for a code not settled."""
        return meaning(POWER_LIMITATION, self.power_limit_status_raw)

    @property
    def power_limit(self) -> float | None:
        """The limit in W, as set; it applies while the limitation is on."""
        return self.power_limit_raw


class MicroInverterPowerLimitSetting(Component):
    """The power limitation's settings, holding 31204 and 31206, by an owner.

    Where a write would go: 31204 followed the app's switch both ways, 31206
    follows the limit in 0.1 W. Only read, by the power-limit step; nobody has
    written either over Modbus, and nothing here does.
    """

    register_space = "holding"

    power_limitation_raw = integer(reg(31204), signed=False, nan=65535)
    """The switch: 0xAA on, 0x55 off, by the owner's overview."""

    power_limit_setting_raw = integer(reg(31206), signed=False, nan=65535)
    """The limit, in 0.1 W: 8000 at 800 W, 6000 at 600 W (#841)."""


#: The components, by the name a document groups them under.
COMPONENTS: dict[str, type[Component]] = {
    "identity": MicroInverterIdentity,
    "rating": MicroInverterRating,
    "output": MicroInverterOutput,
    "inputs": MicroInverterInputs,
    "input_power": MicroInverterInputPower,
    "total": MicroInverterYield,
    "input_yield": MicroInverterInputYield,
    "power_limit": MicroInverterPowerLimit,
}

#: What the codes of a document's readings mean.
CODES: dict[str, dict[int, str]] = {
    "operating_state": OPERATING_STATE,
    "power_limit_status": POWER_LIMITATION,
}

_OWNER = "PVSonnenfreund's overview, checked against the app; read on two S1600S"
_LIMIT = "PVSonnenfreund's overview, and three diagnoses around a change in the app"

#: Which source each published field rests on. Keyed by the name a document
#: shows, a `_raw` code without its suffix.
CONFIDENCE: dict[str, str] = {
    **{
        name.removesuffix("_raw"): _LIMIT
        if component is MicroInverterPowerLimit
        else _OWNER
        for component in COMPONENTS.values()
        for name in component.declared_fields
    },
    "model": "an owner's scan, read on two S1600S",
    "firmware": "the hybrid's address, read on two S1600S",
    **{
        f"mppt{number}_yield": "PVSonnenfreund's overview, where it is assumed; "
        "two diagnoses a day apart fit the total yield"
        for number in range(1, 5)
    },
}


def model_of(text: str) -> str | None:
    """Return the model a text at input 2516 names, or None if it is no micro's.

    Exact, after the NUL padding and spaces: a hybrid's or an SG's text there
    is something else, and a guess would read somebody's inverter by a
    microinverter's map.
    """
    word = text.replace("\x00", " ").strip().upper()
    return word if word in MODELS else None
