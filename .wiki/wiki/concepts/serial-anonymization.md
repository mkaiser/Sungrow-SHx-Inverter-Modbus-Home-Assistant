---
type: concept
title: Serial anonymization
tags: [privacy, serial, diagnosis]
created: '2026-10-29'
---

# Serial anonymization

**No real device serial goes into anything this repository tracks**,
including this wiki. A serial is a device's identity: Sungrow's support uses
it to identify an installation, it is printed on the case, and it is the one
field in a diagnosis that could tie a published reading to a household.
The rule is in `AGENTS.md`; this page is how it is carried out.

- **Every published document carries a stand-in**, in a field named for what
  it is: `serial_anonymized_hashed`. It is derived by hash, so one device
  always maps to one stand-in and files stay diffable. The shape is preserved,
  so the string decoder stays under test. The wiki names devices by these
  stand-ins (`anon-...`).
- **The real serial and the full address reach only the transcript**, which
  is written beside the script and gitignored there by name.
  `tests/test_diagnosis_dependencies.py` holds every name a run writes to that.
  No un-redacted copy of the document is written, so `--save
  device-diagnosis` cannot put a real serial there whatever it is asked.
  **A transcript is never a wiki source.**
- `NEVER_PUBLISH = ("serial",)` filters anything whose *name* mentions a
  serial, both values and key lists.
- **A wallbox's serial** (input 21201-21206) sits just below the model name, so
  `wallbox.probe_units` reads the name. At the publishing boundary the serial
  words are masked, and `wallbox.serial_anonymized_hashed`, from the same
  `stand_in` as the inverter's, is published in their place. Sungrow's
  portal shows the same serial for gerd's unit
  ([cross-check](../sources/gerd-wallbox-isolarcloud-2026-10-30-summary.md)).
- **A wallbox's other masked blocks**, the short code at input 21211-21214 and
  the twenty digits at holding 21250-21259, might each be an identifier or a
  model constant. From schema 32 each gets a short stand-in in
  `wallbox.masked_stand_ins` (`wallbox.block_stand_ins`): eight digits, enough
  to tell two units apart, too few to search back to a code with few values,
  where a full hash of one could be reversed by trying every value. A block
  read as all 0 (a dongle's answer there) gets none, so that it cannot fake a
  constant (`device-diagnosis/reference.md`).
- **An SBR's serials** (10711 for the pack, 10822-10894 for the modules, as
  the [cross-reference](../sources/cross-reference-modbus-manager-summary.md)
  lists them) are never read: no band and no field covers them.
- **An iHomeManager documents no serial**, so it has no fixed mask. The
  diagnosis reads the gaps between its documented registers, and any text found
  there is masked and published only as a stand-in, with its register and
  length (`ihomemanager.masked_text`, held by `tests/test_ihomemanager.py`).
- **The tree is checked.** `tests/test_no_real_serials.py` matches the
  *shape* of a serial over every tracked file, `.wiki/` included. Each hit
  must be on a list of strings known to be invented.
- **Register words can hide a serial**: a fixture that carries one as Modbus
  words. `tests/test_no_real_serials.py` decodes runs of word-shaped integers
  in every tracked file and holds what they spell to the same list, so the
  placeholder serial's words are the ones to use.
- **History is not rewritten.** The first four characters of a wallbox serial,
  carried in old fixture commits as a supposed model prefix
  ([the source](../sources/gerd-wallbox-isolarcloud-2026-10-30-summary.md)),
  stay in Git history by the maintainer's decision; the tree carries stand-ins only.
  So do the LAN addresses old test fixtures carried, one other owner's
  among them (T-111 (Addresses in history)): private-range, unreachable from
  outside the owner's router, and a rewrite would move every release tag off
  the commit released while forks kept the old objects. The maintainer
  decided against a rewrite and against telling that owner (2026-12-02).

- **So are addresses.** `tests/test_no_real_addresses.py` holds every
  link-local and carrier-grade (100.64.0.0/10) address in a tracked file to a
  list of known stand-ins, with a reason each; a network (last octet 0)
  passes. The maintainer allowed every RFC 1918 address (10/8, 172.16/12,
  192.168/16) outright (2026-11-29), so in those ranges a reviewer, not the
  test, keeps another owner's address out. The diagnosis's closing summary, the
  part that gets pasted into issues, names `<host>` in its run-later command
  and what answered unread on port 516 only as a count per port
  (`device-diagnosis/scripts/python/diagnosis_summary.py`, `_summary_unreadable`):
  nobody was asked whether those hosts' addresses may go out.
- **An error's text names the host.** The Modbus library says "could not connect
  to" with host and port, pymodbus and the operating system word it their own
  way, and a run keeps that text as the reason a step failed.
  `document_privacy.without_targets` takes the target out where a run's block or
  a document is built, and again in both Home Assistant downloads, because runs
  kept earlier still carry it (`tests/test_document_targets.py`). No committed
  document held one (2026-12-20).

In tests, use an obviously fake serial: `A123456789`, or `A987654321` where
two must differ, and an address from `192.0.2.0/24`. A document carries
`ip_address_last_two_octets` only with its owner's agreement: the options
box that allows it defaults to on, so its section never opens folded
(`options_flow_page.DIAGNOSIS_SECTION`) and saving the page is saving a box the
owner saw; never saved, a run publishes nothing. This wiki
carries no other owner's address. The exception: the maintainer cleared the
plain device addresses of four installations, [mkaiser](../entities/installation-mkaiser.md),
[gerd](../entities/installation-gerd.md), [fwitten](../entities/installation-fwitten.md)
and [bar12](../entities/installation-bar12.md), for anything tracked (2026-12-02);
their serials stay stand-ins.
