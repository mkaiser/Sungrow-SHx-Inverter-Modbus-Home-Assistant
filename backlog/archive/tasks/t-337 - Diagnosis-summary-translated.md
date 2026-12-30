---
id: T-337
title: Diagnosis summary translated
status: Done
assignee:
  - '@claude'
created_date: '2026-12-29T14:46:33Z'
updated_date: '2026-12-30T10:32:35Z'
field_updated_at:
  status: '2026-12-30T10:32:35.097Z'
  assignee: '2026-12-29T14:48:21.032Z'
  content: '2026-12-30T10:32:35.097Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: low
ordinal: 188000
workflow_history:
  - at: '2026-12-29T14:46:33Z'
    status: Ready
  - at: '2026-12-29T14:48:21Z'
    from: Ready
    status: WIP
  - at: '2026-12-29T15:14:38Z'
    from: WIP
    status: Verify
  - at: '2026-12-30T10:32:35Z'
    from: Verify
    status: Done
requires:
  - "event: a diagnosis finished on a German Home Assistant running the release with this change"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Render the diagnosis notification's bullet list in the system language, like the rest of that notification (texts(), system language; T-251 (Dialogs in one language) left notifications code-built by decision).

Seen on the maintainer's SH10RT (system language de): title and the three closing paragraphs German, the bullets English. Cause: the bullets are src/sungrow_modbus/diagnosis.py summarise() (+ _summarise_features, _summarise_string_inverter), hard-coded English f-strings, inserted verbatim by custom_components/sungrow_modbus/diagnosis.py (offer = async_offer_text(..., summarise(document))) and download.py; feature-set state names (readable, not read) come from features.STATES.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Library: summarise() yields structured lines (key + values) and keeps an English renderer for the CLI (device-diagnosis/scripts summary, which must stay within the pinned wheel: device-diagnosis/reference.md). 2. Integration: render each line through texts() keys in strings.json/german_texts.json (flow_text options like notice_*), feature-state names included; make gen. 3. Test: every summary key has an en and de text; a German render carries no English bullet. 4. Wiki/doc touch if architecture.md names the summary.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-29 15:10 UTC: library diagnosis.summary_lines (keyed lines) + render_summary(lines, text) + SUMMARY_TEXTS (English, feature names as feature_<key>, routes keyed from document_transport's verdicts); summarise() = English render, unchanged for the terminal apart from two rewordings (route not determined; other inverter without make). Integration diagnosis_document.summarise(texts, document) renders summary_<key> flow_text sentences; 49 keys in strings.json + german_texts.json (terms aligned with the entity names), make gen. tests/test_flow_texts.py: German render has no English line, strings.json English == SUMMARY_TEXTS, keys counted as used. architecture.md (notification paragraph). make check running; then commit.

2026-12-29 15:20 UTC: make check green (15743 passed). Committed, not pushed. To verify after the next release: a diagnosis finished on a Home Assistant with system language de shows the bullets in German, feature names included.

2026-12-29 16:40 CET: hassfest refused the seven summary_features_* sentences (leading spaces); fixed in 95264c5, render_summary indents the features_ lines. hassfest clean.

2026-12-30 11:10 CET: verified. The maintainer's screenshot of bar12's finished-diagnosis notification on 1.0.13b1 (system language de): title, the bullet list (registers read, transport, stand-in, firmware, feature groups) and the closing paragraphs all German.
<!-- SECTION:NOTES:END -->
