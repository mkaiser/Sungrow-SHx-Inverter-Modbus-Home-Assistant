# T106 - User-visible texts that the code contradicts

In `strings.json` and `german_texts.json`:

- the sweep's "2181 addresses across sixteen bands" (2197 in eighteen);
- the capability test permissions' "off by default" (all six default on);
- start and stop's "admin rights are required" (a per-entry option);
- `wallbox_max_amps`'s "an offer below the 6 A minimum";
- the unused `{devices_mode}` placeholder and the `devices_mode_not_offered` abort.

Then `make gen`, and a test that finds `sum(count)` and `len(DUMP_BANDS)` in the sweep text in both languages.

Proposed wording:

- "sweeps 2197 addresses across eighteen bands" / "2197 Adressen in achtzehn Bereichen";
- `add_devices` ending at "then creates them.", and the abort removed;
- `run_capability_test`: "What it may do -- the restart, the export limit, the PV cut and the rest -- is set in the
  integration's options, each allowed until it is switched off there.";
- start and stop: "only an administrator may call this unless the integration's options allow every user";
- `wallbox_max_amps`'s waiting checks: "an offer above the rating, and the silence test".

Needs: the maintainer's leave to edit those keys in `strings.json`, the one place their English lives.

## Status

- 2026-11-28: moved here from `Todo.md`'s entry; nothing started.
