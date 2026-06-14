---
phase: 03-release-notifications
plan: "01"
subsystem: formatter
tags: [formatter, html-escaping, telegram, webhook, tdd]
dependency_graph:
  requires: []
  provides:
    - bot.formatter.ArtifactLink
    - bot.formatter.ReleasePayload
    - bot.formatter.DEFAULT_TEMPLATE
    - bot.formatter.escape_html
    - bot.formatter.format_release
  affects:
    - src/bot/webhook.py
tech_stack:
  added: []
  patterns:
    - "html.escape(text, quote=False) for HTML injection prevention"
    - "str.format_map with fixed key dict for safe template expansion (T-03-01)"
    - "Pydantic BaseModel for payload schema with optional artifacts field"
key_files:
  created:
    - src/bot/formatter.py
    - tests/test_formatter.py
    - tests/test_webhook_notifications.py
  modified:
    - src/bot/webhook.py
decisions:
  - "ReleasePayload moved from webhook.py to formatter.py as the single canonical definition"
  - "escape_html uses quote=False — double quotes are safe in text nodes rendered from trusted template code"
  - "format_release strips trailing whitespace so empty artifacts produce no trailing blank lines"
  - "str.format_map with fixed key dict satisfies T-03-01 (no eval/exec/Jinja2)"
metrics:
  duration: "~10 minutes"
  completed: "2026-06-14T15:23:25Z"
  tasks_completed: 2
  files_created: 3
  files_modified: 1
---

# Phase 03 Plan 01: Release Notification Formatter Summary

**One-liner:** HTML-safe release formatter with artifact anchor links wired into POST /webhook via `format_release()` using `html.escape` and `str.format_map`.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 (RED) | Failing formatter tests | f926f44 | tests/test_formatter.py |
| 1 (GREEN) | formatter.py implementation | 9bb8e2a | src/bot/formatter.py |
| 2 (RED) | Failing webhook integration tests | e8cd650 | tests/test_webhook_notifications.py |
| 2 (GREEN) | Wire formatter into webhook.py | 33effe0 | src/bot/webhook.py |

## What Was Built

### src/bot/formatter.py

New module providing the structured message rendering pipeline:

- `ArtifactLink(BaseModel)` — `name: str`, `url: str`
- `ReleasePayload(BaseModel)` — `project`, `version`, `message`, `artifacts: list[ArtifactLink] = []`
- `DEFAULT_TEMPLATE` — `"{project} v{version}\n\n{notes}\n\n{artifact_links}"`
- `escape_html(text)` — wraps `html.escape(text, quote=False)`
- `format_release(payload, template)` — escapes all user fields, renders anchor tags, strips trailing whitespace

### src/bot/webhook.py

Refactored:
- Removed local `ReleasePayload` class definition
- Added `from bot.formatter import ReleasePayload, format_release`
- Replaced `text = f"..."` f-string with `text = format_release(payload)`
- Removed unused `from pydantic import BaseModel` import

### tests/test_formatter.py (22 tests)

Unit tests covering: DEFAULT_TEMPLATE structure, escape_html behavior (special chars, empty string, no quote escaping), format_release basic output, artifact anchor rendering, HTML injection prevention for all user fields, custom template support, and Pydantic model validation.

### tests/test_webhook_notifications.py (4 tests)

Integration tests via FastAPI test client (mocking ChannelRouter and TelegramSender): POST with artifact produces anchor tag, POST without artifacts field is accepted (backward compatible), multiple artifacts all appear, HTML injection in project name is escaped.

## Verification Results

Full test suite: **62 passed, 0 failed**

- `tests/test_formatter.py` — 22 passed
- `tests/test_webhook_notifications.py` — 4 passed
- `tests/test_webhook_routing.py` — 5 passed (backward compatibility confirmed)
- `tests/test_webhook.py` — 7 passed
- `tests/test_task1_units.py` — 11 passed
- `tests/test_router.py` — 8 passed
- `tests/test_cli.py` — 5 passed

Module import check: `from bot.formatter import ArtifactLink, ReleasePayload, DEFAULT_TEMPLATE, escape_html, format_release` — OK

Backward compatibility: `ReleasePayload(project='x', version='1.0', message='hi').artifacts` → `[]`

## Deviations from Plan

None - plan executed exactly as written.

## TDD Gate Compliance

Task 1:
- RED: `f926f44` — `test(03-01): add failing tests for formatter module` (import error confirmed RED)
- GREEN: `9bb8e2a` — `feat(03-01): implement formatter module`

Task 2:
- RED: `e8cd650` — `test(03-01): add failing integration tests for webhook notification content` (3/4 tests failed as expected)
- GREEN: `33effe0` — `feat(03-01): wire formatter into webhook.py`

## Known Stubs

None.

## Threat Flags

No new security-relevant surface introduced beyond what the threat model already covers. All user-supplied fields (project, version, message, artifact name, artifact URL) pass through `escape_html()` before entering the template. `str.format_map` with a fixed key dict prevents T-03-01. T-03-03 (javascript: URLs) is accepted per threat model.

## Self-Check: PASSED

- FOUND: src/bot/formatter.py
- FOUND: tests/test_formatter.py
- FOUND: tests/test_webhook_notifications.py
- FOUND: commit f926f44 (RED: formatter tests)
- FOUND: commit 9bb8e2a (GREEN: formatter implementation)
- FOUND: commit e8cd650 (RED: webhook integration tests)
- FOUND: commit 33effe0 (GREEN: webhook wiring)
