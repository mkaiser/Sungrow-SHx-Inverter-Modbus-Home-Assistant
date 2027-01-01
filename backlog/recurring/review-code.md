---
id: doc-004
title: Code review units
type: other
created_date: '2026-11-30T16:45:00Z'
---

# Code review: units, checklist, traps

The project data of the skill copier-agent-workflow-review-code: one unit a round, the oldest *Last executed*
first. Generated files are never reviewed by hand; their generator is (AGENTS.md, *Do not
hand-edit*).

## Units

| Unit | Paths | Last executed |
|---|---|---|
| Hybrid inverter map | `src/sungrow_modbus/hybrid_inverter/` | 2026-12-27 |
| Capability test: running it | `src/sungrow_modbus/capability_test/` `probes.py`, `thresholds.py`, `states.py`, `verdicts.py`, `choosing.py`, `records.py`, `engine.py`, `base.py`, `preflight.py`, `restore.py`, `writepath.py`, `readback.py`, `unlock.py`, `clock_steps.py`, `__init__.py` | 2026-12-27 |
| Capability test: judging it | `src/sungrow_modbus/capability_test/` `effects*.py`, `plausibility*.py`, `documented.py`, `documented_ledger.py`, `ledger.py`, `labels.py`, `results.py`, `coverage.py` | 2026-12-27 |
| Other devices | `src/sungrow_modbus/` `battery/`, `wallbox/`, `string_inverter/`, `ihomemanager/`, `logger/`, `energybridge/`, `micro_inverter/`, `cards/` | 2026-12-27 |
| Library core | `src/sungrow_modbus/*.py` | 2026-12-27 |
| Integration: setup and flows | `custom_components/sungrow_modbus/` `__init__.py`, `entry_*.py`, `coordinator.py`, `config_flow*.py`, `options_flow*.py`, `migration.py`, `flow_entity_ids.py`, `const.py`, `route.py`, `network_records.py`, `mac.py`, `former_yaml.py`, `kept_firmware.py`, `lazy_save.py`, `seen_trackers.py`, `silent_blocks.py`, `silent_units.py`, `subdevice_retry.py`, `split_history.py` | 2026-12-27 |
| Integration: entities | `custom_components/sungrow_modbus/` `entity.py`, the platforms (`sensor.py`, `number.py`, `switch.py`, `select.py`, `time.py`, `button.py`, `binary_sensor.py`), `write_owner.py`, `continuous.py`, `external.py`, `cluster.py`, `site.py`, `energy_sums.py`, `grid_day.py`, `modes.py` with `blueprints/`, the hand-written `*_descriptions.py` | 2026-12-27 |
| Integration: diagnosis and capability test | `custom_components/sungrow_modbus/` `diagnosis*.py`, `device_diagnosis.py`, `diagnostics.py`, `download.py`, `recording.py`, `capability_test.py`, `documented_capability_test.py`, `documented_runs.py`, `wallbox_*.py`, `testimony.py`, `repairs.py`, `services.py` with `services.yaml`, `websocket.py`, `dashboard.py`, `texts.py`, `links.py`, `ihomemanager.py`, `site_diagnosis.py`, `id_changes.py`, `interactive_diagnosis.py`, `inverter_clock.py` | 2026-12-27 |
| Integration: frontend | `custom_components/sungrow_modbus/frontend/*.js`: read in full by no round yet (the round of 2026-12-27 read `run.js`, `settings.js`, `shared.js`, `tests.js` and grepped the rest) | never |
| Diagnosis scripts | `device-diagnosis/scripts/` | 2026-12-27 |
| Generators and helpers | `scripts/generate/`, `scripts/helpers/` | 2026-12-27 |
| Dev, release and CI | `scripts/dev/`, `scripts/release/`, `Makefile`, `.github/workflows/`, `.githooks/`, `.devcontainer/` | 2026-12-27 |
| Tests | `tests/`: what a test really proves, duplicates, tests that read a source file by name | 2026-12-27 |

## Checklist, per file

- The rules of AGENTS.md, *The rules*, each against the code it covers: read the rule's page
  before judging code that relies on it.
- A test fixture raises the real exception type; a probe's `None` never reads as `False`.
- A busy answer (exception 0x06) is neither a refusal nor a finding.
- A restore or cleanup is gated on what was touched, not on what answered: a write whose
  answer was lost may have landed.
- Every failure path cleans up as the normal one does: `try/finally` around writes; nothing
  swallows `asyncio.CancelledError`; Ctrl+C, unload and timeouts still reach the restore.
- Async: no blocking I/O on the event loop (file reads, `time.sleep`, a synchronous client);
  every coroutine awaited; a background task is tied to its entry
  (`entry.async_create_background_task`, `async_on_unload`) so unload cancels it; no
  read-modify-write of shared state across an `await` outside the write interlock.
- Every `except` names what it expects; one that passes silently says why in a comment.
- Untrusted input (contributors' diagnosis files, issue text, workflow inputs, tags) is
  parsed, never evaluated: no `pickle` or `yaml.load`, no `${{ }}` inside a `run:` line,
  nothing unquoted into a shell.
- No speculative generality: a parameter, option or abstraction nothing uses goes.
- No literal register address outside tests; maps use `reg()`.
- No serial and no address, real or plausible, in code, comments or fixtures.
- `device-diagnosis/scripts/`: only what the pinned wheel has (`device-diagnosis/reference.md`).

## Traps

- `registers.py` and `sensor_descriptions.py` are source, held to the YAML package by no
  test: an address, scale or `state_class` changes only with its evidence.
- A row of `scripts/generate/tables/legacy_entities.py` is never changed, only added.
- `make check` runs 6 to 30 minutes; a timeout reads like a red gate.
