"""Diagnostics for the Sungrow Modbus integration.

A Sungrow inverter answers a different subset of its register map depending on
model, firmware, wiring and whether a WiNet-S is in the path. Nearly every bug
report on this project therefore begins with a round of "which model, what is
connected, and which registers actually answer" — questions the integration
already knows the answers to. This puts them in one file the user can download
and attach.

What it deliberately includes, because it is what the questions turn out to
need:

* the **capability resolution**, and not just its result — which capabilities
  the model table vetoed and which the device's own registers confirmed, since
  a disagreement between the two is a bug in the table;
* **why an entity does not exist.** "MPPT3 is missing" is the single most
  common report, and the answer is almost always that the inverter reported
  the specification's 0xFFFF sentinel. That is stated rather than inferred;
* **poll health**: a count, and every component that did not answer, because
  a poll losing one block is normal operation here and the interesting part
  is *which* block and for how long;
* **which entity ids are in use**, so a migration that half-worked is visible;
* the **block read test** the diagnosis button last ran, with its time. Not run
  here: it takes minutes through a dongle, and a download is waited on.
  The **capability test** the last run carried goes into the `diagnosis` section
  for the same reason, and because this download is the link that does not
  expire.

Serial number and host are redacted: a diagnostics file is written to be
pasted into a public issue. The diagnosis document inside it says what every
such document says of the address: a LAN one whole, of any other nothing
(`document_privacy.address_fields`).

The raw register dump is **off by default** and enabled in the integration's
options. It performs a full extra read of every mapped address, which through
a WiNet-S is slow enough to disturb polling, so it is opt-in rather than free.

It also carries a **`diagnosis`** section: a complete capability diagnosis in
the same format `device-diagnosis/scripts/python/sungrow_diagnosis.py` writes, so
a user who has the integration running can contribute one by clicking a button
instead of running Python. Everything else in this file answers "what is wrong
with mine"; that section answers "what does this model and this firmware
actually do", which is the question `doc/compatibility.md` exists for. See
`diagnosis_document.py`, including what it deliberately does not do.
"""

from __future__ import annotations

import logging
from typing import Any

from modbus_connection import ModbusError

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceEntry
from sungrow_modbus import Capability
from sungrow_modbus.addresses import field_address
from sungrow_modbus.document_privacy import without_targets
from sungrow_modbus.document_sections import OUTPUT_TYPES
from sungrow_modbus.hybrid_inverter.capabilities import known_absent
from sungrow_modbus.network_names import anonymised
from sungrow_modbus.string_inverter import TIER_COMPONENTS as STRING_INVERTER_TIERS

from . import documented_capability_test as documented, interactive_diagnosis, recording
from .const import (
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_KIND,
    CONF_REGISTER_DUMP,
    CONF_UNIT_ID,
    CONF_WALLBOX_MANAGED_BY,
    DOMAIN,
    KIND_SITE,
)
from .coordinator import COMPONENT_TIERS, SungrowConfigEntry
from .diagnosis_document import async_build
from .migration import DESCRIPTIONS, all_legacy_ids
from .network_records import async_network_names
from .site import NotReporting, Site
from .site_descriptions import SITE_SENSORS, SungrowSiteSensorDescription

_LOGGER = logging.getLogger(__name__)

#: Identifying details, redacted because this file is meant to be shared.
#: `sungrow_inverter_serial` is here as well as `serial_number` because the
#: serial is *also* a register reading — key-based redaction of the identity
#: block alone leaves it sitting in the readings, which is what
#: `test_the_serial_and_host_are_redacted` exists to catch.
#: `CONF_WALLBOX_MANAGED_BY` is an option whose value is an inverter's serial,
#: and `CONF_CLUSTER` and `CONF_CLUSTER_ASKED` list several.
TO_REDACT = {
    CONF_HOST,
    "serial_number",
    "sungrow_inverter_serial",
    CONF_WALLBOX_MANAGED_BY,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
}

#: Register addresses holding the serial number, excluded from the raw dump.
#: A dump is words, not strings, so no amount of key redaction reaches it —
#: the range has to be dropped by address.
_SERIAL = field_address("serial_number")
SERIAL_ADDRESSES = range(_SERIAL.address, _SERIAL.address + _SERIAL.length)


def _without_host(entry: SungrowConfigEntry) -> str | None:
    """Return why the entry did not set up, without where it is.

    The reason is the setup error's text, and a link error names host and
    port; this file is the one a bug report carries.
    """
    reason = entry.reason
    if not reason:
        return reason
    host = entry.data.get(CONF_HOST)
    if host:
        reason = reason.replace(str(host), "<host>")
    return anonymised(reason, {})


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any]:
    """Return everything worth knowing about this entry, its recording included."""
    if entry.data.get(CONF_KIND) == KIND_SITE:
        return _site(hass, entry)
    if entry.state is not ConfigEntryState.LOADED:
        # An entry that never set up has no runtime data to report from, and
        # it is exactly the one a bug report is about (#813).
        return {
            "entry": _entry(entry),
            "state": entry.state.value,
            "reason": _without_host(entry),
        }
    # Before the recording, which is days of words and holds no error text.
    report: dict[str, Any] = without_targets(await _async_report(hass, entry))
    await recording.async_attach(report, entry)
    await interactive_diagnosis.async_attach(report, entry)
    from .id_changes import async_load as async_id_changes

    # Old and new ids, for `scripts/helpers/influx_migration.py --pairs`:
    # the stores outside Home Assistant keep the old ones.
    report["id_changes"] = (await async_id_changes(hass, entry))["changes"]
    return report


def _entry(entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return the entry's connection and options, host redacted."""
    return async_redact_data(
        {
            CONF_HOST: entry.data.get(CONF_HOST),
            CONF_PORT: entry.data.get(CONF_PORT),
            CONF_UNIT_ID: entry.data.get(CONF_UNIT_ID),
            "kind": entry.data.get(CONF_KIND),
            "options": dict(entry.options),
        },
        TO_REDACT,
    )


def _site(hass: HomeAssistant, entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return a Site's report: what it counts, with no serial in it."""
    site = Site(hass, entry)
    return {
        "entry": async_redact_data(
            {"kind": KIND_SITE, "options": dict(entry.options)}, TO_REDACT
        ),
        "inverters": len(site.serials),
        "reporting": site.reporting,
        "readings": {
            description.key: _site_reading(site, description)
            for description in SITE_SENSORS
        },
    }


def _site_reading(
    site: Site, description: SungrowSiteSensorDescription
) -> float | None:
    """Return a Site's value, None while an inverter it needs is silent."""
    try:
        return description.value(site)
    except NotReporting:
        return None


async def _async_report(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any]:
    """Return everything worth knowing about this entry but its recording."""
    runtime = entry.runtime_data
    if runtime.is_device_only:
        state = getattr(runtime.diagnosis, "state", None)
        kept = getattr(state, "document", None)
        # The last diagnosis's document, already masked for publishing. Held in
        # memory, so a restart empties it; the test's runs come from the store.
        document = dict(kept) if kept else None
        runs = await _async_documented_runs(hass, entry)
        if document is not None:
            document.update(runs)
        return {
            "entry": _entry(entry),
            "diagnosis": document,
            **(runs if document is None else {}),
        }
    if runtime.is_wallbox_only:
        coordinator = runtime.wallbox
        assert coordinator is not None
        return {
            "entry": _entry(entry),
            "device": async_redact_data(
                {
                    "model": coordinator.device.model,
                    "serial_number": coordinator.own_serial,
                },
                TO_REDACT,
            ),
            # The wallbox's own read, built here, with the kept capability
            # test and readings' checks behind it
            # (`wallbox_diagnosis.WallboxDiagnosisRunner.async_read_document`).
            # Built rather than remembered: the run's document is held in
            # memory, so a restart -- an upgrade is one -- would leave this
            # download with two rows and nothing to read, and the run's own
            # notification points here once its link has lapsed.
            "diagnosis": await _async_wallbox_diagnosis(runtime),
        }
    if runtime.is_string_inverter:
        return await _async_string_inverter_diagnostics(hass, entry)
    device = next(iter(runtime.coordinators.values())).device

    report: dict[str, Any] = {
        "entry": async_redact_data(
            {
                CONF_HOST: entry.data.get(CONF_HOST),
                CONF_PORT: entry.data.get(CONF_PORT),
                CONF_UNIT_ID: entry.data.get(CONF_UNIT_ID),
                "entity_ids": entry.data.get("entity_ids"),
                "options": dict(entry.options),
            },
            TO_REDACT,
        ),
        "device": async_redact_data(_device(device), TO_REDACT),
        "capabilities": _capabilities(device, runtime.capabilities),
        "polling": _polling(runtime),
        "entities": _entities(hass, runtime),
        "readings": async_redact_data(_readings(device), TO_REDACT),
    }

    # A publishable capability diagnosis, in the same format the standalone
    # scanner writes. This is the part worth sending on: everything above
    # answers "what is wrong with mine", and this answers "what does this
    # model and firmware actually do", which is the question
    # `doc/compatibility.md` is built from.
    #
    # Wrapped, and that is not caution for its own sake: diagnostics is what
    # somebody downloads when the integration is *already* misbehaving, so a
    # diagnosis that raised would take away the report they came for. It costs
    # one read per probe, which is small beside the register dump and not
    # free -- an inverter grants very few sessions.
    try:
        report["diagnosis"] = await async_build(hass, entry, allow_network_names=True)
        _carry_kept(report["diagnosis"], runtime)
    # Deliberately broad: the report a user came for matters more than any one
    # section of it.
    except Exception as err:  # and deliberately logged, see below
        # The report carries the short form because somebody reads it; the log
        # carries the traceback because somebody has to fix it. The person
        # holding a downloaded JSON file is rarely the person who can act on
        # it.
        _LOGGER.exception("Could not build the diagnosis for %s", entry.title)
        report["diagnosis"] = {"error": f"{type(err).__name__}: {err}"}

    report["block_read_test"] = _last_block_read_test(runtime)

    if entry.options.get(CONF_REGISTER_DUMP, False):
        report["register_dump"] = await _async_register_dump(device)

    return report


async def _async_string_inverter_diagnostics(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any]:
    """Return an SG entry's report: the same shape, less the hybrid's parts.

    No capabilities, entity gates or block read test: each is the hybrid's.
    The diagnosis is the SG's own document, as the button builds, with the kept
    runs of its own capability test.
    """
    runtime = entry.runtime_data
    device = runtime.inverter_coordinator.device
    tiers = {
        component: tier
        for tier, components in STRING_INVERTER_TIERS.items()
        for component in components
    }
    report: dict[str, Any] = {
        "entry": _entry(entry),
        "device": async_redact_data(_device(device), TO_REDACT),
        "polling": _poll_summary(
            [
                {
                    "component": component,
                    "tier": tiers.get(component),
                    "interval_seconds": runtime.intervals.get(tiers.get(component, "")),
                    "last_poll_succeeded": coordinator.last_update_success,
                    "answered_last_poll": coordinator.data is not None
                    and component in coordinator.data.updated,
                }
                for component, coordinator in sorted(runtime.string_inverter.items())
            ]
        ),
        "readings": async_redact_data(_readings(device), TO_REDACT),
    }
    try:
        report["diagnosis"] = await async_build(hass, entry, allow_network_names=True)
    except Exception as err:  # the report matters more than one section of it
        _LOGGER.exception("Could not build the diagnosis for %s", entry.title)
        report["diagnosis"] = {"error": f"{type(err).__name__}: {err}"}
    report["diagnosis"].update(await _async_documented_runs(hass, entry))
    return report


async def _async_documented_runs(
    hass: HomeAssistant, entry: SungrowConfigEntry
) -> dict[str, Any]:
    """Return the kept runs of a documented device's test, under their key.

    From the store, so they outlive a restart. Empty where the device has no
    such test or no run is kept.
    """
    kind = documented.kind_of(entry)
    if kind is None or kind.device(entry) is None:
        return {}
    try:
        section = await documented.async_section(hass, entry)
    except Exception as err:  # the report matters more than one section of it
        _LOGGER.exception("Could not read the test runs of %s", entry.title)
        return {kind.document_key: {"error": f"{type(err).__name__}: {err}"}}
    return {} if section is None else {kind.document_key: section}


#: What the download says when no diagnosis has measured the blocks since start.
NO_BLOCK_READ_TEST = (
    "not run since Home Assistant started. Press Diagnosis: start on the device "
    "page; it measures the blocks and this download then carries the result"
)


def _last_block_read_test(runtime: Any) -> dict[str, Any] | str:
    """Return the block read test the diagnosis button last ran, and when.

    Carried rather than run: the test reads every block several times, which
    is minutes through a dongle, and a download is something somebody waits
    on. The diagnosis runs it behind a progress bar, so the download hands on
    that measurement with its time -- a padded frame or a refusing block
    does not move between one afternoon and the next, and when it might
    have, the time says so.
    """
    diagnosis = getattr(runtime, "diagnosis", None)
    if diagnosis is None:
        return NO_BLOCK_READ_TEST
    measured = (diagnosis.state.document or {}).get("block_read_test")
    if not measured:
        return NO_BLOCK_READ_TEST
    finished = diagnosis.state.finished
    return {
        "measured_at": finished.isoformat() if finished else None,
        **measured,
    }


async def _async_wallbox_diagnosis(runtime: Any) -> dict[str, Any] | None:
    """Return a wallbox entry's diagnosis document, read now where it can be.

    Wrapped like the inverter's: a download is what somebody reaches for when
    the integration is already misbehaving, so a read that raised must not
    take away the rest of the report. A run in flight is left alone -- it is
    writing to the wallbox and watching a car -- and the document it has
    already left stands in, which is also the fallback when the read fails.
    With neither, the error comes with what needs no read: the kept checks and
    what the network says, which may name the client that has the port.
    """
    runner = getattr(runtime, "diagnosis", None)
    kept: dict[str, Any] | None = getattr(
        getattr(runner, "state", None), "document", None
    )
    if runner is None or runner.state.running:
        return kept
    try:
        document: dict[str, Any] = await runner.async_read_document()
    # Deliberately broad, and deliberately logged: the report matters more
    # than this section of it, and whoever has to fix the read needs the
    # traceback rather than the summary a downloaded file carries.
    except Exception as err:
        _LOGGER.exception("Could not read the wallbox for %s", runner.entry.title)
        if kept:
            return kept
        document = {"error": f"{type(err).__name__}: {err}"}
        runner.attach_kept(document)
        document["network_names"] = await async_network_names(runner.hass, runner.entry)
    return document


def _carry_kept(document: dict[str, Any], runtime: Any) -> None:
    """Put the kept capability test runs into a freshly built diagnosis document.

    The download builds part A again but never writes, so part B can only be
    carried. Without it the notification's promise -- that Download
    diagnostics holds the same document -- fails for exactly the runs that
    are hardest to repeat. Through the runner's own `attach_kept`, so the
    serial check and every kept part are the same as in a run's document.
    """
    diagnosis = getattr(runtime, "diagnosis", None)
    if diagnosis is not None:
        diagnosis.attach_kept(document)


async def async_get_device_diagnostics(
    hass: HomeAssistant, entry: SungrowConfigEntry, device: DeviceEntry
) -> dict[str, Any]:
    """Return the same report from the device page.

    The battery and the wallbox are devices of their own under the same
    entry, and they get the entry's whole report too: it already carries
    their sections in `diagnosis`. A per-device split would belong here.
    """
    return await async_get_config_entry_diagnostics(hass, entry)


def _device(device: Any) -> dict[str, Any]:
    """Identify the hardware, in the terms a register document uses."""
    code = device.device_type_code
    identity = device.identity
    return {
        "model": device.model,
        "device_type_code": None if code is None else f"0x{code:04X}",
        "output_type": OUTPUT_TYPES.get(device.output_type, device.output_type),
        "serial_number": device.serial_number,
        "firmware": {
            "arm": identity.arm_software or None,
            "dsp": identity.dsp_software or None,
        },
    }


def _capabilities(device: Any, resolved: frozenset[Capability]) -> dict[str, Any]:
    """Show how each capability was decided, not only what was decided.

    The three sources disagree sometimes, and that disagreement is the useful
    part: a capability the family table calls absent but the device answered
    for means the table is wrong, which is a bug worth a report.
    """
    probed = device.probed_capabilities()
    absent = known_absent(device.device_type_code, device.firmware_strings)
    return {
        "resolved": sorted(c.value for c in resolved),
        "answered_when_probed": sorted(c.value for c in probed),
        "absent_for_this_model": sorted(c.value for c in absent),
        "table_contradicted_by_device": sorted(c.value for c in (probed & absent)),
        # What this inverter's own capability test unlocked: not in any
        # release's firmware table, so a report about one of these controls
        # is about a firmware nobody else has confirmed it on.
        "confirmed_on_this_inverter": sorted(
            c.value for c in getattr(device, "confirmed_here", frozenset())
        ),
    }


def _poll_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Count the healthy components, and list only the ones that are not.

    A healthy row says nothing a count does not, and on a working house that is
    every row: the problems are what a reader opens this section for. Each
    tier's interval is kept once, because the options can change it.
    """
    problems = [
        row
        for row in rows
        if not (
            row["last_poll_succeeded"]
            and row["answered_last_poll"]
            and row.get("error") is None
        )
    ]
    intervals = {
        str(row["tier"]): row["interval_seconds"]
        for row in rows
        if row["tier"] is not None
    }
    return {
        "healthy": len(rows) - len(problems),
        "of": len(rows),
        "interval_seconds": dict(sorted(intervals.items())),
        "problems": problems,
    }


def _polling(runtime: Any) -> dict[str, Any]:
    """Report poll health: how many components answered, and which did not."""
    rows: list[dict[str, Any]] = []
    for component, coordinator in sorted(runtime.coordinators.items()):
        data = coordinator.data
        rows.append(
            {
                "component": component,
                "tier": COMPONENT_TIERS.get(component),
                "interval_seconds": runtime.interval_of(component),
                "last_poll_succeeded": coordinator.last_update_success,
                "answered_last_poll": data is not None and component in data.updated,
                "error": (
                    str(data.failed[component])
                    if data is not None and component in data.failed
                    else None
                ),
            }
        )
    return _poll_summary(rows)


def _entities(hass: HomeAssistant, runtime: Any) -> dict[str, Any]:
    """Say what exists, what does not, and why not.

    "Sensor X is missing" is the most common report this project gets, and the
    answer is nearly always a capability gate rather than a fault. Stating the
    gate turns a support round-trip into a one-line answer.
    """
    registry = er.async_get(hass)
    serial = runtime.inverter_coordinator.device.serial_number

    created: list[str] = []
    legacy_ids = 0
    skipped: dict[str, list[str]] = {}

    for platform, description in DESCRIPTIONS:
        if not runtime.serves(description):
            withheld_by = description.withheld_by
            if withheld_by is not None and withheld_by in runtime.capabilities:
                reason = f"withheld by {withheld_by.value}"
            elif description.requires is not None:
                reason = f"requires {description.requires.value}"
            else:
                reason = "component not polled"
            skipped.setdefault(reason, []).append(description.key)
            continue
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{serial}_{description.key}"
        )
        if entity_id is None:
            continue
        created.append(entity_id)
        if entity_id in all_legacy_ids(platform, description):
            legacy_ids += 1

    return {
        "created": len(created),
        "on_legacy_entity_ids": legacy_ids,
        "on_device_scoped_entity_ids": len(created) - legacy_ids,
        # Grouped by reason: the reason is the answer, and one capability
        # (mppt3, a battery) takes a handful of entities with it.
        "not_created": {
            reason: sorted(keys) for reason, keys in sorted(skipped.items())
        },
    }


def _readings(device: Any) -> dict[str, Any]:
    """Every decoded register value, and the ones that came back unavailable.

    A field decoding to None is the device reporting the specification's
    0xFFFF sentinel, which is how it says a measuring point is not there. That
    is a different thing from a block that failed to answer, and separating
    the two is most of diagnosing "my sensor is unavailable".
    """
    values: dict[str, Any] = {}
    unavailable: list[str] = []
    for name in sorted(device.field_names):
        try:
            value = device.field(name)
        except (AttributeError, KeyError):
            continue
        if value is None:
            unavailable.append(name)
        else:
            values[name] = value
    return {"values": values, "reported_unavailable": unavailable}


async def _async_register_dump(device: Any) -> dict[str, Any]:
    """Read every mapped address raw, one component at a time.

    Opt-in, because this is a second full read of the register map on top of
    the ordinary polling. Failures are recorded per component rather than
    aborting: a block that does not answer is exactly what somebody
    downloading this is trying to find out about.
    """
    dump: dict[str, Any] = {}
    for name in sorted(vars(device)):
        component = getattr(device, name)
        if not hasattr(component, "async_read_raw"):
            continue
        try:
            raw = await component.async_read_raw(notify=False)
        except ModbusError as err:
            dump[name] = {"error": str(err)}
            continue
        dump[name] = {
            space: {
                str(address): value
                for address, value in sorted(targets.items())
                if address not in SERIAL_ADDRESSES
            }
            for space, targets in raw.items()
        }
    return dump
