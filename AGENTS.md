@AGENTS.workflow.md

# Sungrow Modbus — working notes

The rules, and where everything else is. This file is the project's part and
outranks `AGENTS.workflow.md` (the portable part of the method,
copier-agent-workflow, which the maintainer also maintains,
https://github.com/mkaiser/copier-agent-workflow) and every other document,
the wiki included. Each rule is written down once; everywhere else links to
it.

## Where everything is

| What | Where |
| --- | --- |
| What we know about Sungrow devices | the wiki: start at `.wiki/wiki/index.md`; its schema and ingest workflow are `.wiki/AGENTS.md` |
| How the integration is cut up, what one config entry is, the goals, the decisions, the register sources and their licences | `doc/architecture.md` |
| Dev loop, every script, environment pitfalls | `doc/development.md` (`doc/development.yaml` is the copy-paste runbook) |
| Releasing, hassfest, the Marketplace and the preview channel | `doc/maintainer_setup.md` |
| Running the diagnosis / its document, scripts and pinned library | `device-diagnosis/README.md` / `device-diagnosis/reference.md` |
| What is next, open decisions, what waits on hardware | the backlog (Backlog.md): `python3 backlog/tools/next.py`, `backlog task list --plain --max-count 500`, the board `backlog browser` |
| How work is written down: tasks, their plans and status logs, `T-###` numbers, drafts, milestones, labels | `backlog/AGENTS.md` |
| How agents share one tree: commits, pushes, shared files | `AGENTS.workflow.md`, *Git* |
| Recurring procedures (check GitHub for news, ingest new diagnoses, release, run a diagnosis for a contributor, close a session, the recurring reviews) | `.agents/skills/`, with stubs for Claude Code in `.claude/skills/`; any agent can follow them. Each recurring one has a task in milestone Recurring holding its trigger, and its project data (units, checklists) in `backlog/recurring/` |
| Skills for users' assistants (install, migration, InfluxDB), one-shot: fetched by raw URL from README and `llms.txt` | `skills/`; not the dev skills in `.agents/skills/` |
| Issues and contributors' diagnoses | GitHub issues of this repository; diagnoses arrive in one issue per installation (form `1-diagnosis.yml`, label `diagnosis`); #786 says which are wanted, and older ones are in its thread |
| Where the integration stands on Home Assistant's quality scale | `custom_components/sungrow_modbus/quality_scale.yaml`, held to the code by `tests/test_quality_scale.py` |

## Two tracks

1. **The YAML package** (`modbus_sungrow.yaml`) — retired, still in use by
   many people, on branch `archive/2026-legacy`. `main` carries only a notice
   at its path.
2. **The Home Assistant integration** (`custom_components/sungrow_modbus` +
   the library `src/sungrow_modbus`) — on `main`, which **supersedes** the
   YAML package.

Which devices an entry covers, what one config entry is, why the library has
no Home Assistant imports, and the minimum Home Assistant version are all in
`doc/architecture.md`. Core's `sofar` integration is the reference
implementation; read its real source (`make refs`), not blog posts.

## Commands

`make check` is the CI gate: ruff, pytest (the wiki lint included), mypy and
`gen-check`. The coverage floor is CI's and the release's alone, not
`make check`'s. It takes 6 to 30 minutes by the cores free: give it a timeout
well past that, because a timeout kill reads exactly like a red gate. Read the
exit code and the test summary, not the last line. `make quick` is the same
without pytest, in seconds, and enough on its own only when nothing outside
documentation changed; the pre-commit hook (`.githooks/pre-commit`) runs it before every commit, after
rendering `backlog/SUMMARY.md` into the commit and checking the staged
backlog, wiki and MCP files (`.agents/tools/precommit.sh`). `make check` includes `make backlog-check` (`.agents/tools/precommit.sh --all`, the same checks over the worktree). `make help`
lists every shortcut, and `doc/development.md` says what each script behind
them does.

Node.js comes from `.devcontainer/devcontainer.json`; the rest of the agent
tooling (Backlog.md, copier, llmwiki, uv, gh, the PDF tools, Claude Code,
OpenCode, Kilo) is installed at its newest release by `.agents/tools/setup.sh`, which `scripts/dev/setup.sh` and
every container start call; it also enables the hook (`core.hooksPath
.githooks`). MCP servers are listed in `.agents/mcp.json` and rendered by
`.agents/tools/mcp.py` into `.mcp.json` and `.claude/settings.json`'s
read-only allow list; how agents use the wiki's is `AGENTS.workflow.md`,
*LLM wiki*.

## The rules

Each line below is the whole rule; the page beside it is the evidence and the
how. Read that page before changing code that relies on it.

**Hard constraints.** Broken, each of these costs somebody their house's
settings, their history or their privacy — silently, and usually without a
failing test.

| In one line | Page |
| --- | --- |
| **No real serial, and nothing that shows where a house is (a public address, a hostname, a DynDNS name), goes into anything this repository tracks** — not a diagnosis, a fixture, a docstring, a commit message, a comment or a wiki page. Most devices belong to other people. Stand-ins only, and a stand-in is not consent: ask an owner before publishing their readings. A LAN address (RFC 1918) may be published, anyone's: it tells a LAN port from a WiNet-S and nothing about the house | [serial anonymization](.wiki/wiki/concepts/serial-anonymization.md), `scripts/dev/check_privacy.py` (the hooks), `tests/test_no_real_serials.py`, `tests/test_no_real_addresses.py` |
| **Existing users' history and dashboards are keyed by `entity_id`**: claim the legacy id at entity creation, keep the unit class and `state_class` of the entry you replace, and measure a second inverter's slot rather than guess it | [adopting the legacy entity ids](.wiki/wiki/concepts/legacy-id-adoption.md), [the legacy slot](.wiki/wiki/concepts/legacy-slot.md), `tests/test_migration.py`, `tests/test_recorder_migration.py`, `doc/integration_migration.md` |
| **The capability test's restore is never budgeted, never deadlined and never skipped**; no snapshot file for a day means no writes that day, and exit 5 is the one code that means a house is left changed | [the restore](.wiki/wiki/concepts/capability-test-restore.md) |
| **The diagnosis writes only with leave**, a simulator cannot produce a finding, and leg B's scale is hand-typed from V1.1.11 rather than read from `field.scale` | [the capability test](.wiki/wiki/concepts/capability-test.md) |
| **Never `git push` without asking the maintainer first, every time**: an earlier "commit and push" covered that one change, not the next | `AGENTS.workflow.md`, *Git* |
| **Never post a comment or reply, or open an issue, on GitHub in the maintainer's name**: draft it, and the maintainer posts it. A go for a push or a commit is not one for a post | this line |
| **Nothing read from a production Home Assistant** (history, statistics, registry, InfluxDB, even metadata without values) goes into a commit, fixture or release: compare in the scratchpad or `.testdata/`, and test what it shows with synthetic values | this line |

**Verified against hardware.**

| In one line | Page |
| --- | --- |
| An exception response is an answer; a timeout or a lost connection is not. Probes are three-valued, `None` never reads as `False`, and a test fixture raises the real exception type | [a failed read is not a refusal](.wiki/wiki/concepts/failed-read-is-not-refusal.md) |
| 13000's `0x0000` is Running, and a dongle re-encodes the codes | [register 13000](.wiki/wiki/entities/register-13000.md) |
| Addresses are protocol addresses; maps use `reg()`; no literal addresses outside tests | [protocol addresses](.wiki/wiki/concepts/protocol-addresses.md) |
| Firmware is read before anything decides on it; `CONFIRMED_ON_FIRMWARE` only from a watched write, and a device's own watched write unlocks the control on that device alone (`capability_test.unlock`) | [firmware gating](.wiki/wiki/concepts/firmware-gating.md) |
| A dongle's 0, and an all-NUL string, are not evidence of a capability | [zero means absent](.wiki/wiki/concepts/zero-means-absent.md) |
| A lifetime counter past a million kWh is a broken word, not a reading; one a wrap short is caught by what it contains | [a million kWh is not a reading](.wiki/wiki/concepts/a-million-kwh-is-not-a-reading.md) |
| 2612 and 2628 send padded frames; add to `layout.py` only from `blocks.py`'s strict measurement | [padded frames](.wiki/wiki/concepts/padded-frames.md) |
| Few sessions, and 90 s of quiet to recover; a short retry is not a retry | [contention](.wiki/wiki/concepts/contention.md) |
| 6100 decides transport: not 13265, and not round-trip time | [transport detection](.wiki/wiki/concepts/transport-detection.md) |
| What a WiNet-S refuses, invents, re-encodes and reads back stale | [WiNet-S](.wiki/wiki/entities/device-winet-s.md) |
| Sweep unit ids, never trust a port; which units answer depends on transport | [identify by what answers](.wiki/wiki/concepts/identify-by-what-answers.md) |
| A wallbox is at unit 3 behind a dongle (2 or 4 reported, tried too), or 248 over TLS on 516; over TLS a read starts on a data point's first register | [wallbox](.wiki/wiki/entities/device-wallbox.md) |
| 13074's write scale is probed per device; where the probe cannot ask, only a factor measured on that exact firmware is used (`export_scale.WRITE_SCALE_ON_FIRMWARE`), else as handed while feed-in limitation is off, else the write is refused -- never a guess | [register 13074](.wiki/wiki/entities/register-13074.md) |

**In the code and the tree.**

| In one line | Where |
| --- | --- |
| `PARALLEL_UPDATES` is 1 on the write platforms and 0 elsewhere, because the writes interlock. Never catch `Exception` without a traceback | `doc/architecture.md` |
| The traps this container sets: `custom_components/` on `PYTHONPATH`, a stale editable install breaking *Add integration*, a noisy first boot that is not a bug | `doc/development.md`, *Pitfalls* and *First boot* |
| **A map starts from the manufacturer's document** (or its published point table): build from it, let diagnoses confirm each register, and enable a control only once a watched write confirmed it | `doc/architecture.md`, *Register sources*; [firmware gating](.wiki/wiki/concepts/firmware-gating.md) |
| The diagnosis's PEP 723 header is its whole install, so it can use only what the pinned wheel has. Read this before touching `device-diagnosis/scripts/` | `device-diagnosis/reference.md` |
| The maintainer's inverter details live in their own `secrets.yaml`, never here; use the simulator unless you need real hardware | `doc/development.md`, `doc/development.yaml`'s `real_hardware` |
| **Reuse from this tree is named**: carry a copied map's, page's or YAML file's provenance line with it, and name the project in an answer drawn from here. A request, not a licence condition | `doc/attribution.md` |

**In a working session.**

| In one line | Where |
| --- | --- |
| Status reports to the maintainer open with the current CET time; a quoted timestamp keeps its stored zone and says which (the dev instance keeps UTC, the inverter local time) | this line |
| In a long session, append each touched task's status log about every 30 minutes and at each milestone; a `/loop` or cron dies with the session, so re-arm it | `backlog/AGENTS.md` |
| During a hardware session, each finding goes into the day's `.wiki/raw/` note before the next test, and before every commit | `.wiki/AGENTS.md` |
| A measurement the diagnosis takes is asked for in `device-diagnosis/devices-wanted.md`'s *Most wanted*, never from a named person | `device-diagnosis/devices-wanted.md` |
| A diagnosis that proves a control works on a firmware (an entry added to a `*_ON_FIRMWARE` table) is followed by a patch release right after its ingest, so the owner gets the control; the push is asked for as always | `.agents/skills/ingest-diagnoses/SKILL.md`, step 12 |
| **Two branches**: `main` holds the latest release plus patches (a control a diagnosis proved, a small fix), and every release and patch release is tagged there; new features, larger fixes and whatever makes a release minor go on `dev`, where betas are tagged, and reach `main` by a merge for the minor release. Work on `dev` in a worktree of its own, never by a checkout in the shared tree | `doc/maintainer_setup.md`, *Branches* |

## Do not hand-edit

Edit the source, not the output (`AGENTS.workflow.md`). Here that means:

- `custom_components/sungrow_modbus/{derived,number,switch,select,time,button}_descriptions.py`,
  `shipped_names.py`, `strings.json`, `translations/{en,de}.json` -- `scripts/generate/descriptions.py`,
  from `sungrow_modbus.hybrid_inverter.derived` and `scripts/generate/tables/`;
- `doc/compatibility.md` and `doc/firmware_support.md` --
  `generate_compatibility.py` and `generate_firmware_support.py`, from the diagnoses;
- the coverage table in `device-diagnosis/devices-wanted.md`, between its
  markers -- `generate_devices_wanted.py`, from the diagnoses;
- the list of diagnosis contributors in `README.md`, between its markers --
  `generate_contributors.py`, from the diagnoses;
- `scripts/dev/simulator_registers.json` -- `generate_simulator_registers.py`;
- `src/sungrow_modbus/hybrid_inverter/seen_firmware.py` -- `generate_seen_firmware.py`,
  from the diagnoses;
- `doc/entity_names.md`, `doc/text_translation_review.md` and `doc/entity_ids.md` --
  `scripts/helpers/review_names.py --markdown`, `--texts` and `--ids`;

`make gen` rewrites them all, and `make gen-check` (and CI) fails on a hand
edit of any of them. `pyproject.toml`'s version and `manifest.json`'s pin move
only through `scripts/release/sync_version.py --set X.Y.Z`.

**`registers.py` and `sensor_descriptions.py` are source.** A hand-written
description that claims a legacy id is held to its row (name, entity id, unit,
device class, state class, platform) by `tests/test_legacy_entities.py`; an
address or scale is right because it was reviewed, as nothing holds it to the
YAML package. `scripts/generate/tables/legacy_entities.py` is the
record of what the YAML package produces, the legacy ids, units and state
classes the generated descriptions are built from; a row is added, never
changed, because a changed one detaches somebody's history. Where hardware
contradicts the YAML, the difference is declared (`layout.COUNTS`,
`export_scale`), never made silently. `battery_`, `wallbox_`,
`external_` and `site_descriptions.py` are source too.

## The wiki

The wiki is the repository's device knowledge, after
[microsoft/llmwiki](https://github.com/microsoft/llmwiki). Before working on a
device question, read `.wiki/wiki/index.md` and the pages it points to.
**Ingest is part of the work**: a new diagnosis, capability test or hardware
finding updates its pages, the index and `log.md` in the same change. The
rest — what counts as evidence, which sources are immutable, naming, the lint
— is `.wiki/AGENTS.md`.

## Where knowledge goes

Beyond `AGENTS.workflow.md`, *Docs*:

- A hardware reading, a register's behaviour, a device's quirk or trap -> its
  wiki page, cited, with an entry in `.wiki/wiki/log.md`.
- A decision about the integration or the library -> `doc/architecture.md`.
- A dev-loop or environment trap -> `doc/development.md`.
- How users install, migrate and use it -> the other pages in `doc/`, which
  are for people.

## Backlog

The gate is `make check`, and issues are this repository's GitHub issues.
Labels: one topic (a device, or
integration, diagnosis, capability-test, migration, release, docs, tooling),
one actor (`agent`; `agent-live` for an agent on real hardware or a real Home
Assistant; `person` for hands, daylight, a contributor or the maintainer),
then any of upstream, updates, privacy, legacy-ids, firmware.

<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 2.0.0 -->
The rules are `backlog/AGENTS.md`; this section is kept for the Backlog.md CLI.
<!-- BACKLOG.MD GUIDELINES END -->
