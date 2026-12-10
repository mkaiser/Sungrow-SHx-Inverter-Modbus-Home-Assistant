"""The YAML package's entity-id question, as the setup and options flows put it.

Asked at setup (`config_flow.async_step_entity_ids`) and when a diagnostics
entry is promoted (`options_flow.async_step_promote`), and the same both times:
it decides which entity ids years of recorder history attach to
(`doc/integration_migration.md`). The callers settle what differs -- an SG
has no history in the package, and a slot that cannot be determined gets its
own page -- and this asks the rest.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import HomeAssistant
from homeassistant.util import slugify

from .config_flow_schemas import _entity_ids_schema
from .const import CONF_ENTITY_IDS, ENTITY_IDS_MIGRATE, ENTITY_IDS_NEW
from .migration import (
    async_legacy_ids_known,
    async_legacy_ids_live,
    async_legacy_ids_with_history,
)
from .texts import Texts, async_texts


async def flow_texts(flow: ConfigFlow | OptionsFlow) -> Texts:
    """Return the flow's sentences, fetched once per flow (`texts.py`)."""
    texts: Texts | None = getattr(flow, "_texts_cache", None)
    if texts is None:
        texts = await async_texts(flow.hass)
        setattr(flow, "_texts_cache", texts)  # noqa: B010 -- not a declared attribute
    return texts


async def async_legacy_ids(hass: HomeAssistant, slot: str) -> set[str]:
    """Return the YAML package's ids in `slot`, from the registry or the recorder.

    The registry is the good evidence, but not the only evidence.
    cleanup_entities.md has told users for years to delete the orphaned
    entries a removed YAML platform leaves behind, and the recorder keeps
    their rows regardless. Asking it as well is what stops those users being
    handed new ids and a stranded history without ever being offered the
    choice.
    """
    return async_legacy_ids_known(hass, slot) or await async_legacy_ids_with_history(
        hass, slot
    )


def entity_ids_placeholders(
    known: set[str], live: set[str], name: str, sure: bool, texts: Texts
) -> dict[str, str]:
    """Fill the id question's description: how many, one example of each, and why.

    The status is one of two states, both stated as facts about this
    instance right now rather than as instructions: "it is still running"
    lands where "it must be removed first" did not.
    """
    return {
        "count": str(len(known)),
        "example": min(known),
        "new_example": f"sensor.{slugify(name)}_total_pv_input_power",
        "status": (
            texts("package_loaded", live=len(live))
            if live
            else texts("package_not_loaded")
        )
        + ("" if sure else "\n\n" + texts("ids_whose")),
    }


async def async_ask_entity_ids(
    flow: ConfigFlow | OptionsFlow,
    *,
    step_id: str,
    slot: str,
    name: str,
    suggest: bool = True,
    user_input: dict[str, Any] | None,
) -> str | ConfigFlowResult:
    """Return the id style chosen, or the form that asks for it.

    Device-scoped ids where the slot has nothing to take over: a user who
    never ran `modbus_sungrow.yaml` has no history to preserve and is not
    shown a question about a package they have never heard of.

    Adopting the package's ids is refused while the package is still loaded:
    adoption needs the id free in the state machine as well as in the
    registry, or the registry silently hands out `sensor.total_dc_power_2`
    and the history is orphaned. Checked before the question is asked, so the
    page says what is true on this instance now, and the default is the one
    answer that can work. `suggest` False leaves the choice open, where the
    ids may be another inverter's.
    """
    known = await async_legacy_ids(flow.hass, slot)
    if not known:
        return ENTITY_IDS_NEW
    live = async_legacy_ids_live(flow.hass, slot)
    errors: dict[str, str] = {}
    if user_input is not None:
        choice = str(user_input[CONF_ENTITY_IDS])
        if choice == ENTITY_IDS_MIGRATE and live:
            errors["base"] = "legacy_package_still_loaded"
        else:
            return choice
    return flow.async_show_form(
        step_id=step_id,
        data_schema=_entity_ids_schema(
            ENTITY_IDS_NEW if live else ENTITY_IDS_MIGRATE if suggest else None
        ),
        errors=errors,
        description_placeholders=entity_ids_placeholders(
            known, live, name, suggest, await flow_texts(flow)
        ),
    )
