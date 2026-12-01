"""Finding an SBR pack, on whichever unit it answers.

Which unit is not a setting: it moves with the transport, so the pack is
found by what answers where, never by configuration.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from ..addresses import field_address, read

#: Where an SBR's own registers answer, and why there are two.
#:
#: Measured 2026-09-08 on two houses. Over the inverter's own LAN port the
#: pack is at unit **200**; through a WiNet-S it is at unit **2** and unit 200
#: times out. So neither is a safe default and both are tried, in the order
#: that puts the unambiguous one first: **200 is only ever a battery**, while
#: unit 2 is also where a slave inverter lives.
PACK_UNITS: tuple[int, ...] = (200, 2)

#: The register that tells a slave inverter from a battery at unit 2. An
#: inverter answers its device type code; a battery does not. Without this
#: check, a master/slave installation read through a dongle would have its
#: slave filed as a battery -- not a hypothetical shape: `device-diagnosis/`
#: holds one.
INVERTER_TYPE = field_address("device_type_code")

#: The pack's voltage, which is what a pack is recognised by: every SBR has
#: one, and no SBR reads 0 V.
PACK_VOLTAGE = field_address("voltage", "battery")


#: What a pack's voltage register may not read for the pack to be believed.
#: 0xFFFF is the specification's "no reading". **Zero matters just as much**:
#: a WiNet-S answers 0 for measuring points it does not forward -- the same
#: behaviour `capabilities.ZERO_MEANS_ABSENT` guards against -- and a Modbus
#: proxy can do likewise, so "something answered" is not "a battery is
#: there". No SBR sits at 0 V.
IMPLAUSIBLE = (0, 0xFFFF)


#: What one read returned: the words, or the exception that ended it.
Answer = list[int] | BaseException


@dataclass(frozen=True)
class PackSearch:
    """Where the pack was found, and what every unit asked said.

    `voltage` holds each pack unit's answer to `PACK_VOLTAGE`, and
    `device_type` unit 2's to `INVERTER_TYPE` when it was asked. A unit not
    in `voltage` was never asked: the search stops at the first pack. The
    answers are kept because a refusal and a silence are different evidence
    (`diagnosis.pack_probe_states` publishes them), and `unit` alone cannot
    tell them apart.
    """

    unit: int | None
    voltage: dict[int, Answer] = field(default_factory=dict)
    device_type: dict[int, Answer] = field(default_factory=dict)


def plausible(answer: Answer | None) -> bool:
    """Whether a read answered with a value that is not `IMPLAUSIBLE`."""
    if not isinstance(answer, list) or not answer:
        return False
    return int(answer[0]) not in IMPLAUSIBLE


async def search_units(
    unit_for: Callable[[int], Any], units: tuple[int, ...] = PACK_UNITS
) -> PackSearch:
    """Find the unit an SBR answers on, keeping what every unit asked said.

    `unit_for` is called with a unit id and returns something with
    `read_input_registers`, which is how this stays testable without a device
    and without Home Assistant.

    The pack is identified by *what answers where*, never by configuration: a
    contributor does not know their battery's unit id, and the answer moves
    with the transport rather than with the hardware.

    An answer is not enough -- it has to be a plausible one. Any successful
    read is satisfied by a device answering zeros, and that is precisely what
    sits between us and a battery in most installations.
    """
    from modbus_connection import ModbusError

    async def answer(unit: int, address: Any) -> Answer:
        try:
            return list(await read(unit_for(unit), address))
        except (ModbusError, TimeoutError, OSError) as error:
            return error

    voltage: dict[int, Answer] = {}
    device_type: dict[int, Answer] = {}
    for unit in units:
        voltage[unit] = await answer(unit, PACK_VOLTAGE)
        if not plausible(voltage[unit]):
            continue
        if unit == 200:
            # Only a battery answers here, so nothing further to ask.
            return PackSearch(unit, voltage, device_type)
        device_type[unit] = await answer(unit, INVERTER_TYPE)
        if not plausible(device_type[unit]):
            # No device type code, or one answered with nothing: a battery
            # rather than an inverter. A slave inverter names itself here,
            # and every model code in `const.DEVICE_TYPES` is non-zero.
            return PackSearch(unit, voltage, device_type)
        # A device type code, so this is an inverter -- a master/slave site
        # read through a dongle, which is a real shape and not a battery.
        return PackSearch(None, voltage, device_type)
    return PackSearch(None, voltage, device_type)


async def probe_units(
    unit_for: Callable[[int], Any], units: tuple[int, ...] = PACK_UNITS
) -> int | None:
    """Return the unit an SBR answers on, or None: `search_units`'s unit alone."""
    return (await search_units(unit_for, units)).unit
