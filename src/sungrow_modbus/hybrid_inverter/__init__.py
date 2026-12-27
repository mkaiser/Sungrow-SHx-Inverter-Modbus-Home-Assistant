"""The inverter: its register map, its device object, and what follows from them.

One map for every model (`registers`, with the start/stop block in
`components` and the managed wallbox's words in `ev_charger`); what a given
machine answers of it is decided in `capabilities`, and the values the YAML
package computed with templates are in `derived`, `smoothing` and
`daily_cycle`. `faults` names the bits of the fault and alarm words, `layout`
records which registers must be read on their own, `grid_day` keeps the day's
import and export over a restart, and `export_scale` asks a firmware how it
writes 13074.
"""

from .device import SungrowInverter

__all__ = ["SungrowInverter"]
