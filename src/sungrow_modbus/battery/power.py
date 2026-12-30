"""How much power a battery will take, and where that number comes from.

The YAML package asks the user: `sungrow_modbus_battery_max_power`, with a
default of 5000 W and a comment pointing at two Sungrow datasheets. That works
but it puts a safety-relevant number behind a manual step most people skip, so
the integration derives it where it can and asks only where it cannot.

Three sources, in order of how much they can be trusted:

1. **A Sungrow battery's model**, inferred from the capacity it reports. The
   datasheets give a figure per model and the YAML's own comment records them,
   so this is a lookup rather than a guess.
2. **The BMS's own maximum current for the direction**, times the battery
   voltage. This is the battery saying what it will take or give, which beats
   any table — but the voltage it is multiplied by is whatever the pack sits
   at right now. The two directions differ: a cold pack may allow a fifth of
   its discharge current for charging.
3. **The user.** A third-party pack whose BMS says nothing leaves nobody but
   them to read the datasheet.

The values below are the **conservative** column, deliberately. The YAML's
comment says why: "Being conservative here is good for your battery's health.
Sungrow technical trainings recommend using the low end of the voltage range
x the rated current, instead of the nominal voltage." A default that shortens
somebody's battery life is a bad default even if the hardware permits it.
"""

from __future__ import annotations

from itertools import pairwise
from typing import NamedTuple


class BatteryModel(NamedTuple):
    """One Sungrow battery, and what it will take."""

    name: str
    capacity_kwh: float
    conservative_w: int
    """Rated current x the low end of the voltage range."""

    nominal_w: int
    """Rated current x nominal voltage. Higher, and harder on the pack."""


#: SBR, from DS_20240907_SBR064..256_Datasheet_V5_EN.
#: SBH, from DS_20240329_SBH100..400_Datasheet_V4_EN.
#: Both are the datasheets the YAML package's secrets.yaml cites.
MODELS: tuple[BatteryModel, ...] = (
    BatteryModel("SBR064", 6.4, 3240, 3840),
    BatteryModel("SBR096", 9.6, 4860, 5760),
    BatteryModel("SBR128", 12.8, 6480, 7680),
    BatteryModel("SBR160", 16.0, 8100, 9600),
    BatteryModel("SBR192", 19.2, 9720, 11520),
    BatteryModel("SBR224", 22.4, 11340, 13440),
    BatteryModel("SBR256", 25.6, 12960, 15360),
    BatteryModel("SBH100", 10.0, 5940, 7040),
    BatteryModel("SBH150", 15.0, 8910, 10560),
    BatteryModel("SBH200", 20.0, 11880, 14080),
    BatteryModel("SBH250", 25.0, 14850, 17600),
    BatteryModel("SBH300", 30.0, 17820, 21120),
    BatteryModel("SBH350", 35.0, 20790, 24640),
    BatteryModel("SBH400", 40.0, 23760, 28160),
)

#: An SBR064 on an SH-RT: 20 A at its lowest voltage, 108 V, where every other
#: pack and inverter gets 30 A. From the SBR manual Ver22 and the SH-RT manual
#: Ver24; the pack's BMS still says 30 A there, so nothing but this knows.
SBR064_ON_SH_RT_W = 2160

#: The two limit registers' fields, 33047 and 33048.
LIMIT_FIELDS = frozenset({"battery_max_charge_power", "battery_max_discharge_power"})

#: What an SH-RT's battery side takes and gives, in watts (charge, discharge),
#: by the BDC rated power it reports (5628), which is only its AC rating. From
#: the SH5.0-10RT datasheet V17 and the manual Ver24. Only the two limit
#: registers (33047, 33048) may go this high: firmware P023 stored one above
#: 5628, and refused the same value as a forced power (13052).
SH_RT_BATTERY_W: dict[int, tuple[int, int]] = {
    5000: (7500, 6000),
    6000: (9000, 7200),
    8000: (10600, 10600),
    10000: (10600, 10600),
}

#: What the YAML package defaults to, and therefore what a user who never
#: touched it has been running. Not a recommendation — a floor.
FALLBACK_W = 5000

#: How far a reported capacity may sit from a model's rated capacity and still
#: be that model, as a fraction of that model's rating.
#:
#: A pack can read **over** its rating: the SH20T in
#: [issue #772](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/772)
#: reports 40.55 kWh for an SBH400 rated 40.0. It is an SBH400 on two other
#: signals -- its owner names it, and register 33047 reads 23760 W, this
#: table's `conservative_w` for that model to the watt. Unnamed, it would fall
#: through to its BMS, which reported a maximum charge current of 0 on a full
#: battery, and be offered `FALLBACK_W`, a fifth of what its datasheet allows.
#:
#: A fraction rather than a flat window, because the error a pack reports
#: scales with its size: 0.55 kWh on 40 is 1.4 %, the same 0.55 on an SBR064
#: would be 8.6 %. A flat window wide enough for the SBH400 would reach past
#: the gap between the two closest models, SBR096 at 9.6 and SBH100 at 10.0,
#: 0.4 apart; 2 % keeps those separable (+-0.19 and +-0.20) and admits it.
CAPACITY_TOLERANCE_FRACTION = 0.02


def family_of(firmware: object) -> str | None:
    """Return the family a battery's firmware string names, SBR or SBH, or None.

    Register 13280 reads `SBRBCU-S_22011.01.30` or `SBHBCU-S_22011.04.09`, on
    a cable and through a dongle alike, in every diagnosis whose battery's
    family is known and which read the register.
    """
    text = str(firmware or "")
    return next((name for name in ("SBR", "SBH") if text.startswith(name)), None)


def model_for_capacity(
    capacity_kwh: float | None, family: str | None = None
) -> BatteryModel | None:
    """Return the Sungrow battery whose rated capacity this matches.

    Only meaningful once the pack is known to be a Sungrow: a third-party
    battery of the same size is not an SBR, and would be given an SBR's power
    limit by a match here.

    **Exactly one model, or none.** A capacity inside the tolerance of two
    models -- 25.3 kWh, between SBH250 at 25.0 and SBR256 at 25.6 -- names
    neither rather than whichever is a hair closer: the caller falls back to
    what the BMS reports, which is a measurement rather than a coin toss.
    `family` (`family_of`) decides that pair: 25.34 kWh on an SBH is an SBH250.
    """
    if capacity_kwh is None:
        return None
    within = [
        model
        for model in MODELS
        if (family is None or model.name.startswith(family))
        and abs(model.capacity_kwh - capacity_kwh)
        <= model.capacity_kwh * CAPACITY_TOLERANCE_FRACTION
    ]
    return within[0] if len(within) == 1 else None


#: How many stacks of one family go in parallel: four, by the SBR manual Ver22
#: (through a combiner box) and the SBH manual Ver15 (equal V11 racks).
MAX_PARALLEL_STACKS = 4


def _per_kwh(family: str, watts: str) -> float:
    """Return a family's datasheet watts per kWh, the same for every model.

    Each stack in a family is rated the same current at a voltage set by its
    module count, so its power grows with its capacity: 506.25 W per kWh for
    every SBR row of `MODELS` conservatively, 594 for every SBH.
    """
    rates = {
        round(int(getattr(model, watts)) / model.capacity_kwh, 6)
        for model in MODELS
        if model.name.startswith(family)
    }
    (rate,) = rates
    return rate


def _module_kwh(family: str) -> float:
    """Return one module's capacity, the step between a family's models."""
    sizes = sorted(m.capacity_kwh for m in MODELS if m.name.startswith(family))
    return round(min(b - a for a, b in pairwise(sizes)), 3)


def stacks_for_capacity(
    capacity_kwh: float | None, family: str | None
) -> BatteryModel | None:
    """Return several stacks of one family in parallel, as one battery.

    5639 reports the stacks' summed capacity: two SBR192 read 38.4 kWh, which
    no single model matches (#839). Each stack is rated its own current, and
    the inverter takes their sum up to its own limit, which it enforces
    itself, so the pack side's limit is the family's watts per kWh times the
    sum, however it splits: 38.4 kWh is 19440 W as 2 x SBR192 or 3 x SBR128.

    Only with the family's word (13280): a summed capacity says nothing about
    which family, and an SBR sum can land on an SBH's capacity. Only above
    the family's largest model, up to `MAX_PARALLEL_STACKS` of them, and on a
    whole number of modules within `CAPACITY_TOLERANCE_FRACTION`.
    """
    if capacity_kwh is None or family not in ("SBR", "SBH"):
        return None
    largest = max(m.capacity_kwh for m in MODELS if m.name.startswith(family))
    module = _module_kwh(family)
    rated = round(round(capacity_kwh / module) * module, 3)
    if not largest < rated <= MAX_PARALLEL_STACKS * largest:
        return None
    if abs(rated - capacity_kwh) > rated * CAPACITY_TOLERANCE_FRACTION:
        return None
    return BatteryModel(
        f"{family} (parallel stacks)",
        rated,
        round(rated * _per_kwh(family, "conservative_w")),
        round(rated * _per_kwh(family, "nominal_w")),
    )


def rated_for_capacity(
    capacity_kwh: float | None, family: str | None = None
) -> BatteryModel | None:
    """Return the one model this capacity names, or parallel stacks of a family.

    What the power limit, `SUNGROW_BATTERY` and the options page go by; a
    pack's own name (`model_for_capacity`) is one model or none.
    """
    return model_for_capacity(capacity_kwh, family) or stacks_for_capacity(
        capacity_kwh, family
    )


#: What a BMS's figure is rounded down to: the battery power numbers' step.
BMS_STEP_W = 100


def power_from_bms(max_current_a: float | None, voltage_v: float | None) -> int | None:
    """Return what the BMS says it will take or give, in watts.

    The battery's own answer, which beats any table — with the caveat that the
    voltage is wherever the pack happens to be sitting. At a high state of
    charge that reads higher than the datasheet figure, which is why this is a
    suggestion to confirm rather than a value to apply.

    Rounded down to `BMS_STEP_W`: the voltage moves by tenths with most
    readings, and a maximum that moves with it is a change of the number
    entities' capabilities each time, which Home Assistant reports as a bug
    past 100 an hour. Down, so never above what the BMS allows; a figure
    under one step stays exact rather than becoming no limit at all.
    """
    if not max_current_a or not voltage_v:
        return None
    watts = int(max_current_a * voltage_v)
    return watts - watts % BMS_STEP_W or watts


def ceiling(
    *,
    configured_w: float | None = None,
    sungrow_capacity_kwh: float | None = None,
    sungrow_family: str | None = None,
    bms_max_charging_current_a: float | None = None,
    bms_max_discharging_current_a: float | None = None,
    battery_voltage_v: float | None = None,
    bdc_rated_power_w: float | None = None,
    discharging: bool = False,
    on_sh_rt: bool = False,
    limit_register: bool = False,
) -> int | None:
    """Return the most power this battery should be asked for, in watts.

    Two ceilings, and both are real. V1.1.11 says the charge and discharge
    range is "from 0 to BDC rated power (register 5628)", which is the
    *inverter's* converter; the pack has its own limit, which the inverter does
    not know. The lower of the two is the only one that is true.

    The pack's own limit comes from the best source available, in this order:
    what the owner told us, which always wins because they may know something
    the hardware does not; the datasheet figure for a Sungrow pack of the
    capacity it reports, or for parallel stacks of that summed capacity; and
    what the BMS says it will take right now. The last is the weakest, because
    it is current times whatever voltage the pack happens to be sitting at,
    which reads high on a full battery.

    `discharging` asks for that direction's BMS current. Measured at Mike
    Grant's SBH200 at 6 C: 7 A of charge against 39 A of discharge, and
    10687 W discharged where the charge current gave 2023 W. A BMS that states
    no discharge current is bounded by its charge current.

    `on_sh_rt` says the inverter is an SH-RT, which allows an SBR064 less
    (`SBR064_ON_SH_RT_W`). `limit_register` says the bound is for one of the two
    power limits, not the forced power: on an SH-RT they go to the datasheet's
    battery power (`SH_RT_BATTERY_W`), where the pack's own limit is known.

    Lifted out of the number entity so the entity and the capability test cannot
    disagree about what a battery will take -- a disagreement that would show
    up as the test writing a value the entity would have refused.
    """
    pack: int | None = None
    if configured_w:
        pack = int(configured_w)
    elif (
        model := rated_for_capacity(sungrow_capacity_kwh, sungrow_family)
    ) is not None:
        pack = model.conservative_w
        if on_sh_rt and model.name == "SBR064":
            pack = SBR064_ON_SH_RT_W
    else:
        current = bms_max_charging_current_a
        if discharging and bms_max_discharging_current_a:
            current = bms_max_discharging_current_a
        pack = power_from_bms(current, battery_voltage_v)

    rating = bdc_rated_power_w
    if limit_register and on_sh_rt and pack and rating:
        charge, discharge = SH_RT_BATTERY_W.get(int(rating), (rating, rating))
        rating = discharge if discharging else charge

    limits = [int(limit) for limit in (pack, rating) if limit is not None and limit > 0]
    return min(limits) if limits else None
