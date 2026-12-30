"""A firmware update starts a device's kept evidence again, nothing less does.

The runs and the readings' checks are evidence about one firmware. An
inverter's were kept under the ARM and DSP strings, which an update leaves as
they are, so a run on 95.15 was folded with ten from 95.14 (peter-sm, T-242).
The rule is one for every device (`kept_firmware`).
"""

from __future__ import annotations

from types import ModuleType, SimpleNamespace
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import (
    capability_test as cct,
    documented_capability_test as dct,
    kept_firmware,
    wallbox_capability_test as wbt,
)
from custom_components.sungrow_modbus.const import CONF_KIND, DOMAIN, KIND_IHOMEMANAGER
from custom_components.sungrow_modbus.kept_firmware import (
    kept_for,
    kept_under,
    key_of,
    minor_of,
    to_keep,
)
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from sungrow_modbus.diagnosis_document import SCHEMA
from sungrow_modbus.dump import SG_BANDS

from .capability_test_helpers import setup_capability_entry
from .conftest import encode_string
from .unit_247_helpers import setup_unit_247, unit_247

OLD = "SAPPHIRE-H_01011.95.14"
NEW = "SAPPHIRE-H_01011.95.15"
P022 = "SAPPHIRE-H_B001.V000.P022"
P023 = "SAPPHIRE-H_B001.V000.P023"
PACK = "SBRBCU-S_22011.01.27"
NEW_PACK = "SBRBCU-S_22011.01.30"
MODULE = "WINET-SV200.001.00.P040"
NEW_MODULE = "WINET-SV200.001.00.P045"
BEFORE_T242 = "ARM_SAPPHIRE-H_V11_V01_B|MDSP_SAPPHIRE-H_V11_V01_B"
KNOWN = key_of([OLD, P023, PACK, MODULE])


@pytest.mark.parametrize(
    ("kept", "now"),
    [
        (KNOWN, key_of([NEW, P023, PACK, MODULE])),  # the build alone moved
        (key_of([OLD, P022, None, None]), key_of([OLD, P023, None, None])),
        (KNOWN, key_of([OLD, P023, NEW_PACK, MODULE])),  # the battery's
        (KNOWN, key_of([OLD, P023, PACK, NEW_MODULE])),  # the WiNet's
        (key_of([OLD, None]), key_of([NEW, None])),  # 95.03 never answers 13250
        (key_of([None, P023]), key_of([NEW, P023])),  # a build nobody read
        (BEFORE_T242, KNOWN),  # kept before the build was
        ("SV930.001.00.P014", "SV930.001.00.P020"),  # an iHomeManager, a wallbox
        ("unknown", "SV930.001.00.P020"),
        ("0x2435/ARM_A/DSP", "0x2435/ARM_B/DSP"),  # an SG
    ],
)
def test_another_firmware_is_told(kept: str, now: str) -> None:
    assert kept_for(kept, now) is None


@pytest.mark.parametrize(
    ("kept", "now", "under"),
    [
        (KNOWN, KNOWN, KNOWN),
        # During an update strings go unread for minutes: no change, and the
        # known ones stay the key.
        (KNOWN, key_of([None] * 4), KNOWN),
        (KNOWN, key_of([None, P023, PACK, MODULE]), KNOWN),
        (KNOWN, key_of([OLD, P023, None, None]), KNOWN),
        ("SV930.001.00.P014", "unknown", "SV930.001.00.P014"),
        ("SV930.001.00.P014", "", "SV930.001.00.P014"),
        # A string beside the device's own that answers for the first time.
        (key_of([OLD, P023, None, None]), KNOWN, KNOWN),
    ],
)
def test_an_unread_string_is_no_other_firmware(kept: str, now: str, under: str) -> None:
    assert kept_for(kept, now) == under


def test_the_key_leaves_out_what_follows_a_nul() -> None:
    """Some packs send leftover bytes after the version's end."""
    assert key_of([f"{PACK}\x0044", None]) == f"{PACK}|"


@pytest.mark.parametrize("store", [cct, wbt])
async def test_kept_runs_and_readings_start_again_with_the_firmware(
    hass: HomeAssistant, store: ModuleType
) -> None:
    entry: Any = MockConfigEntry(domain=DOMAIN, entry_id="ledger")
    state = {"observations": 5}

    async def add(firmware: str) -> int:
        block: dict[str, Any] = {"conditions": {"direct_connection": True}}
        read_at = dt_util.utcnow().isoformat()
        run = (
            {"read_at": read_at, "block": block}
            if store is cct
            else {"read_at": read_at, "leave": True}
        )
        return len(await store.async_ledger_add(hass, entry, firmware, run))

    assert await add("one") == 1
    await store.plausibility_store(hass, entry).async_save(to_keep("one", state=state))

    assert await add("") == 2
    assert await store.async_plausibility_load(hass, entry, "") == ("one", state)
    assert await add("one") == 3
    assert await store.async_plausibility_load(hass, entry, "two") == ("two", None)
    assert await add("two") == 1
    assert await add("two") == 2


async def test_a_devices_own_test_starts_again_with_the_firmware(
    hass: HomeAssistant,
) -> None:
    entry: Any = MockConfigEntry(
        domain=DOMAIN, entry_id="ledger", data={CONF_KIND: KIND_IHOMEMANAGER}
    )
    block = {"read_at": dt_util.utcnow().isoformat(), "leave": True}

    async def add(firmware: str) -> int:
        return len(await dct._async_ledger_add(hass, entry, firmware, dict(block)))

    assert await add("P014") == 1
    assert await add("unknown") == 2
    assert await add("P020") == 1


@pytest.mark.parametrize(
    ("key", "kept_as"),
    [("schema", None), ("schema", SCHEMA - 1), ("release", "0.9")],
)
async def test_kept_results_start_again_with_the_schema_or_a_minor_release(
    hass: HomeAssistant, key: str, kept_as: Any
) -> None:
    """On the same firmware too, and where the store predates the key.

    Another minor release of the integration, not only another schema:
    whoever updates to it measures everything again.
    """
    entry: Any = MockConfigEntry(
        domain=DOMAIN, entry_id="ledger", data={CONF_KIND: KIND_IHOMEMANAGER}
    )
    read_at = dt_util.utcnow().isoformat()
    runs = [{"read_at": read_at, "block": {}, "leave": True}]

    async def kept() -> list[Any]:
        return [
            await cct.async_ledger_runs(hass, entry, "one"),
            await wbt.async_ledger_runs(hass, entry, "one"),
            await dct.async_ledger_runs(hass, entry, "one"),
            (await cct.async_plausibility_load(hass, entry, "one"))[1],
            (await wbt.async_plausibility_load(hass, entry, "one"))[1],
        ]

    async def store(as_kept: dict[str, Any]) -> None:
        if not current and kept_as is None:
            del as_kept[key]
        elif not current:
            as_kept[key] = kept_as
        for ledger in (
            cct._ledger_store(hass, entry),
            wbt._ledger_store(hass, entry),
            dct.ledger_store(hass, entry),
        ):
            await ledger.async_save({**as_kept, "runs": runs})
        for checks in (cct, wbt):
            await checks.plausibility_store(hass, entry).async_save(
                {**as_kept, "state": {"observations": 5}}
            )

    current = False
    await store(to_keep("one"))
    assert await kept() == [[], [], [], None, None]

    current = True
    await store(to_keep("one"))
    assert await kept() == [runs, runs, runs, *[{"observations": 5}] * 2]


async def test_an_inverters_battery_update_starts_it_again_while_loaded(
    hass: HomeAssistant, ready_unit: MockModbusUnit
) -> None:
    """No restart of Home Assistant in between: the next tick notices it."""
    ready_unit.input[2581] = encode_string(NEW, 11)
    ready_unit.input[13249] = encode_string(P023, 15)
    entry = await setup_capability_entry(hass, ready_unit)
    runner = entry.runtime_data.diagnosis
    device = entry.runtime_data.inverter_coordinator.device
    assert runner._plausibility_firmware.startswith(f"{NEW}|{P023}|")
    firmware = cct.firmware_of(device).split("|")
    firmware[2] = PACK
    with patch.object(cct, "firmware_of", return_value="|".join(firmware)):
        runner._async_observe_tick(dt_util.utcnow())
        assert runner._plausibility_firmware.split("|")[2] == PACK
        gathered = runner.plausibility
        assert gathered.observations
    firmware[2] = NEW_PACK
    with patch.object(cct, "firmware_of", return_value="|".join(firmware)):
        runner._async_observe_tick(dt_util.utcnow())
        await hass.async_block_till_done()
        assert runner.plausibility is not gathered
        assert runner.plausibility.observations == 0
        assert runner._plausibility_firmware.split("|")[2] == NEW_PACK


async def test_an_ihomemanagers_update_starts_it_again_while_loaded(
    hass: HomeAssistant,
) -> None:
    unit = unit_247(KIND_IHOMEMANAGER)
    unit.input.update(dict(enumerate(encode_string("SV930.001.00.P014", 15), 8317)))
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER, unit=unit)
    runner = entry.runtime_data.diagnosis
    known = runner._documented_firmware
    assert known == "SV930.001.00.P014"
    block = {"read_at": dt_util.utcnow().isoformat(), "leave": True}
    runner.documented_runs = await dct._async_ledger_add(hass, entry, known, block)

    for now, kept in (("unknown", 1), (known, 1), ("SV930.001.00.P099", 0)):
        with patch.object(dct, "firmware_of", return_value=now):
            await runner._async_follow_firmware(dt_util.utcnow())
        assert len(runner.documented_runs) == kept
    assert runner._documented_firmware == "SV930.001.00.P099"
    assert await hass.config_entries.async_unload(entry.entry_id)


def test_an_inverter_without_a_battery_field_still_has_a_key() -> None:
    def field(name: str) -> None:
        raise AttributeError(name)

    device = SimpleNamespace(firmware_strings=(OLD, P023), field=field)

    assert cct.firmware_of(device) == f"{OLD}|{P023}||"


def test_an_sg_is_asked_for_a_version_that_moves() -> None:
    """Nothing known on an SG changes with an update, so its diagnosis looks."""
    asked = {(space, start) for space, start, _count, _why in SG_BANDS}

    assert {("input", 2581), ("input", 13249)} <= asked


@pytest.mark.parametrize(
    ("version", "minor"),
    [
        ("1.0.13b2", "1.0"),
        ("1.1.0", "1.1"),
        ("2.0.0.dev3", "2.0"),
        ("unknown", "unknown"),
    ],
)
def test_the_kept_release_is_the_minor_one(version: str, minor: str) -> None:
    assert minor_of(version) == minor


def test_a_patch_keeps_results_and_a_minor_release_drops_them(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """1.0.12 to 1.0.13 keeps what was gathered; 1.0 to 1.1 starts again."""
    monkeypatch.setattr(kept_firmware, "KEPT_RELEASE", "1.0")
    kept = to_keep("one")
    assert kept_under(kept, "one") == "one"
    del kept["release"]  # a store from before the key: a 1.0 release's
    assert kept_under(kept, "one") == "one"

    monkeypatch.setattr(kept_firmware, "KEPT_RELEASE", "1.1")
    assert kept_under(kept, "one") is None
    assert kept_under(to_keep("one"), "one") == "one"
