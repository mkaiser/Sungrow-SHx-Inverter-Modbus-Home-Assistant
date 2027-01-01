"""The capability test of a device a protocol document describes.

The library's `capability_test.documented` runs a table and puts it back. Two
devices have a table: an SG (`string_inverter.capability_test`) and an
iHomeManager (`ihomemanager.capability_test`); a Logger has none yet. Each is
a `Kind` here, chosen by the entry's kind. This keeps what has to outlive a
run, as `wallbox_capability_test.py` does for the wallbox:

* **the snapshot**, saved before the first write and removed only once every
  control is back. One left at setup is a house still carrying a test's
  values: it is reported in Repairs, never written at setup, and put back
  first by the next run or by the repair.
* **the ledger**: every run kept for the device's firmware (an SG's type
  code, ARM and DSP; an iHomeManager's application version) for 30 days,
  folded per check into the diagnosis document.
* **the consents**: from the entry's options. An SG's limitation checks until
  switched off and start/stop only once switched on; an iHomeManager's
  readbacks, its feed-in cap and its forced charge and discharge until
  switched off, and the cap with the battery held while both of the last two
  are on (its own options page).

The run itself is part B of the diagnosis (`diagnosis.py` for an SG,
`device_diagnosis.py` for an iHomeManager), under the entry's polling pause
and with its controls held (`write_owner`). Home Assistant's stop asks it to
end at its next check (`DocumentedCapabilityTest.request_stop`), so its restore
runs before core closes the link; what does not fit in core's 20 s for
shutdown jobs stays in the snapshot for the repair.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from sungrow_modbus.capability_test import documented, documented_ledger as ledger
from sungrow_modbus.ihomemanager import capability_test as ihm
from sungrow_modbus.string_inverter import capability_test as sg

from .const import (
    CONF_CAPABILITY_TEST_IHM_CHARGER,
    CONF_CAPABILITY_TEST_IHM_FEED_IN,
    CONF_CAPABILITY_TEST_IHM_FORCED,
    CONF_CAPABILITY_TEST_IHM_READBACK,
    CONF_CAPABILITY_TEST_SG_LIMITATION,
    CONF_CAPABILITY_TEST_SG_START_STOP,
    CONF_KIND,
    DEFAULT_CAPABILITY_TEST_IHM_CHARGER,
    DEFAULT_CAPABILITY_TEST_IHM_FEED_IN,
    DEFAULT_CAPABILITY_TEST_IHM_FORCED,
    DEFAULT_CAPABILITY_TEST_IHM_READBACK,
    DEFAULT_CAPABILITY_TEST_SG_LIMITATION,
    DEFAULT_CAPABILITY_TEST_SG_START_STOP,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_STRING_INVERTER,
)
from .coordinator import SungrowConfigEntry
from .diagnosis_settings import on_a_simulator
from .kept_firmware import LEDGER_MAX_RUNS, kept_runs, to_keep
from .snapshot_save import async_save_snapshot
from .write_owner import async_test_owns_writes

_LOGGER = logging.getLogger(__name__)

STORE_VERSION = 1


def _sg_checks(entry: SungrowConfigEntry) -> frozenset[str]:
    """Return the SG checks the owner allows, from the entry's options."""
    options = entry.options
    allowed: set[str] = set()
    if options.get(
        CONF_CAPABILITY_TEST_SG_LIMITATION, DEFAULT_CAPABILITY_TEST_SG_LIMITATION
    ):
        allowed |= sg.LIMITATION_CHECKS
    if options.get(
        CONF_CAPABILITY_TEST_SG_START_STOP, DEFAULT_CAPABILITY_TEST_SG_START_STOP
    ):
        allowed |= sg.START_STOP_CHECKS
    return frozenset(allowed)


def _ihm_checks(entry: SungrowConfigEntry) -> frozenset[str]:
    """Return the iHomeManager checks the owner allows, from the entry's options."""
    options = entry.options
    allowed: set[str] = set()
    if options.get(
        CONF_CAPABILITY_TEST_IHM_READBACK, DEFAULT_CAPABILITY_TEST_IHM_READBACK
    ):
        allowed |= ihm.READBACK_CHECKS
    feed_in = options.get(
        CONF_CAPABILITY_TEST_IHM_FEED_IN, DEFAULT_CAPABILITY_TEST_IHM_FEED_IN
    )
    forced = options.get(
        CONF_CAPABILITY_TEST_IHM_FORCED, DEFAULT_CAPABILITY_TEST_IHM_FORCED
    )
    if feed_in:
        allowed |= ihm.EFFECT_CHECKS
    if forced:
        allowed |= ihm.FORCED_CHARGE_CHECKS
    if feed_in and forced:
        allowed |= ihm.BATTERY_EFFECT_CHECKS
    if options.get(
        CONF_CAPABILITY_TEST_IHM_CHARGER, DEFAULT_CAPABILITY_TEST_IHM_CHARGER
    ):
        allowed |= ihm.CHARGER_CHECKS
    return frozenset(allowed)


def _ihm_polled(entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return the iHomeManager as last polled, in `ihm.forced_sample`'s shape."""
    device = _ihm_device(entry)
    if device is None:
        return {}

    def watts(name: str) -> int | None:
        kw = _field(device, name)
        return None if kw is None else round(float(kw) * 1000)

    return {
        "rated_w": watts("total_rated_active_power"),
        "inverter_w": watts("inverter_active_power"),
        "grid_w": watts("grid_active_power"),
        "load_w": watts("load_active_power"),
        "charge_limit_w": watts("max_battery_charge_power"),
        "discharge_limit_w": watts("max_battery_discharge_power"),
        "battery_w": watts("battery_power"),
        "battery_level": _field(device, "battery_level"),
        "charger_status": _field(device, "charger_status_raw"),
    }


def _sg_device(entry: SungrowConfigEntry) -> Any:
    return entry.runtime_data.inverter_coordinator.device


def _ihm_device(entry: SungrowConfigEntry) -> Any:
    """Return the polled iHomeManager, or None where no tier polls it."""
    coordinator = next(iter(entry.runtime_data.ihomemanager.values()), None)
    return None if coordinator is None else coordinator.device


def _field(device: Any, name: str) -> Any:
    try:
        return device.field(name)
    except AttributeError:
        return None


def _sg_polled(entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return the SG as its coordinators last polled it, in `sg.sample`'s shape.

    What auto repeat judges `sg.NEEDS` against between runs: no read of its
    own. A field not polled yet is None, and no need is met by None.
    """
    device = _sg_device(entry)
    rated = getattr(device.identity, "nominal_output_power", None)
    power = _field(device, "total_active_power")
    return {
        "state": _field(device, "work_state_raw"),
        "power": None if power is None else int(power),
        "rated_w": None if rated is None else int(rated),
    }


@dataclass(frozen=True)
class Kind:
    """One device's table, and how an entry of its kind feeds it."""

    #: The stores' and the issue's prefix, and the document key's.
    key: str
    table: documented.Table
    needs: ledger.Needs
    firmware_key: Callable[[Any], str]
    checks: Callable[[SungrowConfigEntry], frozenset[str]]
    device: Callable[[SungrowConfigEntry], Any]
    #: The device as last polled, in the table's sample shape (`needs`).
    polled: Callable[[SungrowConfigEntry], Mapping[str, Any]]

    @property
    def document_key(self) -> str:
        """The diagnosis document's key for the folded runs."""
        return f"{self.key}_capability_test"


SG = Kind(
    key="sg",
    table=sg.TABLE,
    needs=sg.NEEDS,
    firmware_key=sg.firmware_key,
    checks=_sg_checks,
    device=_sg_device,
    polled=_sg_polled,
)

IHOMEMANAGER = Kind(
    key="ihomemanager",
    table=ihm.TABLE,
    needs=ihm.NEEDS,
    firmware_key=ihm.firmware_key,
    checks=_ihm_checks,
    device=_ihm_device,
    polled=_ihm_polled,
)

#: Each entry kind that has a table. A Logger has none yet
#: (T-121 (Logger capability test)).
KINDS: dict[str, Kind] = {KIND_STRING_INVERTER: SG, KIND_IHOMEMANAGER: IHOMEMANAGER}

#: The SG's document key, which tests and older callers name.
DOCUMENT_KEY = SG.document_key


def kind_of(entry: SungrowConfigEntry) -> Kind | None:
    """Return the table an entry's device has, or None."""
    return KINDS.get(str(entry.data.get(CONF_KIND)))


def _kind(entry: SungrowConfigEntry) -> Kind:
    kind = kind_of(entry)
    if kind is None:
        raise ValueError(f"{entry.title} has no documented capability test")
    return kind


def _store(
    hass: HomeAssistant, entry: SungrowConfigEntry, kind: Kind, what: str
) -> Store[Any]:
    return Store(
        hass, STORE_VERSION, f"{DOMAIN}.{kind.key}_capability_{what}.{entry.entry_id}"
    )


def snapshot_store(
    hass: HomeAssistant, entry: SungrowConfigEntry, kind: Kind | None = None
) -> Store[Any]:
    """Return this entry's snapshot store."""
    return _store(hass, entry, kind or _kind(entry), "snapshot")


def ledger_store(
    hass: HomeAssistant, entry: SungrowConfigEntry, kind: Kind | None = None
) -> Store[Any]:
    """Return this entry's ledger store."""
    return _store(hass, entry, kind or _kind(entry), "ledger")


class DevicePort:
    """The entry's own connection to its device, as the engine's port."""

    def __init__(self, device: Any) -> None:
        """Bind the device the coordinators poll."""
        self._device = device

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Read on the entry's connection."""
        words: list[int] = await self._device.async_read_words(space, address, count)
        return words

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Write raw holding words."""
        await self._device.async_write_words(address, list(words))


def consented(entry: SungrowConfigEntry) -> frozenset[str]:
    """Return the checks this entry's run may do."""
    return _kind(entry).checks(entry)


def polled_sample(entry: SungrowConfigEntry) -> Mapping[str, Any]:
    """Return the device as last polled, in its table's sample shape."""
    return _kind(entry).polled(entry)


def _device(entry: SungrowConfigEntry) -> Any:
    return _kind(entry).device(entry)


def firmware_of(entry: SungrowConfigEntry) -> str:
    """Return the firmware this entry's runs are kept for."""
    return _kind(entry).firmware_key(_device(entry))


def awaited(
    entry: SungrowConfigEntry, runs: Sequence[Mapping[str, Any]]
) -> list[tuple[str, str]]:
    """Return (check, what it needs) for every check auto repeat waits on."""
    kind = _kind(entry)
    return ledger.awaited(runs, kind.needs, kind.checks(entry))


def due(entry: SungrowConfigEntry, runs: Sequence[Mapping[str, Any]]) -> list[str]:
    """Return the awaited checks the device's last poll says it can answer."""
    kind = _kind(entry)
    return ledger.due(runs, kind.needs, kind.checks(entry), polled_sample(entry))


def left_changed(section: Mapping[str, Any] | None) -> bool:
    """Whether the latest run in a document's section left settings changed."""
    runs = (section or {}).get("runs") or []
    return bool(runs) and bool(
        runs[-1].get("not_restored") or runs[-1].get("code") == 5
    )


# -- the snapshot ---------------------------------------------------------------


async def async_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any] | None:
    """Return a snapshot a run never finished with, or None."""
    data = await snapshot_store(hass, entry).async_load()
    if not data or not (data.get("touched") or data.get("stopped_at") is not None):
        return None
    return dict(data)


async def async_put_back(
    hass: HomeAssistant, entry: SungrowConfigEntry, leftover: dict[str, Any]
) -> documented.Outcome:
    """Put a leftover snapshot back on the device, and return what came back.

    What would not go back is kept in place of the leftover: the repair then
    lists that, not the settings this restore has just put back.
    """
    restorer = documented.DocumentedCapabilityTest(
        DevicePort(_device(entry)), _kind(entry).table
    )
    restorer.load_snapshot(leftover)
    outcome = await restorer.async_restore()
    if outcome.code == 5:
        await snapshot_store(hass, entry).async_save(
            {**restorer.snapshot, "taken_at": leftover.get("taken_at")}
        )
    return outcome


async def async_restore_leftover(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> bool:
    """Put back what an unfinished run left, for the repair; True when done."""
    from .repairs import async_clear_documented

    leftover = await async_leftover(hass, entry)
    if leftover is None:
        async_clear_documented(hass, entry)
        return True
    async with (
        entry.runtime_data.async_paused(),
        async_test_owns_writes([entry], entry.title),
    ):
        outcome = await async_put_back(hass, entry, leftover)
    if outcome.code == 5:
        if (left := await async_leftover(hass, entry)) is not None:
            from .repairs import async_raise_documented

            async_raise_documented(hass, entry, left)
        return False
    await snapshot_store(hass, entry).async_remove()
    async_clear_documented(hass, entry)
    return True


async def async_check_leftover(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """At setup: report a leftover in Repairs, and write nothing."""
    from .repairs import async_raise_documented

    if kind_of(entry) is None:
        return
    leftover = await async_leftover(hass, entry)
    if leftover is not None:
        _LOGGER.warning(
            "%s: a capability test did not finish putting its settings back; "
            "see Repairs",
            entry.title,
        )
        async_raise_documented(hass, entry, leftover)


# -- the ledger ------------------------------------------------------------------


async def async_ledger_runs(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> list[dict[str, Any]]:
    """Return the kept runs for this firmware, oldest first, within the bounds."""
    return (await async_ledger(hass, entry, firmware))[1]


async def async_ledger(
    hass: HomeAssistant, entry: SungrowConfigEntry, firmware: str
) -> tuple[str, list[dict[str, Any]]]:
    """Return the firmware to keep runs under, and the runs kept for it."""
    data = await ledger_store(hass, entry).async_load()
    return kept_runs(data, firmware)


async def _async_ledger_add(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    firmware: str,
    block: dict[str, Any],
) -> list[dict[str, Any]]:
    """Keep a run that wrote; a dry run is shown, never kept."""
    keep_under, runs = await async_ledger(hass, entry, firmware)
    if not block.get("leave"):
        return [*runs, block]
    if runs and ledger.fold_key(runs[-1]) != ledger.fold_key(block):
        # A simulator's run beside a device's, or the other way: apart.
        runs = []
    runs = [*runs, block][-LEDGER_MAX_RUNS:]
    await ledger_store(hass, entry).async_save(to_keep(keep_under, runs=runs))
    return runs


async def async_section(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any] | None:
    """Return the kept runs as the document's section, or None if there are none."""
    runs = await async_ledger_runs(hass, entry, firmware_of(entry))
    return ledger.document(runs) if runs else None


async def async_clear(hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
    """Forget the kept runs and any snapshot, of every kind (the entry is removed)."""
    for kind in KINDS.values():
        await ledger_store(hass, entry, kind).async_remove()
        await snapshot_store(hass, entry, kind).async_remove()


# -- the run ---------------------------------------------------------------------


def _all_back(test: documented.DocumentedCapabilityTest) -> bool:
    snapshot = test.snapshot
    return not snapshot["touched"] and snapshot["stopped_at"] is None


async def async_run(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    on_progress: Callable[[str], None] | None = None,
    skip: frozenset[str] = frozenset(),
    futile: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Run the device's checks the owner allows, and return the document's section.

    Called inside the diagnosis's polling pause. A leftover is put back first;
    one that will not go back refuses the run, because a new snapshot would
    record the test's values as the owner's. `skip` names checks kept runs
    already established, which auto repeat and *skip completed tests* leave
    out; `futile` the ones they tried in vain (`documented_ledger.given_up`).
    Nothing is left out of what the owner allows otherwise.
    """
    from .repairs import async_clear_documented, async_raise_documented

    kind = _kind(entry)
    device = _device(entry)
    firmware = kind.firmware_key(device)
    port = DevicePort(device)
    store = snapshot_store(hass, entry)
    options = documented.Options(
        leave=True,
        checks=consented(entry),
        skip=skip,
        futile=futile,
        simulated=on_a_simulator(entry),
    )

    async def keep(snapshot: dict[str, Any]) -> None:
        # Awaited before the write it precedes: a snapshot that reaches the
        # disk after the write describes a house already changed.
        await async_save_snapshot(
            hass, store, {**snapshot, "taken_at": dt_util.utcnow().isoformat()}
        )

    test: documented.DocumentedCapabilityTest | None = None
    stop_asked = False

    def request_stop() -> None:
        # Home Assistant is stopping: end at the next check, so the restore
        # runs while core still keeps the link open. Kept when the run is not
        # built yet, while a leftover goes back first.
        nonlocal stop_asked
        stop_asked = True
        if test is not None:
            test.request_stop()

    async with async_test_owns_writes([entry], entry.title, stop=request_stop):
        leftover = await async_leftover(hass, entry)
        if leftover is not None:
            _LOGGER.warning(
                "%s: an earlier capability test left settings changed; putting "
                "them back before this run",
                entry.title,
            )
            back = await async_put_back(hass, entry, leftover)
            if back.code == 5:
                async_raise_documented(
                    hass, entry, await async_leftover(hass, entry) or leftover
                )
                outcome = documented.Outcome(
                    5,
                    (),
                    back.restores,
                    {"guard": "an earlier run's settings are not back"},
                )
                return await _async_finish(hass, entry, firmware, outcome, options)
            await store.async_remove()
            async_clear_documented(hass, entry)
        test = documented.DocumentedCapabilityTest(
            port, kind.table, options, on_snapshot=keep, on_step=on_progress
        )
        if stop_asked:
            test.request_stop()
        _LOGGER.warning(
            "%s: running the %s capability test (%s). It writes the documented "
            "controls and puts each one back.",
            entry.title,
            kind.table.device,
            ", ".join(sorted(options.checks)) or "nothing allowed: a dry run",
        )
        try:
            outcome = await test.async_run()
        except (asyncio.CancelledError, Exception):
            # Stopped, or a fault of the engine's own: it finished its restore
            # before this arrives. What it could not put back is a repair now,
            # listing only that: the store still holds the touched list from
            # before the restore.
            if _all_back(test):
                await store.async_remove()
            else:
                await keep(test.snapshot)
                if (leftover := await async_leftover(hass, entry)) is not None:
                    async_raise_documented(hass, entry, leftover)
            raise
    if outcome.code == 5:
        _LOGGER.error(
            "%s: the capability test could not put %s back; the snapshot is "
            "kept and the next run restores it first",
            entry.title,
            ", ".join(row.control for row in outcome.not_restored) or "the start",
        )
        # The restore's own result, not the touched list from before it.
        await keep(test.snapshot)
        leftover = await async_leftover(hass, entry)
        if leftover is not None:
            async_raise_documented(hass, entry, leftover)
    else:
        await store.async_remove()
        async_clear_documented(hass, entry)
    return await _async_finish(hass, entry, firmware, outcome, options)


async def _async_finish(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    firmware: str,
    outcome: documented.Outcome,
    options: documented.Options,
) -> dict[str, Any]:
    block = ledger.block(
        outcome,
        options,
        device=_kind(entry).table.device,
        firmware=firmware,
        read_at=dt_util.utcnow().isoformat(timespec="seconds"),
    )
    runs = await _async_ledger_add(hass, entry, firmware, block)
    return ledger.document(runs)
