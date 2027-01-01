---
id: T-365
title: Dashboard refusals translated
status: Decision
assignee: []
created_date: '2027-01-01T01:33:59Z'
labels:
  - integration
  - agent
milestone: m-1
dependencies: []
priority: low
ordinal: 214000
workflow_history:
  - at: '2027-01-01T01:34:02Z'
    status: Ready
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide how the dashboard's websocket refusals reach a German profile in German; today they arrive in English.

The cards show a refusal through errorText (frontend/shared.js), which translates only an error that carries translation_domain and translation_key, as a service call's ServiceValidationError does. A websocket command's send_error carries a code and an English message only, so these reach a German profile in English: interactive_diagnosis.Refused ("the message says why, in English"), websocket.py's "A diagnosis is running", "Not a value for …", "No loaded Sungrow Modbus device", "This device has no interactive diagnosis steps". Found by the code review of the frontend.

Options:
A. The command raises HomeAssistantError/ServiceValidationError with translation_key inside an async_response handler; Home Assistant's websocket layer then sends translation_key, translation_domain and translation_placeholders beside the message (check the pinned Home Assistant: websocket_api's error handling does this for HomeAssistantError), and errorText translates it from strings.json's exceptions. Refused becomes a set of keys.
B. The cards map the error code (not_allowed, invalid_format, not_found) to texts of their own in shared.js; the server's detail stays English.
C. Leave it: the cards are admin-only and the message is short.

Recommendation: A, it reuses the exceptions the services already translate.
<!-- SECTION:DESCRIPTION:END -->
