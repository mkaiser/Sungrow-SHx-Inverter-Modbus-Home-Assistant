"""The sentences built in code, in Home Assistant's system language.

The frontend translates a dialog's description, its errors and its abort
reasons into the user's profile language, but inserts a placeholder as it
is. So what a dialog states is said through those -- a translated error, an
abort reason, a step or issue of its own -- and its placeholders carry
values. What is built here is what cannot be: a notification, a device page
line, a select's row labels, and a block of a dialog whose description is
that block alone (`tests/test_flow_texts.py` holds that). Built here, the
block reads in one language, the system's (`hass.config.language`), the one
entity names follow too; a flow is not told the language of the browser
that opened it, and carries no user to ask.

Every sentence lives in `strings.json` under the selector key `flow_text`
(selector options are the one translatable table an integration can read
back), and the generator writes its German beside the rest.
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.translation import (
    async_get_cached_translations,
    async_get_translations,
)

from .const import DOMAIN

#: The selector key that holds them, and the prefix Home Assistant flattens
#: a translation to.
KEY = "flow_text"
PREFIX = f"component.{DOMAIN}.selector.{KEY}.options."


class Texts:
    """Look a sentence up by key and fill in its values."""

    def __init__(self, local: dict[str, str], english: dict[str, str]) -> None:
        """Hold both tables; English answers what a translation lacks."""
        self._local = local
        self._english = english

    def __call__(self, key: str, **values: object) -> str:
        """Return the sentence `key`, its `{placeholders}` filled from `values`.

        Raises `KeyError` for a key in neither table: a missing sentence is a
        bug to see in a test, not a blank to show a user.
        """
        text = self._local.get(PREFIX + key) or self._english[PREFIX + key]
        return text.format(**values) if values else text


async def async_texts(hass: HomeAssistant) -> Texts:
    """Return the sentences in Home Assistant's language, English beside them."""
    english = await async_get_translations(hass, "en", "selector", [DOMAIN])
    language = hass.config.language
    if language == "en":
        return Texts(english, english)
    local = await async_get_translations(hass, language, "selector", [DOMAIN])
    return Texts(local, english)


@callback
def async_cached_texts(hass: HomeAssistant) -> Texts:
    """Return the sentences without waiting, for a notification.

    From what Home Assistant holds already: `async_setup` loads it, and Home
    Assistant loads a language again when it changes.
    """
    return Texts(
        async_get_cached_translations(hass, hass.config.language, "selector", DOMAIN),
        async_get_cached_translations(hass, "en", "selector", DOMAIN),
    )
