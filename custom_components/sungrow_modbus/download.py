"""Handing the finished diagnosis document to the person who ran it.

A config flow has no download button, which is most of why the diagnosis runs
from the device page. Home Assistant's own answer to "let the user save this
file" is an authenticated HTTP view plus a **signed path**: a URL carrying a
short-lived signature, so a plain link in a notification works without the
browser holding a token.

That is what `homeassistant.components.diagnostics` does for its own
download, and it is worth copying rather than inventing -- the alternative,
writing the document into `www/`, serves it to anyone who can reach Home
Assistant, forever, with no expiry and no authentication. The document
carries a stand-in serial rather than a real one, but it is still a
description of somebody's house.

So: the document stays in memory on the runner, this view serves it to an
admin or to a link Home Assistant signed itself, and the notification that
appears when a diagnosis finishes carries that link.
"""

from __future__ import annotations

import gzip
from http import HTTPStatus
import json
import logging
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from aiohttp import web

from homeassistant.components.http import (
    KEY_HASS,
    KEY_HASS_REFRESH_TOKEN_ID,
    KEY_HASS_USER,
    HomeAssistantView,
)
from homeassistant.components.http.auth import STORAGE_KEY, async_sign_path
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from sungrow_modbus.document_label import label_for
from sungrow_modbus.document_privacy import without_targets

if TYPE_CHECKING:
    from .coordinator import SungrowConfigEntry
    from .texts import Texts

from .const import DIAGNOSIS_FORM_URL, DOMAIN, LINK_VALID

_LOGGER = logging.getLogger(__name__)

URL = "/api/sungrow_modbus/diagnosis/{entry_id}"

#: Above this a document is served gzipped: a long recording (`recording.py`)
#: runs to megabytes, past what an issue attachment takes comfortably.
GZIP_ABOVE = 5 * 1024 * 1024


class DiagnosisDownloadView(HomeAssistantView):
    """Serve one entry's most recent diagnosis document as a file."""

    url = URL
    name = "api:sungrow_modbus:diagnosis"

    # `requires_auth` stays at its default, True, and the signature is what
    # satisfies it: Home Assistant's auth middleware validates the `authSig`
    # query parameter and marks the request authenticated before the view is
    # reached. Setting it False would make this an open endpoint that any
    # unauthenticated caller could read, signature or not -- which is the
    # opposite of the intent.
    #
    # Admin only, like core's diagnostics download, with one exception: a
    # link signed by a background task finishing a diagnosis, which
    # `async_sign_path` attributes to Home Assistant's content user (a
    # read-only system user) rather than to an admin. `@require_admin` would
    # reject that link, so `_allowed` lets it through by its refresh token.
    # A non-admin's own session, or a link a non-admin signed for themselves,
    # carries their token and gets 401: so does the link of a run a non-admin
    # started, which is signed for the user who pressed.

    async def get(self, request: web.Request, entry_id: str) -> web.Response:
        """Return the document, or say why there is none."""
        hass: HomeAssistant = request.app[KEY_HASS]
        if not _allowed(hass, request):
            return web.Response(status=HTTPStatus.UNAUTHORIZED)
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            return web.Response(status=HTTPStatus.NOT_FOUND)

        runtime = getattr(entry, "runtime_data", None)
        document = getattr(getattr(runtime, "diagnosis", None), "state", None)
        document = getattr(document, "document", None)
        if document is None:
            # Not an error: the ordinary state of an entry whose owner has
            # never pressed the button.
            return web.Response(
                status=HTTPStatus.NOT_FOUND,
                text="No diagnosis has been run on this entry yet.",
            )

        filename = _filename(document)
        # Off the event loop: days of a recording take seconds to write out.
        body, zipped = await hass.async_add_executor_job(_body, document)
        if zipped:
            return web.Response(
                body=body,
                content_type="application/gzip",
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}.gz"'
                },
            )
        return web.Response(
            body=body,
            content_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )


def _body(document: dict[str, Any]) -> tuple[bytes, bool]:
    """Return the document as JSON, and whether it is gzipped.

    A recording of days is: GitHub takes a .gz attachment, and the words of a
    dump compress tenfold.
    """
    body = json.dumps(without_targets(document), indent=2, sort_keys=False).encode()
    if len(body) > GZIP_ABOVE:
        return gzip.compress(body), True
    return body, False


def _allowed(hass: HomeAssistant, request: web.Request) -> bool:
    """Say whether an admin asks, or a link Home Assistant signed itself."""
    if request[KEY_HASS_USER].is_admin:
        return True
    content_token = hass.data.get(STORAGE_KEY)
    return (
        content_token is not None
        and request.get(KEY_HASS_REFRESH_TOKEN_ID) == content_token
    )


def _filename(document: dict[str, Any]) -> str:
    """Name the file the way this repository names a diagnosis.

    Not a naming scheme of its own, and that is the point: a document from this
    button and one from `device-diagnosis/scripts/python/sungrow_diagnosis.py`
    describe the same thing in the same format, so they should arrive under the
    same name. A maintainer receiving twenty of these sorts them together, and
    `device-diagnosis/` can take one without renaming it.

    `label_for` lives in the library so both producers derive it identically,
    and `tests/test_document_filenames.py` checks it against every
    diagnosis this repository has committed.

    The standalone diagnosis appends the address tail when a name is already
    taken by a different reading; nothing here does, because a download is
    one file and the collision it guards against is a directory's problem.
    A wallbox's, an iHomeManager's, a Logger's and an SG's document is its own
    kind, and `label_for` names each as the terminal names it.
    """
    return f"{label_for(document)}.json"


@callback
def async_download_url(hass: HomeAssistant, entry: SungrowConfigEntry) -> str:
    """Return a signed, time-limited URL for this entry's document."""
    return async_sign_path(
        hass,
        URL.format(entry_id=entry.entry_id),
        expiration=LINK_VALID,
    )


@callback
def diagnosis_form_url(hass: HomeAssistant, entry: SungrowConfigEntry) -> str:
    """Return the issue form with this device's model and firmware as the title.

    From the device page, which every kind of entry has one of. Nothing else
    goes into the address: no serial, no name its owner gave it. GitHub
    attaches no file from a link, so the owner still adds the document.
    """
    device = next(
        (
            device
            for device in dr.async_entries_for_config_entry(
                dr.async_get(hass), entry.entry_id
            )
            if device.via_device_id is None and device.model
        ),
        None,
    )
    if device is None:
        return DIAGNOSIS_FORM_URL
    title = ", ".join(filter(None, (device.model, device.sw_version)))
    return f"{DIAGNOSIS_FORM_URL}&title={quote(f'[Diagnosis] {title}', safe='')}"


@callback
def async_offer_text(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    texts: Texts,
    summary: str,
    *,
    never_expires: bool = True,
) -> str:
    """Return a finished document's notification: summary, signed link, where to send.

    Every runner's offer, so they cannot word the same link differently. The
    link is good for `LINK_VALID` and the text names the time it lapses;
    `never_expires` adds the route that does not, the device page's own
    **Download diagnostics**.
    """
    lapses = dt_util.now() + LINK_VALID
    # Raw HTML with `target`, not `[text](url)`. A markdown link renders as
    # a bare same-origin anchor, and the frontend's global click handler
    # swallows exactly those: it takes any anchor with no `target`, no
    # `download` and no `rel=external` whose origin matches the page, calls
    # preventDefault(), and hands the path to the client-side router.
    # `/api/...` is not a panel, so the router does nothing at all -- the
    # link looks dead while the endpoint is answering 200. `target` is also
    # the only one of those three escapes that survives Home Assistant's
    # markdown sanitiser, whose whitelist for an anchor is exactly
    # ("target", "href", "title").
    link = (
        f'<a href="{async_download_url(hass, entry)}" target="_blank">'
        f"{texts('notice_download')}</a>"
    )
    said = texts("notice_link", link=link, time=lapses.strftime("%H:%M"))
    if never_expires:
        said = f"{said} {texts('notice_never_expires')}"
    send = texts("notice_send", url=diagnosis_form_url(hass, entry))
    return f"{summary}\n\n{said}\n\n{send}"


@callback
def lapsed_text(
    hass: HomeAssistant,
    entry: SungrowConfigEntry,
    texts: Texts,
    summary: str,
    *,
    never_expires: bool = True,
) -> str:
    """Return the notification once its link has lapsed: the summary stays."""
    said = texts("notice_expired")
    if never_expires:
        said = f"{said} {texts('notice_never_expires')}"
    send = texts("notice_send", url=diagnosis_form_url(hass, entry))
    return f"{summary}\n\n{said}\n\n{send}"


@callback
def async_register(hass: HomeAssistant) -> None:
    """Register the view. Called from `async_setup`, which runs once.

    Home Assistant keeps views in a list and would happily hold several
    identical ones. `async_setup` runs once per Home Assistant, before any
    entry exists, so there is no second caller to defend against and no state
    to keep.
    """
    if getattr(hass, "http", None) is None:
        # `http` is a manifest dependency, so a real Home Assistant has set
        # it up before this runs. A test that drives setup against a bare
        # `hass` has not, and the diagnosis does not need a download link to be
        # tested -- so this declines rather than raising and taking the whole
        # integration down with it.
        _LOGGER.debug("No HTTP component; the diagnosis download link is unavailable")
        return
    hass.http.register_view(DiagnosisDownloadView())
