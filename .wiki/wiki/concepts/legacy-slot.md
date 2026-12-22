---
type: concept
title: The legacy slot of a second inverter
tags: [migration, history, multi-inverter]
created: '2026-10-29'
---

# The legacy slot of a second inverter

The YAML ids are global and unprefixed, so only one device can hold them. The
YAML package's multi-inverter copy, `modbus_sungrow_multiple_inverters_<n>.yaml`,
appends ` inv <n>` to every name and `_inv_<n>` to every unique_id. It is
generated and committed on the YAML package's own branch, not here. Which physical
inverter was `inv 2` is something only the house knows, so the integration
**measures it rather than asking**. That file's
`sensor.sungrow_inverter_serial_inv_<n>` holds its inverter's serial as its
*state*, and an entry already knows the serial it is talking to.

The package's 2025 version (branch `archive/2025-legacy`) had one generated file for a second inverter
(its "second inverter experimental"), which appends ` 2` to the names and `_2` to the unique ids:
the slot `_2`.

`migration.async_resolve_legacy_slot` matches them: the live state first,
then the states the recorder kept. It returns `""` only when no numbered
slot (`_inv_<n>`) ever existed in the registry or the recorder, and only when
the recorder answered: a query that failed proves nothing, and is `None`.

Each of these rules, if broken, loses somebody's history:

- **`None` is not `""`.** No match means the question could not be answered.
  Reading it as the unsuffixed slot would silently hand a second inverter the
  first one's years of readings, and no later guess undoes that. So `None` is
  stored as `None`, `stored_legacy_slot` returns it, and a `None` entry
  claims no legacy ids. **An absent key on an entry that is on legacy ids is
  the unsuffixed slot**: the entry predates the slot, and those are the ids it
  claimed and holds. On any other entry, a diagnostics entry or one that never
  claimed, an absent key says nothing, and it is measured before legacy ids
  are offered: read as the unsuffixed slot, it could hand a second inverter
  the first one's history.
- **The slot is stored in `data` under `CONF_LEGACY_SLOT`**, because detection
  needs the YAML package installed, or its serial still in the recorder, and
  the migration's next instruction is to remove it. The claim at setup reads
  the stored slot and never re-derives it. Only the options flow measures
  again (`SungrowOptionsFlow._async_slot`), for a slot stored as `None` and for an
  absent one on an entry that is not on legacy ids (`tests/test_entity_id_switch.py`).
- **A slave has no claim to an unproven unsuffixed slot.** `""` from "no
  numbered slot ever existed" proves one plain file, not whose it was, and in a
  cluster it read the master. Setup and the options flow both refuse it to a
  slave unless a recorded serial says otherwise, whether or not the master has
  taken the ids (`tests/test_entity_id_switch.py`).
- **An id that ends in `_2` is no evidence of the slot `_2`.** The registry numbers an id the same way when two
  versions of the package give one name, in a house with one inverter. The unique ids (`sg_..._2`) are evidence. With
  the registry entries deleted it is how many: the file gave every id its twin, the registry a few, so the slot counts as
  having existed when more than half of the plain ids on record have one
  (`custom_components/sungrow_modbus/migration.py`, `tests/test_yaml_2025.py`).
- **The suffix goes on the name, not the id.** The YAML names the entity
  `Total DC power inv 2`, and Home Assistant slugifies that. Appending
  `_inv_2` to the finished id agrees today, and stops agreeing the first time
  a name contains something `slugify` treats differently.
- **The YAML serial is NUL-padded.** The sensor is `data_type: string` over ten
  registers, and core's modbus integration decodes the 20 bytes untrimmed, so an
  11-character serial is stored live and in the recorder with nine trailing NULs.
  Compared by equality it never matches, and every two-inverter house ends at
  `slot_unknown`. Both paths cut it as `words_text` cuts the integration's own
  serial; the recorder query narrows with `LIKE` and compares in Python
  (`migration._yaml_serial`, [issue 811](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/issues/811)).
- **The lookup uses platform `modbus`**, not `sensor`. The YAML reads the
  serial over Modbus, so `modbus` is what registered it. Getting this wrong
  costs nothing visible: it simply never matches, and a two-inverter house
  migrates as though it had one.

Held by `tests/test_legacy_slots.py`: four layouts (plain and 2; 1 and 2; 1, 2 and 3; the 2025 files), live, recorded and claimed, with the bare serial and the NUL-padded one.

See [adopting the legacy entity ids](legacy-id-adoption.md).
