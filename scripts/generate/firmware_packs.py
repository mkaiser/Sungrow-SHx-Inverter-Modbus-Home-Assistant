"""The firmware page's table of the battery packs, columned by BCU firmware."""

from __future__ import annotations

from dataclasses import dataclass
import re

from firmware_cells import NO, NOT_FITTED, UNTESTED, YES, cell_of, ranges
from firmware_readings import REFUSALS, Column, behind_logger, printable
from generate_compatibility import _reports
import review_names
from schema_releases import releases_of

from sungrow_modbus.addresses import device_components, fields_of
from sungrow_modbus.battery.device import PUBLISHED_NAMES
from sungrow_modbus.battery.power import family_of, model_for_capacity

#: A per-module field, and the slot it reports.
MODULE_FIELD = re.compile(r"_module_(\d+)$")


@dataclass(frozen=True)
class PackReading:
    """One diagnosis's reading of a battery pack, on the pack's own unit."""

    label: str
    model: str
    platform: str
    firmware: str
    dongle: bool
    values: dict[str, object]
    #: Published component name to the exception it failed with, None where
    #: the diagnosis recorded no type.
    silent: dict[str, str | None]
    logger: bool = False
    #: The oldest and newest integration release it can have come from
    #: (`schema_releases.releases_of`).
    integration: tuple[str, str | None] = ("", "")


def _pack_model(capacity: object, firmware: str) -> str:
    """Return the pack's model from the inverter's capacity register.

    In the family the battery's firmware names (`family_of`), so a sum of two
    SBRs is not named an SBH.
    """
    if not isinstance(capacity, int | float):
        return "unknown"
    model = model_for_capacity(float(capacity), family_of(firmware))
    return model.name if model else f"{capacity:g} kWh, no single model"


def silent_components(readings: dict) -> dict[str, str | None]:
    """Return {component: exception name or None} for what did not answer."""
    silent: dict[str, str | None] = {}
    for entry in readings.get("components_that_did_not_answer") or []:
        name, _, rest = str(entry).partition(" (")
        silent[name] = rest.rstrip(")") or None
    return silent


def pack_readings() -> tuple[list[PackReading], list[str]]:
    """Return the pack readings that can be placed, and the labels of the rest.

    The firmware is the BCU string the inverter reports at 13280. A diagnosis that
    names a pack firmware but read no pack is left out, and one with neither
    is a house without a Sungrow pack.
    """
    readings: list[PackReading] = []
    skipped: list[str] = []
    for label, document in _reports():
        pack = document.get("battery_pack") or {}
        firmware = str((document.get("firmware") or {}).get("battery") or "")
        if not pack and not firmware:
            continue
        platform, _, version = firmware.partition("_")
        version = printable(version)
        unit = pack.get("unit")
        if not pack or not version or unit not in (2, 200):
            skipped.append(label)
            continue
        block = pack.get("readings") or {}
        capacity = ((document.get("readings") or {}).get("values") or {}).get(
            "battery_capacity_high_precision"
        )
        readings.append(
            PackReading(
                label=label,
                model=_pack_model(capacity, firmware),
                platform=platform,
                firmware=version,
                dongle=unit == 2,
                logger=unit == 2 and behind_logger(document),
                values=block.get("values") or {},
                silent=silent_components(block),
                integration=releases_of(document),
            )
        )
    return readings, skipped


def pack_answer(reading: PackReading, description: object) -> str:
    """Return what one diagnosis says about one pack entity."""
    field = str(getattr(description, "field", ""))
    component = PUBLISHED_NAMES[str(getattr(description, "component", ""))]
    if component in reading.silent:
        return NO if reading.silent[component] in REFUSALS else UNTESTED
    if field not in reading.values:
        return UNTESTED
    slot = MODULE_FIELD.search(field)
    if slot and reading.values.get(f"cell_type_module_{slot.group(1)}") == 0:
        # An empty slot reads 0 V; the cell type names the fitted ones.
        return NOT_FITTED
    if reading.values[field] is None:
        return NO
    return YES


def registers_by_pack_row() -> dict[str, str]:
    """Return {row label: registers} for every pack entity, all input registers."""
    declared = {
        name: found.field
        for name, found in fields_of(device_components()["battery"]).items()
    }
    names = review_names._names()
    found = {}
    for device, domain, description in review_names._descriptions():
        if device is not review_names.BATTERY:
            continue
        key = str(getattr(description, "translation_key", None) or description.key)  # type: ignore[attr-defined]
        field = declared.get(str(getattr(description, "field", "")))
        found[names.get((domain, key), key)] = (
            ranges([("input", field)]) if field else ""
        )
    return found


def pack_table(
    columns: dict[Column, list[PackReading]],
) -> list[tuple[str, str, list[str]]]:
    """Return ("", row label, one cell per column) for every pack entity, in order."""
    names = review_names._names()
    matrix = []
    for device, domain, description in review_names._descriptions():
        if device is not review_names.BATTERY:
            continue
        key = str(getattr(description, "translation_key", None) or description.key)  # type: ignore[attr-defined]
        cells = [
            cell_of([(r, pack_answer(r, description)) for r in members], write=False)
            for members in columns.values()
        ]
        matrix.append(("", names.get((domain, key), key), cells))
    return matrix
