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
  always maps to one stand-in and files stay diffable. The wiki names devices
  by these stand-ins (`anon-...`).
- **A stand-in has six digits** (`document_privacy.STAND_IN_DIGITS`), and that
  is what it protects with. The hash has no key: both producers must agree and
  the repository is public. The serials seen are one letter and ten digits, or
  a letter, two digits, a letter and seven digits, about 3.6e10 in all, so a
  stand-in as long as the serial (eleven digits, about 36 bits) leaves one or
  two candidates to anyone who hashes every serial (calculated, not run). Six
  digits leave about 50,000 behind each stand-in, and still tell the devices
  here apart: no two of the 150 in the tree share theirs. A stand-in keeps a
  device recognisable across readings; it is not secrecy against somebody who
  already holds the serial.
- **The long form is still out there.** Until the conversion of 2026-12-28 a
  stand-in was as long as its serial, and today's is its first six digits
  (`document_privacy.shortened`). Git history, forks, and the documents and
  file names posted in GitHub issues keep the long form, and a link from an
  issue to a renamed file is broken. History is not rewritten, by the
  maintainer's decision (2027-01-01). A document
  from a diagnosis older than the change arrives with the long form: the
  ingest cuts it (`scripts/helpers/shorten_stand_ins.py`), the one edit a raw
  document gets. **The tree carries none**: `scripts/dev/check_privacy.py`
  refuses `anon-` and seven or more digits, in a file's content or name, unless
  it is on `SYNTHETIC_STAND_INS` (one, for the tests that cut the long form;
  its first six digits are the tests' `anon-123456`), and
  `tests/test_no_real_serials.py` holds the tree to it. A push does not read
  pushed files for them, because history keeps them.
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
- **A wallbox's other masked block**, the twenty digits at holding 21250-21259, differs on
  each of three wallboxes and may be the tag that starts a charge. From schema 32 it gets a short stand-in in
  `wallbox.masked_stand_ins` (`wallbox.block_stand_ins`): six digits like a
  serial's, enough to tell two units apart. Input 21211-21214, masked in documents
  before 2026-12-29, reads `AP001021` on all three, so it is published
  ([the reading](../sources/gerd-wallbox-masked-blocks-2026-12-29-summary.md)). A block
  read as all 0 (a dongle's answer there) gets none, so that it cannot fake a
  constant (`device-diagnosis/reference.md`).
- **An SBR's serials** (10711 for the pack, 10822-10894 for the modules, as
  the [cross-reference](../sources/cross-reference-modbus-manager-summary.md)
  lists them) are never read: no band and no field covers them.
- **An iHomeManager documents no serial**, so it has no fixed mask. The
  diagnosis reads the gaps between its documented registers, and any text found
  there is masked and published only as a stand-in, with its register and
  length (`ihomemanager.masked_text`, held by `tests/test_ihomemanager.py`).
- **A serial is blanked wherever its words appear**, not only in the block it
  is documented at: any run of words that spells a known serial, in either
  byte order, is `null` in a dump, and a reading whose text contains one is
  left out (`document_privacy.mask_serial_words`, `carries_serial`). A
  recording did so; a one-shot document, a meter's section and a wallbox's do
  now too (`tests/test_serial_words_everywhere.py`). No reading has shown a
  device repeating its serial outside its block; a published document cannot
  wait for the one that does.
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

- **So is what shows where a house is.** A LAN address (RFC 1918: 10/8,
  172.16/12, 192.168/16) may be published, anyone's: every home network uses
  them, it tells a device on the LAN port from one behind a WiNet-S, and it
  says nothing about the house (the maintainer, 2026-12-27). A public address,
  a hostname and a DynDNS name never. `tests/test_no_real_addresses.py` holds
  every dotted quad in a tracked file to that: in a range that is nobody's
  (LAN, loopback, link-local, documentation, multicast), a network (last
  octet 0), or on `ALLOWED_ADDRESSES` in `scripts/dev/check_privacy.py` with a
  reason (a document's four-part version, a public DNS server). A
  carrier-grade address (100.64.0.0/10, Tailscale's too) names one node and is
  held like a public one. The same script finds an IPv6 address (global, unique
  local, or a link-local one built from the MAC address), a MAC address not on
  `FABRICATED_MACS`, and a name under a known DynDNS service. Any other hostname
  is not matched: a reviewer keeps those out. An image is refused until somebody
  has looked at it and recorded it in `scripts/dev/reviewed_images.txt`
  (`check_privacy.py --reviewed`). The diagnosis's closing summary, the
  part that gets pasted into issues, names `<host>` in its run-later command
  and what answered unread on port 516 only as a count per port
  (`device-diagnosis/scripts/python/diagnosis_summary.py`, `_summary_unreadable`).
- **The hooks read what the tests read, before the commit exists.** The two
  tests run in the gate only. `scripts/dev/check_privacy.py`, which holds the
  shapes and both lists, is called by `.githooks/pre-commit` over the staged
  files, by `.githooks/commit-msg` over the message, and by
  `.githooks/pre-push` over every commit the push adds, messages included,
  and over a pushed annotated tag's message, which `release.yml` publishes as
  the release note (`tests/test_check_privacy.py`). Of a pushed commit's file,
  only what it adds to the file's version in its parents counts: the rest was
  read when it got there, so an entry taken off a list later does not block
  every commit that still carries it. A serial is matched in lower case and glued
  to a word too; no prefix but `A` and no other length is matched, because no
  diagnosis has read one.
- **An error's text names the host.** The Modbus library says "could not connect
  to" with host and port, pymodbus and the operating system word it their own
  way, and a run keeps that text as the reason a step failed.
  `document_privacy.without_targets` takes the target out where a run's block or
  a document is built, and again in both Home Assistant downloads, because runs
  kept earlier still carry it (`tests/test_document_targets.py`). No committed
  document held one (2026-12-20).

In tests, use an obviously fake serial: `A123456789`, or `A987654321` where
two must differ, and an address from `192.0.2.0/24`. A document carries
the address it was read at only where that is a LAN address, whole in
`lan_address` and as a tail in `ip_address_last_two_octets`, and nobody is
asked (`document_privacy.address_fields`, with the list of networks beside
it; `tests/test_diagnosis_document_label.py`). Of any other host, a public
address, a hostname or a DynDNS name, it carries nothing: `xxx.xxx` and no
`lan_address`. Documents from before carry the tail alone, and only where
their owner allowed it.
