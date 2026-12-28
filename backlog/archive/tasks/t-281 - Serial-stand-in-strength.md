---
id: T-281
title: Serial stand-in strength
status: Done
assignee: []
created_date: '2026-12-27T11:52:38Z'
updated_date: '2026-12-28T08:33:25Z'
field_updated_at:
  content: '2026-12-28T08:33:25.109Z'
  status: '2026-12-28T08:33:25.108Z'
labels:
  - diagnosis
  - agent
  - privacy
milestone: m-0
dependencies: []
parent_task_id: T-313
priority: medium
ordinal: 137000
workflow_history:
  - at: '2026-12-27T11:52:38Z'
    status: Ready
  - at: '2026-12-28T08:33:25Z'
    from: Ready
    status: Done
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide whether the serial stand-in's reversibility is accepted or the stand-in is shortened.

document_privacy.stand_in is an unsalted SHA-256 of the serial, published with as many decimal digits as the serial has characters. If a serial is a letter plus about ten digits (the reviewer's assumption, not checked), the whole input space hashes in minutes and the published digits leave few candidates. The wiki's serial-anonymization page makes this argument for the wallbox's short blocks, not for serials, and nothing records it as accepted. A keyed hash is out: both producers must agree and the repository is public. Found in the code review of 2026-12-27, T-127 (Code review round).

Options:
(a) Accept it and say so on the serial-anonymization page (a stand-in keeps a device recognisable across readings; it is not secrecy against someone who enumerates serials).
(b) Publish fewer digits, as wallbox.block_stand_ins does: every stand-in and file name changes, and T-249 (Stand-in drift) applies.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Decided by the maintainer on 2026-12-27: (b), six digits, with a one-time exception to change the immutable sources device-diagnosis/results/ and .wiki/raw/ for this conversion.
Why: the serials seen in the local dev instances (shapes only, four serials) are one letter plus ten digits, or one letter, two digits, one letter, seven digits: about 3.6e10 possible serials, while an 11-digit stand-in (hex digit mod 10, about 3.25 bits each) carries about 36 bits. Trying every serial leaves one or two candidates per published stand-in (calculated, not run). Six digits leave about 50,000 each.
1. document_privacy.stand_in returns six digits (the first six of today's, so an old stand-in maps to the new by truncation and a device read again finds its documents: covers T-249 (Stand-in drift)); wallbox.block_stand_ins (eight today) follows, one format. Both producers (integration, diagnosis script and its pinned wheel) change together.
2. One script: git mv the 324 file names that carry a stand-in (162 documents, 162 wiki source pages) and replace every anon-<digits> by its first six digits in the text (about 2,600 mentions in about 570 files: .wiki/wiki, device-diagnosis/results, .wiki/raw, src, tests, backlog, device-diagnosis/reference.md). Plain text only: no document holds a stand-in as register words (the serial's registers are blanked by dump.masked; every word list of the 169 documents decoded, zero hits). The fields: device.serial_anonymized_hashed, wallbox.serial_anonymized_hashed, meter, network_names (mdns server, board, inverter, batteryN, instance, reverse_dns_label; other serials' stand-ins of 8, 10 and 19 digits), ihomemanager.masked_text, wallbox.masked_stand_ins. Measured: 133 distinct stand-ins, no two share their first six digits.
3. make gen (doc/compatibility.md, doc/firmware_support.md and the rest), wiki_lint, make check (tests/test_document_filenames.py holds the names).
4. The ingest (skill ingest-diagnoses) shortens a longer stand-in arriving from an older script.
5. The wiki page serial-anonymization: what six digits protect, and what they do not reach: git history, forks, and the documents and file names posted in GitHub issues keep the long form; links from issues to renamed files break. No history rewrite.
Schema: decide at implementation whether the shorter stand-in is a schema bump of the diagnosis document (device-diagnosis/reference.md).
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-28 09:33 CET: done. Gate exit 0, 15276 passed, 1 skipped. stand_in and the wallbox's block stand-ins give six digits (document_privacy.STAND_IN_DIGITS); the tree converted (3019 mentions in 603 files, 340 renames, 7 bare mentions; 150 stand-ins, none sharing six digits); document_privacy.shortened and scripts/helpers/shorten_stand_ins.py for a document from an older diagnosis, named in the ingest skill; wiki serial-anonymization and device-diagnosis/reference.md say what six digits protect and what keeps the long form. No schema bump. Until the release, the released diagnosis still writes the long form. T-249 (Stand-in drift) is covered by the truncation: an old stand-in maps to the new by its first six digits.
<!-- SECTION:NOTES:END -->
