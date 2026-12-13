---
id: T-180
title: Download view audience
status: Done
assignee:
  - '@claude'
created_date: '2026-12-12T22:24:11Z'
updated_date: '2026-12-13T13:24:39Z'
labels:
  - diagnosis
  - person
  - privacy
milestone: m-0
dependencies: []
ordinal: 62000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Decide who may fetch a diagnosis document from `download.DiagnosisDownloadView`.

Found in the code review of Integration: diagnosis and capability test. The view keeps `requires_auth` and is not `@require_admin`, because the link in the run's notice is signed by a background task (`async_sign_path` attributes it to the content user), and requiring admin would reject that link. The same URL without a signature is therefore served to any logged-in user who knows the entry id, a non-admin or read-only account included, where core's own diagnostics download requires an admin. The document carries a stand-in serial and, where the owner allowed it, the address's last two octets; the dashboard's Diagnosis view (`websocket.ws_results`) is admin-only.

Options:
1. Admin, or a valid signature (recommended): the view checks `request[KEY_HASS_USER].is_admin` unless the request came in on the signature (`KEY_AUTHENTICATED` via `authSig`); the notice's link keeps working, a plain session of a non-admin gets 401.
2. Admin only, and sign the notice's link per admin: the notice carries one link per admin, or none, and the dashboard's own download button is the way in.
3. Keep as is: any logged-in user; say so in `download.py`'s comment and in `doc/dashboard_diagnosis.md`.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-12-13 14:13 CET: the maintainer chose option 1. Built: download.py's _allowed serves an admin, or a request whose refresh token is Home Assistant's content user's (the link a background task signs for the notification); a non-admin's own login or self-signed link gets 401. The notification is shown to every user, so its link works for whoever sees it, for LINK_VALID. Two tests, both failing without the check; doc/development.md says who may download. Gate-15 green (11839 passed).
<!-- SECTION:NOTES:END -->
