---
id: T-337
title: Diagnosis summary translated
status: Ready
assignee: []
created_date: '2026-12-29T14:46:33Z'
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
