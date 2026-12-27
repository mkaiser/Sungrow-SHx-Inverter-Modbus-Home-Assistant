"""How often auto repeat tries a check that does not settle: one rule.

The three ledgers (`capability_test/ledger.py` for the hybrid inverter,
`capability_test/documented_ledger.py` for the documented devices and
`wallbox/ledger.py`) each fold their own runs their own way, and each says
itself what counts as a try: a run in which the check ran against the device
and settled nothing, not one that skipped it for the moment. What they share
is here: how many tries, and what follows from them.

Without a limit a check that cannot settle is started for ever. At Omar's
SH10T through a WiNet-S, the forced charge and the forced-charging window
were refused with 0x04 on every run, which through a dongle settles nothing,
and were due again every 30 to 60 minutes for two days. At kev-wegn's
iHomeManager six runs each wrote 8031 again, refused every time, while they
waited on daylight for another check.
"""

from __future__ import annotations

#: A check tried this many times without settling is no longer waited for.
#: It stays in the document as it is, with its tries. Clearing the history,
#: a firmware change, or a new revision of the check starts the count again.
MAX_ATTEMPTS = 3


def spent(attempts: int) -> bool:
    """Whether a check was tried as often as auto repeat tries one."""
    return attempts >= MAX_ATTEMPTS


def waited_for(*, established: bool, attempts: int) -> bool:
    """Whether auto repeat still starts a run for a check."""
    return not established and not spent(attempts)
