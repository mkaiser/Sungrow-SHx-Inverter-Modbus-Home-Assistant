"""The diagnosis's options, as the dashboard's Diagnosis view shows and saves them.

The same options **Configure** holds, under the same keys, so there is one
answer to each question. Saving one never reloads the entry: each is read when
a run starts, and a reload would end a collection (`build_inputs` leaves
`RUN_OPTIONS` out).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypedDict

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.translation import (
    async_get_cached_translations,
    async_get_translations,
)
from sungrow_modbus import simulated
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_CLAIMS
from sungrow_modbus.document_transport import PROXY_CLAIMS, TRANSPORT_CLAIMS

from . import testimony
from .const import (
    CAPABILITY_TEST_OPTIONS,
    CONF_CAPABILITY_TEST_CHARGE_WINDOW,
    CONF_CAPABILITY_TEST_CLOCK,
    CONF_CAPABILITY_TEST_DISCHARGE_WINDOW,
    CONF_CAPABILITY_TEST_EMS_HEARTBEAT,
    CONF_CAPABILITY_TEST_EXPORT,
    CONF_CAPABILITY_TEST_IHM_CHARGER,
    CONF_CAPABILITY_TEST_IMPORT_LIMIT,
    CONF_CAPABILITY_TEST_PV_CUT,
    CONF_CAPABILITY_TEST_RESTART,
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_DIAGNOSIS_BATTERY,
    CONF_DIAGNOSIS_COMMENT,
    CONF_DIAGNOSIS_DUMP,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_DIAGNOSIS_POLLERS,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_KIND,
    CONF_REPORTER,
    CONF_TLS,
    CONF_UNIT_ID,
    CONF_WALLBOX_MANAGED_BY,
    CONF_WALLBOX_MAX_AMPS,
    CONF_WALLBOX_STANDALONE,
    DEFAULT_CAPABILITY_TEST_WALLBOX,
    DEFAULT_DIAGNOSIS_DUMP,
    DEFAULT_PORT,
    DEFAULT_WALLBOX_STANDALONE,
    DIAGNOSIS_ONLY_KINDS,
    DOMAIN,
    IHM_CAPABILITY_TEST_OPTIONS,
    KIND_IHOMEMANAGER,
    KIND_STRING_INVERTER,
    KIND_WALLBOX,
    SG_CAPABILITY_TEST_OPTIONS,
    UNIT_247_KINDS,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
    capability_test_default,
)
from .coordinator import SungrowConfigEntry

#: What each field of a part may hold: a kind, and its choices or default.
type Field = tuple[str, Any]

#: The two parts of the view: what the owner says, and what they allow.
ANSWERS = "answers"
TESTS = "tests"

_SAID: dict[str, Field] = {
    CONF_REPORTER: ("text", ""),
    CONF_DIAGNOSIS_TRANSPORT: ("select", tuple(TRANSPORT_CLAIMS)),
    CONF_DIAGNOSIS_PROXY: ("select", tuple(PROXY_CLAIMS)),
    CONF_DIAGNOSIS_POLLERS: ("text", ""),
    CONF_DIAGNOSIS_OTHER_INVERTER: ("select", tuple(OTHER_INVERTER_CLAIMS)),
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL: ("text", ""),
    CONF_DIAGNOSIS_BATTERY: ("text", ""),
    CONF_DIAGNOSIS_COMMENT: ("multiline", ""),
    CONF_DIAGNOSIS_DUMP: ("boolean", DEFAULT_DIAGNOSIS_DUMP),
}
_WALLBOX_SAID: dict[str, Field] = {
    key: _SAID[key] for key in (CONF_REPORTER, CONF_DIAGNOSIS_COMMENT)
}
#: What an iHomeManager's *Configure* asks, as a wallbox's does.
_IHM_SAID = _WALLBOX_SAID
_ALLOWED: dict[str, Field] = {
    key: ("boolean", capability_test_default(key)) for key in CAPABILITY_TEST_OPTIONS
}
_WALLBOX_ALLOWED: dict[str, Field] = {
    CONF_CAPABILITY_TEST_WALLBOX: ("boolean", DEFAULT_CAPABILITY_TEST_WALLBOX),
    CONF_WALLBOX_STANDALONE: ("boolean", DEFAULT_WALLBOX_STANDALONE),
    CONF_WALLBOX_MAX_AMPS: ("number", (6, 32)),
}
#: An SG's and an iHomeManager's own tests, with their defaults, as their
#: *Configure* pages have them (`const.py`).
_SG_ALLOWED: dict[str, Field] = {
    key: ("boolean", default) for key, default in SG_CAPABILITY_TEST_OPTIONS
}
_IHM_ALLOWED: dict[str, Field] = {
    key: ("boolean", default) for key, default in IHM_CAPABILITY_TEST_OPTIONS
}
#: A hybrid entry's own wallbox, read behind its dongle: the leave for the
#: managed test and its cap, never *No inverter manages this wallbox* --
#: behind the inverter's dongle is on the inverter's bus.
_DONGLE_WALLBOX_ALLOWED: dict[str, Field] = {
    key: _WALLBOX_ALLOWED[key]
    for key in (CONF_CAPABILITY_TEST_WALLBOX, CONF_WALLBOX_MAX_AMPS)
}


#: The tests watched on so few devices that their switch says *experimental*
#: (in its label, `strings.json`): the clock on one firmware, the wallbox's
#: writes, whose first run left a wallbox disabled, and the iHomeManager's
#: charger mode, which no unit has run (`device-diagnosis/devices-wanted.md`).
EXPERIMENTAL = frozenset(
    {
        CONF_CAPABILITY_TEST_CLOCK,
        CONF_CAPABILITY_TEST_WALLBOX,
        CONF_CAPABILITY_TEST_IHM_CHARGER,
    }
)


def tests_dongle_wallbox(entry: SungrowConfigEntry) -> bool:
    """Whether this hybrid entry reads a wallbox behind its own dongle.

    Such a wallbox is on the inverter's bus, so the inverter manages it, and
    this entry may run the managed wallbox test itself, with its own leave:
    the test writes only the inverter at the entry's own unit and reads the
    wallbox, both on the session the entry already has
    (`wallbox_capability_test.managing_entry`). The only way to test a wallbox
    with no Modbus at its own address, as an AC011E-01 at unit 4 (#828).
    """
    if entry.data.get(CONF_KIND) is not None:
        return False
    runtime = getattr(entry, "runtime_data", None)
    return getattr(runtime, "wallbox", None) is not None


def step_of(entry: SungrowConfigEntry) -> str:
    """Return the options page whose texts name this entry's fields."""
    kind = entry.data.get(CONF_KIND)
    if kind == KIND_WALLBOX:
        return "wallbox"
    return "ihomemanager" if kind == KIND_IHOMEMANAGER else "init"


def switched_off(entry: SungrowConfigEntry) -> list[dict[str, Any]]:
    """Return the tests this entry's *Allowed tests* leave off, in their order.

    What a run would not do if it started now, so the Diagnosis tab and the
    finished notice can say a step was off rather than leave it as a quiet
    *readable*. Each with whether it is `EXPERIMENTAL`.
    """
    return [
        {"key": key, "experimental": key in EXPERIMENTAL}
        for key, (kind, default) in parts(entry)[TESTS].items()
        if kind == "boolean"
        and key.startswith("capability_test_")
        and not entry.options.get(key, default)
    ]


async def async_load_labels(hass: HomeAssistant) -> None:
    """Load the options page's texts, so `label` finds them without waiting."""
    for language in {hass.config.language, "en"}:
        await async_get_translations(hass, language, "options", [DOMAIN])


@callback
def label(hass: HomeAssistant, entry: SungrowConfigEntry, key: str) -> str:
    """Return a test's switch as *Allowed tests* words it, in the system language."""
    path = (
        f"component.{DOMAIN}.options.step.{step_of(entry)}"
        f".sections.capability_test.data.{key}"
    )
    for language in (hass.config.language, "en"):
        found = async_get_cached_translations(hass, language, "options", DOMAIN)
        if path in found:
            return found[path]
    return key


class Permissions(TypedDict):
    """The capability test's permissions, as the library's `Options` fields."""

    restart: bool
    enable_export_limit: bool
    cut_pv: bool
    charge_window: bool
    discharge_window: bool
    import_limit: bool
    ems_heartbeat: bool
    clock: bool


def permissions(options: Mapping[str, Any]) -> Permissions:
    """Return what part B has leave to do, from an entry's options."""

    def allowed(key: str) -> bool:
        return bool(options.get(key, capability_test_default(key)))

    return Permissions(
        restart=allowed(CONF_CAPABILITY_TEST_RESTART),
        enable_export_limit=allowed(CONF_CAPABILITY_TEST_EXPORT),
        cut_pv=allowed(CONF_CAPABILITY_TEST_PV_CUT),
        charge_window=allowed(CONF_CAPABILITY_TEST_CHARGE_WINDOW),
        discharge_window=allowed(CONF_CAPABILITY_TEST_DISCHARGE_WINDOW),
        import_limit=allowed(CONF_CAPABILITY_TEST_IMPORT_LIMIT),
        ems_heartbeat=allowed(CONF_CAPABILITY_TEST_EMS_HEARTBEAT),
        clock=allowed(CONF_CAPABILITY_TEST_CLOCK),
    )


def on_a_simulator(entry: Any) -> bool:
    """Whether this entry's device counts as the development simulator.

    By its placeholder serial or a loopback host (`sungrow_modbus.simulated`):
    a run against it is stamped, kept apart from runs against a device, and
    unlocks nothing. Erring towards True is the safe side.
    """
    return simulated.why(entry.unique_id, entry.data.get(CONF_HOST)) is not None


#: Read when a run starts and by nothing at setup: the wallbox's leave and cap
#: too, which an inverter entry with a wallbox behind its dongle holds.
RUN_OPTIONS = frozenset(
    {*_SAID, *_ALLOWED, *_SG_ALLOWED, *_IHM_ALLOWED, *_WALLBOX_ALLOWED}
)

#: What an extended test is refused without.
_REQUIRED = frozenset(key for key, _ in testimony.REQUIRED)

#: Where an answer ends, so a paste cannot fill the config entry's storage.
MAX_TEXT = 2000


def parts(entry: SungrowConfigEntry) -> dict[str, dict[str, Field]]:
    """Return the fields this entry has, by part; none where nothing is asked."""
    kind = entry.data.get(CONF_KIND)
    if kind == KIND_IHOMEMANAGER:
        return {ANSWERS: _IHM_SAID, TESTS: _IHM_ALLOWED}
    if kind in DIAGNOSIS_ONLY_KINDS:
        return {ANSWERS: {}, TESTS: {}}
    if kind == KIND_WALLBOX:
        return {ANSWERS: _WALLBOX_SAID, TESTS: _WALLBOX_ALLOWED}
    if kind == KIND_STRING_INVERTER:
        return {ANSWERS: _SAID, TESTS: _SG_ALLOWED}
    if tests_dongle_wallbox(entry):
        return {ANSWERS: _SAID, TESTS: {**_ALLOWED, **_DONGLE_WALLBOX_ALLOWED}}
    return {ANSWERS: _SAID, TESTS: _ALLOWED}


#: The unit an iHomeManager or a Logger answers on (`sungrow_modbus.discovery`).
_UNIT_247 = 247


def addresses(hass: HomeAssistant, entry: SungrowConfigEntry) -> list[dict[str, Any]]:
    """Return where this entry's devices answer, its own device first.

    Host, port, unit and whether inside TLS: the inverter (or the entry's
    wallbox, iHomeManager or Logger), then a wallbox or an EnergyBridge read
    through the same dongle, at the unit that answered, and a wallbox entry of
    its own that names this inverter as the one managing it, whose views the
    dashboard folds into this one's. A Site has none.

    For the owner's eyes only, behind `require_admin`: the results card takes
    the host out of what it shows, and a document carries it only where it is
    a LAN address (`document_privacy.lan_address`).
    """
    host = entry.data.get(CONF_HOST)
    if not host:
        return []
    kind = entry.data.get(CONF_KIND)
    port = entry.data.get(CONF_PORT, DEFAULT_PORT)
    tls = bool(entry.data.get(CONF_TLS, False))
    if kind == KIND_WALLBOX:
        return [_row("wallbox", host, WALLBOX_TLS_PORT, WALLBOX_TLS_UNIT, tls=True)]
    if kind in UNIT_247_KINDS:
        return [_row(kind, host, port, _UNIT_247, tls=tls)]
    if kind in DIAGNOSIS_ONLY_KINDS:
        return [_row(kind, host, port, entry.data.get(CONF_UNIT_ID), tls=tls)]
    rows = [_row("inverter", host, port, entry.data.get(CONF_UNIT_ID), tls=tls)]
    runtime = getattr(entry, "runtime_data", None)
    for device in ("wallbox", "energybridge"):
        if (coordinator := getattr(runtime, device, None)) is not None:
            rows.append(_row(device, host, port, coordinator.device.unit_id, tls=tls))
    for other in hass.config_entries.async_entries(DOMAIN):
        if (
            entry.unique_id
            and other.data.get(CONF_KIND) == KIND_WALLBOX
            and other.options.get(CONF_WALLBOX_MANAGED_BY) == entry.unique_id
        ):
            rows += addresses(hass, other)
    return rows


def _row(
    device: str, host: str, port: int, unit_id: int | None, *, tls: bool
) -> dict[str, Any]:
    return {
        "device": device,
        "host": host,
        "port": port,
        "unit_id": unit_id,
        "tls": tls,
    }


def view(hass: HomeAssistant, entry: SungrowConfigEntry) -> dict[str, Any]:
    """Return what the view shows: each field, what it holds and may hold.

    `missing` is what an extended test is refused without, and the entry whose
    answers those are: a managed wallbox's are its inverter's.
    """
    shown: dict[str, list[dict[str, Any]]] = {}
    for part, fields in parts(entry).items():
        rows = shown[part] = []
        for key, (kind, extra) in fields.items():
            fixed = kind in ("select", "number")
            row: dict[str, Any] = {
                "key": key,
                "kind": kind,
                "value": entry.options.get(key, None if fixed else extra),
            }
            if key in _REQUIRED:
                row["required"] = True
            if kind == "select":
                row["options"] = list(extra)
            if kind == "number":
                row["min"], row["max"] = extra
            rows.append(row)
    answering, missing = testimony.missing_keys(hass, entry)
    asked = parts(answering)[ANSWERS]
    return {
        "entry_id": entry.entry_id,
        "missing": {
            "entry_id": answering.entry_id,
            "title": answering.title,
            "keys": [key for key in missing if key in asked],
        },
        "step": step_of(entry),
        "running": entry.runtime_data.diagnosis.state.running,
        "addresses": addresses(hass, entry),
        **shown,
    }


def _valid(kind: str, extra: Any, value: Any) -> bool:
    """Whether a field of this kind may hold `value`; empty is taken apart."""
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "select":
        return value in extra
    if kind == "number":
        low, high = extra
        return (
            isinstance(value, int | float)
            and not isinstance(value, bool)
            and low <= value <= high
        )
    return isinstance(value, str) and len(value) <= MAX_TEXT


def changed(
    entry: SungrowConfigEntry, part: str, values: Mapping[str, Any]
) -> dict[str, Any]:
    """Return the options with `values` in, or raise `ValueError` naming the key.

    A part takes its own keys only: the answers are not behind the lock, so
    nothing that allows a test may be saved through them.
    """
    fields = parts(entry)[part]
    options = dict(entry.options)
    for key, value in values.items():
        if key not in fields:
            raise ValueError(key)
        kind, extra = fields[key]
        if value is None and kind in ("select", "number"):
            # An answer taken back.
            options.pop(key, None)
        elif _valid(kind, extra, value):
            options[key] = value
        else:
            raise ValueError(key)
    if options.get(CONF_WALLBOX_STANDALONE) and options.get(CONF_WALLBOX_MANAGED_BY):
        # Two answers that contradict each other, as in Configure.
        raise ValueError(CONF_WALLBOX_STANDALONE)
    return options
