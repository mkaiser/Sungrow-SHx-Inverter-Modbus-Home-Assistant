---
id: T-387
title: PyPI page images
status: Verify
assignee: []
created_date: '2027-01-01T21:33:21Z'
updated_date: '2027-01-01T21:33:28Z'
field_updated_at:
  content: '2027-01-01T21:33:28.877Z'
labels:
  - release
  - agent
milestone: m-3
dependencies: []
priority: low
ordinal: 227000
workflow_history:
  - at: '2027-01-01T21:33:22Z'
    status: Verify
requires:
  - "event: the next upload to PyPI (1.2.0b2 or later)"
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Check on the next PyPI upload that the project page shows the logo, the dashboard screenshot and the development-cycle SVG, and that its links lead to GitHub. Built locally: readme_renderer output loads all 10 images in headless Chromium and all 46 rewritten URLs resolve; not verifiable from here is PyPI's image proxy (pypi-camo) serving raw.githubusercontent.com's SVG, since pypi.org answers scripts with a bot challenge. The shields.io SVG badges on the same page suggest it will.
<!-- SECTION:DESCRIPTION:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
d8f2a92 pushed the build-time rewrite; doc/maintainer_setup.md says to keep README paths relative. Next: open pypi.org/project/sungrow-modbus/ after the upload and look at the three images; if the SVG is missing there, ship a PNG of development_cycle for PyPI.
<!-- SECTION:NOTES:END -->
