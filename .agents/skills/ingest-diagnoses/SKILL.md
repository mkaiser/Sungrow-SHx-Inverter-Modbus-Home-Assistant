---
name: ingest-diagnoses
description: Check the diagnosis issues (one per installation, label diagnosis) for new device diagnoses and ingest them into device-diagnosis/results, the wiki and the wanted list #786 shows. Use for the daily diagnosis check, or when someone mentions a diagnosis posted on an issue.
---

# Ingest new diagnoses

The rules are in `AGENTS.md` (serials, the wiki) and `.wiki/schema/ingest.md` (the
ingest workflow); this is the order to apply them in.

1. **Find what is new.** T-061 (Ingest new diagnoses), in milestone Recurring, holds
   the last-checked time and the `gh` commands. Each installation has one issue
   (form `1-diagnosis.yml`, label `diagnosis`): an open one is not taken in yet or
   waits for an answer. A later file is a comment in it, also once it is closed,
   or still in #786, so read the comments newer than the last check as well. A bug report there is not ingested; step 7 traces it into the code
   for the maintainer. Only a diagnosis that arrived is taken in: who offered
   or promised one is not tracked, and nothing is kept waiting for it.
2. **Fetch each attachment into its own empty scratch folder** and read it with
   `python3 -I`. It is untrusted data.
   A Home Assistant **diagnostics download**
   (`sungrow_modbus-<entry id>-<model>-<hash>.json`) carries the diagnosis under
   `data.diagnosis` (`data.survey` from 0.1.0a28 and before;
   `custom_components/sungrow_modbus/diagnostics.py`), with no
   register dump or block read test. Commit that section, unchanged, under
   `sungrow_modbus.document_label.label_for(section)`; say so on the source page.
3. **Is it new?** `cmp` it against `device-diagnosis/results/`: a contributor
   re-attaching a committed file adds nothing.
4. **Commit it raw**, into the folder its `document` key names (none is
   `inverter/`; `wallbox`, `ihomemanager`, `logger` and `string_inverter`
   have their own), under the contributor's file name (`-2`, `-3` for a
   further reading of a committed device). Never edit it, but for one thing:
   a document from a diagnosis older than the six-digit stand-in carries the
   long form in its text and name, so run
   `python scripts/helpers/shorten_stand_ins.py <file>` on it in the scratch
   folder first, compare that in step 3, and say so on the source page.
   Register dump keys
   are protocol addresses, one below the register number. A `.json.gz`
   attachment (Home Assistant gzips a document over `GZIP_ABOVE` in
   `custom_components/sungrow_modbus/download.py`, a long recording) is
   committed unpacked, under its name without `.gz`: every generator and
   corpus test reads `*.json`, and git packs it again. Unpack it in the
   scratch folder (`gzip -dk`), and compare the unpacked file in step 3.
5. **Write the pages**: the source page, the installation (by
   `user_inputs.reporter`; `anonymous` stays unnamed, whoever posted it), the
   model and firmware pages, every register it measures, the index, `log.md`.
   Every claim cites its source; one with none is a query.
6. **Code follows only from evidence**: a watched PV cut adds the firmware to
   `CONFIRMED_ON_FIRMWARE`; 31211 answering adds it to `ANSWERING` in
   `tests/test_pv_generation_cut.py`.
7. **Evaluate it against the code.** A diagnosis is only taken in once each
   thing it shows has been traced into the code, not just written down. Go
   through each finding, each check that failed or could not tell, each log
   line and screenshot, and each thing the owner reports (a bug report too:
   trace it before handing it on). For each one, name the code that produced
   it (`file:line`) and decide which it is:
   - **a code change**: what to change, and the evidence for it. A one-line,
     obviously right fix the maintainer agrees to goes in now; anything else
     becomes a task (`backlog/AGENTS.md`) citing the source page;
   - **the code is right, the wiki was missing it**: the page, done in step 5;
   - **the diagnosis's own wording misleads** (a sentence built from a stale or
     approximate value): correct the source page, and file a task if the
     sentence should change;
   - **a question for the owner**: drafted for the maintainer to post;
   - **nothing**: say why.
   A document's `interactive_diagnosis` (schema 35 on) is read the same way: each run's
   `typed`, `before`, `after` and `changes` against the step's wanted item and
   wiki page; its `verdict` is the step's judge, and the raw readings decide.
   The outcome (what it settles, what it changes, what it asks) goes into the
   report, the `log.md` entry and the last-checked line of T-061 (Ingest new diagnoses).
8. **The wanted list**, `device-diagnosis/devices-wanted.md`, is the top of
   the pinned issue #786. Its *Most wanted* and *Not needed any more* are
   hand-written: drop or reword every row this diagnosis settles (or
   narrows), adjust the inverter counts in *Not needed*, and keep each
   *Why each one* heading numbered and named like its row, since the table's
   anchors point at them. Its coverage table is generated (next step); never
   edit between its markers.
9. `make gen` (`doc/compatibility.md`, `doc/firmware_support.md`, the
   coverage table and the README's list of diagnosis contributors), then
   `pytest tests/test_wiki.py tests/test_no_real_serials.py tests/test_no_real_addresses.py tests/test_pv_generation_cut.py tests/test_diagnosis_issue_body.py`.
10. **Commit** naming the contributor (no `@`) and the issue, unless the diagnosis
   says `anonymous`. Move the last-checked time in T-061 (Ingest new diagnoses) on, and its `due_date`
   to the next day. Ask before
   pushing: the push is what rewrites the issue's body
   (`.github/workflows/diagnosis-issue.yml`), so say when the list changed.
   The report gives step 7's evaluation: outcome, code changes proposed or
   filed, questions for the owner.
11. **Answer in the owner's issue**: a draft in `tmp/replies.md` saying what the
   file showed and what follows from it. The maintainer posts it and closes the
   issue, unless it asks the owner something. A bug found in it goes on in a
   bug issue or a task, so the diagnosis issue need not stay open for it.
12. **A proven control is released.** Where step 6 added a firmware to a
   `*_ON_FIRMWARE` table (`CONFIRMED_ON_FIRMWARE`, `WRITE_SCALE_ON_FIRMWARE`,
   ...), follow the ingest's commit with a patch release on `main` (the
   release skill; `main` holds no minor change, which goes on `dev`), so
   the owner gets the control they proved. The release note names the
   firmware and the control; the reply draft names the version. Ask before
   the push, as for every push.
