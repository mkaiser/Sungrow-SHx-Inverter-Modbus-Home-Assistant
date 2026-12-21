"""The diagnosis and capability test of a wallbox that is an entry of its own.

A wallbox at its own address (TLS, port 516, unit 248) has no inverter beside
it, but the same tests an inverter entry runs on its wallbox: the procedure in
`sungrow_modbus.wallbox.capability_test`, the port, snapshot and ledger in
`wallbox_capability_test.py`, the plausibility of its readings, and auto
repeat. All of that lives on the inverter's `DiagnosisRunner`, which reaches
the wallbox through `runtime_data.wallbox` -- so this runner *is* one, with
only the parts that assume an inverter replaced:

- **the read** is the wallbox's own document (`device_diagnosis.wallbox_builder`),
  the one `wallbox_direct.py` writes, rather than the inverter's;
- **an extended run** reads, then runs the wallbox's checks: the leave and
  the cap are this entry's options. Without the leave it reads only, and says so;
- **the ledger and the plausibility** loaded at setup are the wallbox's alone;
- **auto repeat** asks only the wallbox's ledger (`inverter_tests` is False).

Nothing writes at setup: a snapshot a run left is logged, and put back first
by the next run, which is an explicit act with leave.
"""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
from sungrow_modbus.capability_test import ledger as inverter_ledger
from sungrow_modbus.wallbox import (
    ledger as wallbox_ledger,
    plausibility as wallbox_plausibility,
)
from sungrow_modbus.wallbox.management import MANAGED

from . import recording, wallbox_manager
from .const import (
    CONF_WALLBOX_MANAGED_BY,
    DIAGNOSIS_ISSUE_URL,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    LINK_VALID,
)
from .continuous import WALLBOX_ALONE_INTERVAL
from .coordinator import SungrowConfigEntry
from .device_diagnosis import _fields, wallbox_builder, wallbox_summary
from .diagnosis import DiagnosisRunner, polled_load
from .texts import async_cached_texts
from .wallbox_capability_test import (
    async_ledger_clear,
    async_ledger_runs,
    async_plausibility_load,
    check_options,
    consented,
    firmware_of,
    managing_entry,
)
from .write_owner import holder

_LOGGER = logging.getLogger(__name__)


class WallboxDiagnosisRunner(DiagnosisRunner):
    """The inverter's runner, pointed at a wallbox with no inverter beside it."""

    inverter_tests = False
    wallbox_interval = WALLBOX_ALONE_INTERVAL

    def __init__(self, hass: HomeAssistant, entry: SungrowConfigEntry) -> None:
        """Prepare a runner. Nothing runs until `async_start`."""
        super().__init__(hass, entry)
        self._build = wallbox_builder(entry)
        #: Whether the run in flight was asked to test and had no leave.
        self._no_leave = False
        #: The kept runs, oldest first, for the status sensor's count and log.
        self._wallbox_runs: list[dict[str, Any]] = []

    def attach_kept(self, document: dict[str, Any]) -> None:
        """Put the kept capability test and readings' checks into a document.

        Both outlive the run that measured them -- the ledger and the
        plausibility store are loaded at setup -- so a document built later
        carries them too, and a download is the same document the run
        offered.
        """
        if self._wallbox_folded is not None:
            document["wallbox_capability_test"] = wallbox_ledger.document(
                self._wallbox_folded, check_options(self.entry, self.hass)
            )
        if self.wallbox_plausibility.observations:
            document["wallbox_plausibility"] = self.wallbox_plausibility.document()

    async def async_read_document(self) -> dict[str, Any]:
        """Read the wallbox now and return its document, with what is kept.

        What the diagnostics download asks for, so that it never depends on a
        run having happened in this session: `DiagnosisState.document` is held
        in memory and a restart empties it, and an upgrade is a restart. The
        inverter's download builds its document the same way
        (`diagnosis_document.async_build`); this is the wallbox's. Polling is
        held off meanwhile, as a run holds it: the wallbox's TLS port is easily
        lost.
        """
        async with self.entry.runtime_data.async_paused():
            document = await self._build(lambda fraction, step: None)
        self.attach_kept(document)
        return document

    @property
    def tests(self) -> dict[str, Any] | None:
        """The wallbox's kept runs and its readings' checks, counted together.

        `runs` in the shape the status sensor reads (`ledger.run_lines`): the
        wallbox's fold counts its runs, and an inverter entry's runs are a list.
        """
        shown = inverter_ledger.with_plausibility(None, self._wallbox_rows())
        if shown is not None and self._wallbox_runs:
            shown["runs"] = [_run_line(run) for run in self._wallbox_runs]
        return shown

    @property
    def house_load_known(self) -> bool:
        """Whether an inverter entry here manages this wallbox, and has its load.

        Named in the options counts before that entry has loaded, so the check
        does not come and go with it.
        """
        return (
            bool(self.entry.options.get(CONF_WALLBOX_MANAGED_BY))
            or managing_entry(self.hass, self.entry) is not None
        )

    def _house_load(self) -> float | None:
        """Return the managing inverter's load, while that entry polls it.

        None while its polling is held, by either entry's run, or failed: a
        load of minutes ago beside a power of now would be a false step.
        """
        inverter = managing_entry(self.hass, self.entry)
        if inverter is None:
            return None
        runtime = inverter.runtime_data
        if holder(runtime) is not None or runtime.diagnosis.state.running:
            return None
        coordinator = runtime.inverter_coordinator
        if not coordinator.last_update_success:
            return None
        return polled_load(coordinator.device)

    def wallbox_management_view(self) -> dict[str, Any]:
        """Say managed where an inverter entry here manages it, not inferred.

        In user-defined mode the setting stands at the owner's current, so the
        inference would read a managed wallbox as standalone.
        """
        view = super().wallbox_management_view()
        if managing_entry(self.hass, self.entry) is not None:
            view["management"] = MANAGED
            view["management_detail"] = "an inverter entry here manages it"
        found = wallbox_manager.finding(self.hass, self.entry)
        if found is not None and (
            found.state == wallbox_manager.DETACHED or view["management"] != MANAGED
        ):
            view["management"] = found.state
            view["management_detail"] = found.detail
        return view

    async def _async_wallbox_test(self) -> dict[str, Any]:
        """Run the wallbox's checks as the inverter's runner does, and keep the runs."""
        block = await super()._async_wallbox_test()
        self._wallbox_runs = await async_ledger_runs(
            self.hass, self.entry, firmware_of(self._wallbox_device())
        )
        return block

    async def _async_run(self, capability_test: bool = False) -> None:
        """Read the wallbox, then, with leave, run its checks; end in a state."""
        self._no_leave = capability_test and not consented(self.entry)
        test = capability_test and not self._no_leave
        share = 0.3 if test else 1.0
        try:
            async with self.entry.runtime_data.async_paused():
                document = await self._build(
                    lambda fraction, step: self._on_progress(fraction * share, step)
                )
                if test:
                    await self._async_wallbox_test()
                self.attach_kept(document)
                await recording.async_attach(document, self.entry)
        except Exception as err:  # a button press must not crash the loop
            _LOGGER.exception("Diagnosis failed for %s", self.entry.title)
            self._set(
                running=False,
                step=None,
                fraction=None,
                finished=dt_util.now(),
                error=f"{type(err).__name__}: {err}",
                part=None,
            )
            return
        coordinator = self.entry.runtime_data.wallbox
        if test and coordinator is not None:
            # Polling was held off for minutes, and the run changed settings
            # and put them back: show what the wallbox holds now.
            await coordinator.async_refresh()
        self._set(
            running=False,
            fraction=1.0,
            step=None,
            finished=dt_util.now(),
            fields_read=_fields(document),
            error=None,
            document=document,
            part=None,
            stopped=self._stop_requested,
        )
        try:
            self._async_offer_the_document(document)
        except Exception:  # the run succeeded; losing its notice must not fail it
            _LOGGER.exception(
                "The diagnosis for %s finished but could not be announced",
                self.entry.title,
            )

    def _summary(self, document: dict[str, Any]) -> str:
        """Say what the document holds: the read, the tests, a missing leave."""
        texts = async_cached_texts(self.hass)
        lines = [wallbox_summary(document)]
        block = document.get("wallbox_capability_test")
        if isinstance(block, dict):
            runs = block.get("runs")
            count = len(runs) if isinstance(runs, list) else runs
            lines.append(f"- {texts('notice_wallbox_runs', count=count or 0)}")
        if self._no_leave:
            lines.append(f"- {texts('notice_wallbox_no_leave')}")
        return "\n".join(lines)

    @callback
    def _async_offer_the_document(self, document: dict[str, Any]) -> None:
        """Offer the wallbox's document, as the inverter's runner offers its own."""
        from .download import async_download_url

        url = async_download_url(self.hass, self.entry)
        lapses = dt_util.now() + LINK_VALID
        texts = async_cached_texts(self.hass)
        # Raw HTML with `target`: `DiagnosisRunner._async_offer_the_document`
        # says why a markdown link does nothing here.
        link = f'<a href="{url}" target="_blank">{texts("notice_download")}</a>'
        persistent_notification.async_create(
            self.hass,
            f"{self._summary(document)}\n\n"
            f"{texts('notice_link', link=link, time=lapses.strftime('%H:%M'))} "
            f"{texts('notice_never_expires')}\n\n"
            f"{texts('notice_send', url=DIAGNOSIS_ISSUE_URL)}",
            title=self._finished_title(texts),
            notification_id=self._notification_id,
        )
        self._lapsed = async_call_later(self.hass, LINK_VALID, self._async_mark_lapsed)

    @callback
    def _async_mark_lapsed(self, _now: Any) -> None:
        """Say the link died, keeping the summary."""
        self._lapsed = None
        document = self.state.document
        if document is None:
            return
        texts = async_cached_texts(self.hass)
        persistent_notification.async_create(
            self.hass,
            f"{self._summary(document)}\n\n"
            f"{texts('notice_expired')} {texts('notice_never_expires')}\n\n"
            f"{texts('notice_send', url=DIAGNOSIS_ISSUE_URL)}",
            title=texts("notice_title_finished", title=self.entry.title),
            notification_id=self._notification_id,
        )

    @callback
    def async_announce_start(self, mode: str) -> None:
        """Say what was started, in the wallbox's words."""
        texts = async_cached_texts(self.hass)
        refused = texts("notice_wallbox_no_leave")
        if mode == DIAGNOSIS_MODE_READ_ONLY:
            what = texts("notice_start_read_only")
        elif mode == DIAGNOSIS_MODE_EXTENDED:
            what = (
                texts("notice_wallbox_extended")
                if consented(self.entry)
                else f"{texts('notice_wallbox_running')} {refused}"
            )
        else:
            what = (
                texts("notice_wallbox_auto_repeat")
                if consented(self.entry)
                else f"{texts('notice_wallbox_nothing')} {refused}"
            )
        if mode != DIAGNOSIS_MODE_READ_ONLY and consented(self.entry):
            found = wallbox_manager.finding(self.hass, self.entry)
            if warned := wallbox_manager.warning(texts, found):
                what = f"{what}\n\n{warned}"
        persistent_notification.async_create(
            self.hass,
            f"{what}\n\n{texts('notice_wallbox_background')}",
            title=texts("notice_title_started", title=self.entry.title),
            notification_id=self._notification_id,
        )

    async def async_load_ledger(self) -> None:
        """Fold the wallbox's kept runs and readings for its firmware."""
        firmware = firmware_of(self._wallbox_device())
        runs = await async_ledger_runs(self.hass, self.entry, firmware)
        self._wallbox_runs = runs
        self._wallbox_folded = wallbox_ledger.fold(runs) if runs else None
        self._wallbox_firmware, state = await async_plausibility_load(
            self.hass, self.entry, firmware
        )
        self.wallbox_plausibility = wallbox_plausibility.WallboxPlausibility.from_dict(
            state
        )
        await self._async_warn_wallbox_leftover()
        # The wallbox's readings are watched on the same always-on timer as an
        # inverter's, and for the same reason: observing writes nothing, so it
        # does not wait on the leave to write. Auto repeat (`continuous.py`)
        # does not observe, so without this a wallbox entry would accumulate
        # nothing and its auto repeat would conclude there was nothing left
        # to answer.
        self._async_start_observing()
        self.async_notify()

    async def async_clear_ledger(self) -> None:
        """Forget the wallbox's kept runs. Its readings' evidence stays.

        The same split as an inverter entry's, for the same reason
        (`diagnosis.DiagnosisRunner.async_clear_ledger`): a wallbox's
        readings checks wait for a car to charge, so what they have gathered
        can be days old and is not worth throwing away with a run.
        """
        await async_ledger_clear(self.hass, self.entry)
        self._wallbox_folded = None
        self._wallbox_runs = []
        self._set(part=None)

    async def async_clear_readings(self) -> None:
        """Forget what the wallbox's readings checks have gathered."""
        await self._wallbox_plausibility_save.async_remove()
        self.wallbox_plausibility = wallbox_plausibility.WallboxPlausibility()
        self.async_notify()


def _run_line(run: dict[str, Any]) -> dict[str, Any]:
    """Return one kept wallbox run as a row of the status sensor's log."""
    guard = (run.get("conditions") or {}).get("guard")
    steps = run.get("steps") or []
    means = (
        f"refused: {guard}"
        if guard
        else f"{len(steps)} step(s), exit {run.get('code')}"
    )
    return {"read_at": run.get("read_at"), "outcome_means": means}
