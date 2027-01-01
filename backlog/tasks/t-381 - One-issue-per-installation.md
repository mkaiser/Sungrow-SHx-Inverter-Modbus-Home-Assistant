---
id: T-381
title: One issue per installation
status: Verify
assignee:
  - '@github-news'
created_date: '2027-01-01T19:57:15Z'
updated_date: '2027-01-01T21:11:37Z'
field_updated_at:
  content: '2027-01-01T21:11:37.476Z'
  status: '2027-01-01T21:11:37.476Z'
labels:
  - diagnosis
  - agent
milestone: m-0
dependencies: []
priority: medium
ordinal: 221000
workflow_history:
  - at: '2027-01-01T19:57:15Z'
    status: WIP
  - at: '2027-01-01T21:11:37Z'
    from: WIP
    status: Verify
requires:
  - "event: a diagnosis arrives through the form from a Home Assistant on 1.2.0b3, 1.2.0 or later, model and firmware in its title"
  - "hands: the maintainer locks #786 once their replies there are posted"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Collect diagnoses in one issue per installation, opened from an issue form, instead of in the one thread #786, which stays as the page that says what is wanted.

The thread holds 188 comments of 57 people with their conversations interleaved, and nothing in it can be marked as answered or taken in. A returning owner comments in their own issue. The dashboard, the finished notice and the setup's last page open the form with the model and the firmware in the title. #786 stays open while released versions link to it and is locked later by the maintainer.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2027-01-01 21:07 CET: built, uncommitted until the gate is green (/tmp/gate-381.log, last line 'make check exit N'): the form .github/ISSUE_TEMPLATE/diagnosis.yml, download.diagnosis_form_url (model and firmware in the title, nothing else), the texts in both languages, *Send it anyway* where nothing new was found, the first post of #786 (device-diagnosis/diagnosis-issue.md, the wanted table folded up), docs and the skills. Before or with the push, on the maintainer's go: the label diagnosis on GitHub, else the form sets none; the push rewrites the first post. The maintainer: the title of #786, and locking it a month or two after the release that links to the form.

2027-01-01 21:12 CET (save): make quick green, the full gate running (/tmp/gate-381.log). Asked the maintainer, no answer yet: create the label diagnosis, push (rewrites the first post of #786), and retitle #786 to 'Diagnoses wanted: which Sungrow devices and tests are still missing'. Next: on exit 0 commit this change, with T-209 (Groma retest) reopened in a commit of its own, leaving T-353 (Gerd backup download) to its session; push only on a yes.

2027-01-01 21:42 CET (save): gate green (17102 passed), committed as ff8eb05, with T-209 (Groma retest) in 63d2388; neither pushed. Waiting for the maintainer's yes to three things: the label diagnosis on GitHub (first, the form only applies one that exists), the push, the new title of #786.

2027-01-01 21:53 CET: the first post reworded on the maintainer's remarks: each diagnosis in its own issue, one bullet instead of two for a new and a later file, an open conversation goes to a separate issue, why and when it matters with a screenshot of the red box (new shot diagnosis-send, simulator with a made-up firmware), the extended and continuous test first. Found by the maintainer's question: the terminal never says whether a file is worth sending, filed T-382 (Terminal says worth sending).

2027-01-01 22:02 CET: the three issue forms numbered (GitHub lists them by file name: 1-diagnosis, 2-bug, 3-feature) and revised: bug report asks what happened before the file (two of nine reports had the two swapped), a question with three answers instead of the lone checkbox, the Home Assistant version only without the diagnostics download; the feature request without the question nobody answered. The gate on the earlier state is void, rerun to /tmp/gate-381c.log.

2027-01-01 22:09 CET: gate green on the final state (/tmp/gate-381c.log). The maintainer said yes to the commit, the label diagnosis, the push and the new title of #786. Left: the link in the dashboard and the notices needs a release (1.2.0b3 or 1.2.0), and the maintainer locks #786 once their replies there are posted.

2027-01-01 22:11 CET: live. Label created, 751690d pushed, the first post and title of #786 rewritten, the three forms on GitHub. Reply drafts to AndreSteynPersonal and bigz2012 reworded in tmp/replies.md. Left as above: the release with the link, and locking #786.
<!-- SECTION:NOTES:END -->
