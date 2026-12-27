"""Write a setting, read it back, and find out whether the scale is right.

The capability diagnosis answers *what is here*. It cannot answer *and does
writing to it work*, because every register it touches it only reads. This is
the other half: a bounded procedure that writes each control, reads it back on
two independent legs, watches what the inverter actually does while the sun is
up, puts everything back, and says what it found.

**The one idea the whole module turns on.** `NumberField.encode` and `decode`
share the same factor, so a factor-10 error in this library is *invisible* to a
readback through this library -- write 700 W, get 700 W back, whatever the
factor is. A test built only on `Component.write` plus a refresh is
tautological. So every value is checked on three legs:

* **A, plumbing** -- library write, library read. Did it land at all, at the
  right address, and did the device keep it.
* **B, scale** -- the raw register word, against `probes.py`'s `spec_units_per_count`,
  which is typed by hand from *Communication Protocol of Residential Hybrid
  Inverter* V1.1.11 and **never reads `field.scale`**. That independence is
  the entire point; a column derived from the thing under test proves nothing.
* **C, behaviour** -- what the inverter does with the engineering value. The
  only leg that can catch a firmware whose idea of the scale differs from the
  document's, because there the raw word is right and leg B is happy.

Nothing here talks to Home Assistant, opens a file, prints, or parses an
argument. It takes a `SungrowInverter`, a clock it can be lied to about, and a
progress callback; `device-diagnosis/scripts/python/sungrow_capability_test.py` and
the integration's `capability_test.py` are the two drivers that give it those.

**The rule that outranks every other rule in this package:** a restore is never
budgeted, never deadlined, and never skipped. Every early exit goes through it.
"""

from __future__ import annotations

from .choosing import (
    DECADE_OUT_OF_RANGE,
    ONE_SIDED_DOWN,
    TWO_SIDED,
    choose_probe,
    discharge_floor,
    export_cap,
    visibility,
)
from .engine import CapabilityTest, document, planned_steps
from .probes import (
    EMS_MODE,
    EXPORT_MODE,
    FORCE_DISCHARGE,
    FORCED_CMD,
    MODE_ON,
    NOT_PROBED,
    PROBES,
    PV_CUT,
    START_WORD_PROBE,
    Probe,
)
from .records import (
    BLOCK_SCHEMA,
    Clock,
    EffectResult,
    Guard,
    Options,
    Outcome,
    Progress,
    RealClock,
    RestoreResult,
    Sample,
    Snapshot,
)
from .restore import (
    RESTORE_AFTER_EXPORT_LIMIT,
    RESTORE_FIRST,
    restore_order,
    soc_pair_order,
)
from .states import (
    RUNNING_STATES_STOPPED,
    START_WORD,
    STOP_WORD,
    is_running,
    is_standby,
    is_starting,
    low_soc_standby,
)
from .thresholds import (
    CLAMP_TOLERANCE,
    DISCHARGE_SOC_FLOOR,
    DRIFT_ABS_W,
    DRIFT_FRACTION,
    EFFECT_FLOOR_W,
    FORCE_EXPORT_HEADROOM,
    FORCED_EFFECT_W,
    MIN_EXPORT_W,
    PV_CUT_SETTLE,
    PV_RECOVERY,
    RESTART_GENERATING_DEADLINE,
    RESTART_POLL,
    RESTART_RESEND_AFTER,
    RESTART_RUNNING_DEADLINE,
    RESTART_STOP_DEADLINE,
    RESTORE_ATTEMPTS,
    RESTORE_PAUSE,
    SAMPLE_INTERVAL,
    SNAPSHOT_PAUSE,
    STOP_BRACKET_W,
    WAIT_TICK,
    WINDOW,
)
from .verdicts import (
    CLAMPED,
    CODES,
    CONFIRMED,
    DEVICE,
    DROPPED,
    DRY_RUN_MEANS,
    EFFECT_SCALED,
    INCONCLUSIVE,
    LIBRARY,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    OUT_OF_TIME,
    REFUSED,
    SCALED,
    SEVERITY,
    SIGN_INVERTED,
    SKIPPED,
    SLOPE_WRONG,
    STOPPED,
    UNCHANGED,
    classify_ratio,
    mad,
    median,
)

__all__ = [
    "BLOCK_SCHEMA",
    "CLAMPED",
    "CLAMP_TOLERANCE",
    "CODES",
    "CONFIRMED",
    "DECADE_OUT_OF_RANGE",
    "DEVICE",
    "DISCHARGE_SOC_FLOOR",
    "DRIFT_ABS_W",
    "DRIFT_FRACTION",
    "DROPPED",
    "DRY_RUN_MEANS",
    "EFFECT_FLOOR_W",
    "EFFECT_SCALED",
    "EMS_MODE",
    "EXPORT_MODE",
    "FORCED_CMD",
    "FORCED_EFFECT_W",
    "FORCE_DISCHARGE",
    "FORCE_EXPORT_HEADROOM",
    "INCONCLUSIVE",
    "LIBRARY",
    "MATCH",
    "MIN_EXPORT_W",
    "MODE_ON",
    "NOT_PROBED",
    "NO_EFFECT",
    "OFF_BY",
    "ONE_SIDED_DOWN",
    "OUT_OF_TIME",
    "PROBES",
    "PV_CUT",
    "PV_CUT_SETTLE",
    "PV_RECOVERY",
    "REFUSED",
    "RESTART_GENERATING_DEADLINE",
    "RESTART_POLL",
    "RESTART_RESEND_AFTER",
    "RESTART_RUNNING_DEADLINE",
    "RESTART_STOP_DEADLINE",
    "RESTORE_AFTER_EXPORT_LIMIT",
    "RESTORE_ATTEMPTS",
    "RESTORE_FIRST",
    "RESTORE_PAUSE",
    "RUNNING_STATES_STOPPED",
    "SAMPLE_INTERVAL",
    "SCALED",
    "SEVERITY",
    "SIGN_INVERTED",
    "SKIPPED",
    "SLOPE_WRONG",
    "SNAPSHOT_PAUSE",
    "START_WORD",
    "START_WORD_PROBE",
    "STOPPED",
    "STOP_BRACKET_W",
    "STOP_WORD",
    "TWO_SIDED",
    "UNCHANGED",
    "WAIT_TICK",
    "WINDOW",
    "CapabilityTest",
    "Clock",
    "EffectResult",
    "Guard",
    "Options",
    "Outcome",
    "Probe",
    "Progress",
    "RealClock",
    "RestoreResult",
    "Sample",
    "Snapshot",
    "choose_probe",
    "classify_ratio",
    "discharge_floor",
    "document",
    "export_cap",
    "is_running",
    "is_standby",
    "is_starting",
    "low_soc_standby",
    "mad",
    "median",
    "planned_steps",
    "restore_order",
    "soc_pair_order",
    "visibility",
]
