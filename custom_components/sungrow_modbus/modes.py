"""The blueprints the integration ships, and the scripts made from them.

Home Assistant reads blueprints from its configuration folder alone, so the
files in `blueprints/` are copied there: when an administrator asks for it on
the dashboard's Controls view, never by an installation or an update. What
runs is a script of the owner's own (`doc/architecture.md`, *Goals*).

A digest of each file written is kept, which tells a file the owner changed
from one that is only old: an update refreshes the second and leaves the
first. A deleted one stays deleted until it is asked for again.
"""

from __future__ import annotations

from collections.abc import Callable
import hashlib
import logging
from pathlib import Path
from typing import Any

from homeassistant.components import automation, script
from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint import (
    BLUEPRINT_SCHEMA,
    Blueprint,
    DomainBlueprints,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.yaml import load_yaml_dict

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

DIRECTORY = Path(__file__).parent / "blueprints"
#: Where Home Assistant puts what is imported from this repository's address:
#: a script made from that copy is as good.
IMPORTED = "mkaiser"
#: Listed once, at import: Home Assistant imports in a thread, and `scripts`
#: is asked on the event loop, where listing a folder blocks.
SCRIPT_FILES = tuple(sorted(file.name for file in DIRECTORY.glob("script/*.yaml")))

STORE_KEY = f"{DOMAIN}.blueprints"
STORE_VERSION = 1

_COMPONENTS = {"automation": automation, "script": script}
_SCHEMAS: dict[str, Callable[[Any], Any]] = {
    "automation": AUTOMATION_BLUEPRINT_SCHEMA,
    "script": BLUEPRINT_SCHEMA,
}


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _store(hass: HomeAssistant) -> Store[dict[str, str]]:
    return Store(hass, STORE_VERSION, STORE_KEY)


def _shipped() -> dict[str, tuple[str, str, dict[str, Any]]]:
    """Read the shipped files: `<domain>/<path>` to domain, path and content."""
    return {
        f"{file.parent.name}/{DOMAIN}/{file.name}": (
            file.parent.name,
            f"{DOMAIN}/{file.name}",
            load_yaml_dict(file),
        )
        for file in sorted(DIRECTORY.glob("*/*.yaml"))
    }


def _read(blueprints: DomainBlueprints, path: str) -> str | None:
    """Return an installed file's text, or None where there is none."""
    try:
        return (blueprints.blueprint_folder / path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


@callback
def available(hass: HomeAssistant) -> bool:
    """Return whether scripts can be made here: `default_config` loads both."""
    return {"script", "config"} <= hass.config.components


async def _async_write(hass: HomeAssistant, *, missing: bool) -> None:
    """Write the missing files, or refresh the unchanged ones that are there."""
    store = _store(hass)
    written = await store.async_load() or {}
    if not missing and not written:
        return
    before = dict(written)
    for key, (domain, path, data) in (
        await hass.async_add_executor_job(_shipped)
    ).items():
        if domain not in hass.config.components:
            continue
        blueprints = _COMPONENTS[domain].async_get_blueprints(hass)
        there = await hass.async_add_executor_job(_read, blueprints, path)
        if there is None:
            if not missing:
                continue
        elif missing or written.get(key) != _digest(there):
            continue
        blueprint = Blueprint(
            data,
            path=path,
            expected_domain=domain,
            schema=_SCHEMAS[domain],
        )
        text = blueprint.yaml()
        if text != there:
            await blueprints.async_add_blueprint(
                blueprint, path, allow_override=there is not None
            )
            _LOGGER.info("Wrote the blueprint %s", key)
        written[key] = _digest(text)
    if written != before:
        await store.async_save(written)


async def async_install(hass: HomeAssistant) -> None:
    """Copy the blueprints that are not there, at an administrator's request."""
    await _async_write(hass, missing=True)


async def async_refresh(hass: HomeAssistant) -> None:
    """Bring files an earlier version wrote up to this one, unless changed."""
    try:
        await _async_write(hass, missing=False)
    except (OSError, HomeAssistantError) as err:
        # The old file still works, and is no reason to do without the inverter.
        _LOGGER.warning("Could not refresh the blueprints: %s", err)


@callback
def scripts(hass: HomeAssistant, device_id: str) -> list[dict[str, Any]]:
    """Return this device's scripts made from the shipped blueprints."""
    if "script" not in hass.config.components:
        return []
    found = []
    for name in SCRIPT_FILES:
        for folder in (DOMAIN, IMPORTED):
            for entity_id in script.scripts_with_blueprint(hass, f"{folder}/{name}"):
                entity = hass.data[script.DOMAIN].get_entity(entity_id)
                config = (entity and entity.raw_blueprint_inputs) or {}
                inputs = config.get("use_blueprint", {}).get("input", {})
                if inputs.get("inverter") == device_id:
                    found.append(
                        {
                            "entity_id": entity_id,
                            "id": entity.unique_id,
                            "blueprint": name.removesuffix(".yaml"),
                            "inputs": inputs,
                        }
                    )
    return found
