"""Leg C of the timed windows: forced charging and the discharge schedules."""

from __future__ import annotations

from datetime import datetime
import logging

from modbus_connection import ModbusError

from ..clock import CLOCK_ADDRESS, CLOCK_WORDS, decode
from .base import refused
from .choosing import window_around, window_away
from .effects_bracket import BracketSteps
from .probes import (
    CHARGE_ENABLE,
    CHARGE_EVERY_DAY,
    CHARGE_WINDOW,
    DISCHARGE_WINDOW,
    MODE_ON,
)
from .records import EffectResult, row
from .thresholds import (
    CHARGE_WINDOW_AFTER,
    CHARGE_WINDOW_BEFORE,
    CHARGE_WINDOW_SOC_STEP,
    STOP_BRACKET_W,
    WINDOW_RECOVERY,
    WINDOW_SETTLE,
    WINDOW_START_W,
)
from .verdicts import INCONCLUSIVE, REFUSED

_LOGGER = logging.getLogger(__name__)


class ScheduleSteps(BracketSteps):
    """Write a window around the inverter's clock, or away from it, and watch."""

    # -- the timed windows ----------------------------------------------------

    async def _inverter_now(self) -> datetime | None:
        """Read the inverter's own clock, holding 5000-5005, or None."""
        try:
            words = await self.inverter.async_read_words(
                "holding", CLOCK_ADDRESS, CLOCK_WORDS
            )
        except (ModbusError, TimeoutError, OSError) as err:
            _LOGGER.debug("capability test: the inverter's clock did not read: %s", err)
            return None
        return decode(words)

    async def _charge_window_effect(self) -> list[EffectResult]:
        """Write a forced-charging window around now and watch a charge start.

        The schedule acts by itself at a time it names, which no readback can
        stand in for, so leg C alone: the battery's charge power, bracketed by
        the house before and after. The window is set against the inverter's
        own clock, the target a few percent above the battery so a charge has
        somewhere to go, and the enable is written last and undone first.
        Needs leave (`Options.charge_window`) and the schedule, and is skipped
        where the owner's own schedule is on, so it is never disturbed.

        The days word (33209) is written only where it does not already read 1,
        every day: every SH-T and an SH-RS refuse 0x06 there, which stopped the
        check before it wrote a time (T-155). Where it reads 1 it is written
        its own word instead, by 0x06 and, refused, by 0x10
        (`_days_write_answers`), which changes nothing either way. Refused by
        both, the check stops there: P067 refused the start hour (33210) as
        well, and the restore's writes of it, so a time written into a
        schedule that takes no Modbus write could only end the run in outcome
        5 on a register that most likely never changed (#786).
        """
        if self._skips("forced-charging window"):
            return []
        if not self.options.charge_window:
            return []
        if not self._snapshotted(CHARGE_WINDOW):
            self._note(
                "no charge window check: the forced-charging schedule "
                "did not answer or could not be read before the run"
            )
            return []
        if self.snapshot.raw[CHARGE_ENABLE.field] == MODE_ON:
            self._note(
                "no charge window check: the owner's forced-charging schedule "
                "is on, and this run does not overwrite it"
            )
            return []
        enable, days, *times, target_probe = CHARGE_WINDOW
        held_days = self.snapshot.raw.get(days.field)
        if held_days == CHARGE_EVERY_DAY and await self._days_write_answers(held_days):
            # A row and not a note: the device was asked and it answered. Over a
            # cable that settles the check; through a dongle it is a try, as in
            # `_bracket`, and auto repeat ends its tries.
            self._worst(3)
            return [
                row(
                    "forced-charging window",
                    REFUSED if self.direct is True else INCONCLUSIVE,
                    "the forced-charging days (33209) refused their own word by "
                    "0x06 and by 0x10, so no time was written: a refused write "
                    "cannot be put back with certainty",
                )
            ]
        soc = self.conditions.get("soc_percent")
        if soc is None:
            self._note(
                "no charge window check: the battery's state of charge did not read"
            )
            return []
        # A dongle's 0 for a register it does not forward is no ceiling.
        ceiling = float(self.snapshot.values.get("battery_max_soc") or 100.0)
        target = int(min(100.0, ceiling, float(soc) + CHARGE_WINDOW_SOC_STEP))
        if target < float(soc) + CHARGE_WINDOW_SOC_STEP / 2:
            self._note(
                "no charge window check: the battery is too full for a window "
                "to have anything to charge"
            )
            return []
        now = await self._inverter_now()
        window = (
            None
            if now is None
            else window_around(now, CHARGE_WINDOW_BEFORE, CHARGE_WINDOW_AFTER)
        )
        if now is None or window is None:
            self._note(
                "no charge window check: "
                + (
                    "the inverter's clock did not read"
                    if now is None
                    else "the window would cross midnight on the inverter's clock"
                )
            )
            return []
        self.conditions["inverter_clock"] = now.isoformat()
        if self._expired("effect"):
            return []
        # Looked at before anything is written: a battery charging near the
        # pack's ceiling -- from PV, at noon -- leaves a window no room to
        # start anything, and a window judged afterwards has already been
        # written. A battery charging well under its ceiling still can: at
        # mkaiser a window took 772 W to 4499 W.
        pack = self.snapshot.battery_ceiling
        if pack is not None:
            charging = self._charging(await self._one_sample()) or 0.0
            if pack - charging < WINDOW_START_W:
                self._note(
                    f"no charge window check: the battery already charges at "
                    f"{charging:.0f} W of its {pack:.0f} W, so a window would "
                    "have no room to start anything"
                )
                return []
        self._step("forced-charging window")
        start_hour, start_minute, end_hour, end_minute = window
        writes = (
            *(() if held_days == CHARGE_EVERY_DAY else ((days, CHARGE_EVERY_DAY),)),
            *zip(times, (start_hour, start_minute, end_hour, end_minute), strict=True),
            (target_probe, target),
            (enable, MODE_ON),
        )

        async def apply() -> str | None:
            for probe, value in writes:
                if (failure := await self._write(probe, value)) is not None:
                    return failure
            return None

        async def undo() -> None:
            await self._write(enable, self.snapshot.raw[enable.field])

        return [
            await self._bracket(
                "forced-charging window",
                self._charging,
                "battery charge power",
                None,
                apply,
                undo,
                setpoint=False,
                expect_start=True,
                settle=WINDOW_SETTLE,
                recovery=WINDOW_RECOVERY,
            )
        ]

    async def _days_write_answers(self, word: int) -> bool:
        """Write the forced-charging days (33209) its own word, and record the answer.

        By 0x06 first, and where that is refused by 0x10, one word: whether
        the SH-T refuses the register or the function code (T-155). The word
        is the one the snapshot found, so a write taken leaves it as it was and
        the restore does not write it back (`Snapshot.moved`); one word cannot
        be taken in part, as a refused block can be on P020. Recorded in
        `conditions.forced_charging_days_write`: taken, refused with the
        exception, or not answered, which says nothing about the register.
        Returns whether both function codes refused it.
        """
        if self.options.dry_run or self._expired("effect"):
            return False
        days = CHARGE_WINDOW[1]
        answers: dict[str, str | int] = {"word": word}
        failure = await self._write_word(days, word)
        if failure is None:
            answers["0x06"] = "taken"
        else:
            said = "refused" if failure == REFUSED else "not answered"
            answers["0x06"] = f"{said}: {self._word_error}"
        resolved = self.inverter.component(days.component).resolved_fields.get(
            days.field
        )
        if failure == REFUSED and resolved is not None and resolved.count == 1:
            try:
                await self.inverter.async_write_block(resolved.address, [word])
            except (ModbusError, TimeoutError, OSError) as err:
                said = "refused" if refused(err) else "not answered"
                answers["0x10"] = f"{said}: {type(err).__name__}: {err}"
            else:
                answers["0x10"] = "taken"
        self.conditions["forced_charging_days_write"] = answers
        return all(
            str(answers.get(code, "")).startswith("refused")
            for code in ("0x06", "0x10")
        )

    async def _discharge_window_effect(self) -> list[EffectResult]:
        """Move every discharge window away from now and watch discharge stop.

        Registers outside Sungrow's document (#785), so this is the write that
        would let the integration offer them as controls: whether the battery,
        discharging into the house, stops when no window covers now and starts
        again when they are put back. Every window on both days is moved,
        because which day's applies is the inverter's call, and all of them go
        back by their snapshot words. Needs leave (`Options.discharge_window`),
        the schedule, and a battery discharging enough for a stop to show.
        """
        if self._skips("discharge windows away from now"):
            return []
        if not self.options.discharge_window:
            return []
        if not self._snapshotted(DISCHARGE_WINDOW):
            self._note(
                "no discharge window check: the discharge schedules did not "
                "answer or could not be read before the run"
            )
            return []
        sample = await self._one_sample()
        discharging = self._discharging(sample) or 0.0
        if discharging < STOP_BRACKET_W:
            self._note(
                f"no discharge window check: the battery was discharging "
                f"{discharging:.0f} W, under the {STOP_BRACKET_W:.0f} W a stop "
                "needs to be told from the house"
            )
            return []
        now = await self._inverter_now()
        if now is None:
            self._note("no discharge window check: the inverter's clock did not read")
            return []
        self.conditions["inverter_clock"] = now.isoformat()
        if self._expired("effect"):
            return []
        self._step("discharge windows moved away from now")
        away = window_away(now)
        writes = [
            (probe, away[index % 4]) for index, probe in enumerate(DISCHARGE_WINDOW)
        ]

        async def apply() -> str | None:
            for probe, value in writes:
                if (failure := await self._write(probe, value)) is not None:
                    return failure
            return None

        async def undo() -> None:
            for probe in DISCHARGE_WINDOW:
                await self._write(probe, self.snapshot.raw[probe.field])

        return [
            await self._bracket(
                "discharge windows away from now",
                self._discharging,
                "battery discharge power",
                None,
                apply,
                undo,
                setpoint=False,
                expect_stop=True,
                settle=WINDOW_SETTLE,
                recovery=WINDOW_RECOVERY,
            )
        ]
