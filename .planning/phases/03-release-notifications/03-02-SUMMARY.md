---
phase: 03-release-notifications
plan: "02"
subsystem: router, webhook, cli
tags: [router, template-override, cli, artifacts, tdd]
dependency_graph:
  requires:
    - bot.formatter.format_release
    - bot.formatter.ReleasePayload
    - bot.formatter.DEFAULT_TEMPLATE
  provides:
    - ChannelRouter.resolve() returning tuple[list[str], str | None]
    - channels.yaml dict-form entry with optional template key
    - CLI --artifacts NAME=URL repeatable argument
  affects:
    - src/bot/webhook.py
    - src/bot/cli.py
    - tests/test_webhook_routing.py
    - tests/test_webhook_notifications.py
    - tests/test_webhook.py
tech_stack:
  added: []
  patterns:
    - "ChannelRouter returns (channels, template|None) 2-tuple — callers unpack via channels, template = resolve(project)"
    - "channels.yaml supports both list-form (backward-compatible) and dict-form (with optional template) per project"
    - "CLI --artifacts NAME=URL split on first '=' only to preserve query-string '=' chars (T-03-05)"
    - "webhook.py conditionally passes template kwarg: format_release(payload, template=template) if template else format_release(payload)"
key_files:
  created:
    - tests/test_webhook_template_override.py
  modified:
    - src/bot/router.py
    - src/bot/webhook.py
    - src/bot/cli.py
    - channels.yaml
    - tests/test_router.py
    - tests/test_cli.py
    - tests/test_webhook_routing.py
    - tests/test_webhook_notifications.py
    - tests/test_webhook.py
decisions:
  - "ChannelRouter._routes changed from dict[str, list[str]] to dict[str, tuple[list[str], str | None]] — stores both channels and template per project"
  - "channels.yaml backward compatibility preserved: list-form entries remain valid and resolve with template=None"
  - "CLI artifacts sent as empty list [] when --artifacts omitted — webhook ReleasePayload treats missing artifacts as [] anyway"
  - "T-03-05 mitigated: item.split('=', 1) preserves query strings like ?a=1&b=2 in URL portion"
metrics:
  duration: "~15 minutes"
  completed: "2026-06-14T16:00:00Z"
  tasks_completed: 2
  files_created: 1
  files_modified: 9
---

# Phase 03 Plan 02: Per-Project Template Override and CLI Artifacts Summary

**One-liner:** Extended ChannelRouter to return `(channels, template|None)` 2-tuple enabling per-project Telegram message templates in channels.yaml, plus CLI `--artifacts NAME=URL` argument for CI/CD pipeline use.

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 (RED) | Failing router tests for 2-tuple | 340a29d | tests/test_router.py |
| 1 (GREEN) | ChannelRouter tuple return + dict-form config | 46ae7f9 | src/bot/router.py, channels.yaml |
| 2 (RED) | Failing template override integration tests | 86002a8 | tests/test_webhook_template_override.py |
| 2 (RED+) | Failing CLI artifact tests | c885cb7 | tests/test_cli.py |
| 2 (GREEN) | webhook.py template wiring + CLI --artifacts + mock updates | 55c3504 | src/bot/webhook.py, src/bot/cli.py, tests/test_webhook_routing.py, tests/test_webhook_notifications.py, tests/test_webhook.py |

## What Was Built

### src/bot/router.py

Refactored `ChannelRouter`:

- `_routes` type changed from `dict[str, list[str]]` to `dict[str, tuple[list[str], str | None]]`
- `__init__` now handles both entry forms:
  - **Form A (list):** `myapp:\n  - "-100..."` → `(channels, None)`
  - **Form B (dict):** `myapp:\n  channels:\n    - "-100..."\n  template: "..."` → `(channels, template_str)`
  - **Invalid form:** raises `ValueError` with project name in message
- `resolve(project)` return type changed from `list[str]` to `tuple[list[str], str | None]`

### channels.yaml

Updated with documentation comments explaining both supported entry formats. Active `myapp` entry remains list-form (backward-compatible). Commented example shows dict-form with template key.

### src/bot/webhook.py

Two targeted changes:
- `channels = channel_router.resolve(...)` → `channels, template = channel_router.resolve(...)`
- `text = format_release(payload)` → `text = format_release(payload, template=template) if template is not None else format_release(payload)`

### src/bot/cli.py

Added `--artifacts NAME=URL` argument (repeatable via `action="append"`):
- Parses each value by splitting on first `=` only (T-03-05: preserves query strings)
- Validates `=` is present, exits 1 with error to stderr if not
- Builds `artifacts: [{"name": ..., "url": ...}, ...]` list included in JSON payload

### tests/test_webhook_template_override.py (3 tests, new file)

Integration tests via FastAPI test client:
1. Custom template applied when resolve returns `(["chan1"], "{project} {version}")` → text is `"myapp 2.0.0"`
2. DEFAULT_TEMPLATE applied when resolve returns `(["chan1"], None)` → text contains `"myapp v1.0.0"` and notes
3. Custom template with `{artifact_links}` + artifacts in payload → anchor tag appears in text

### tests/test_router.py (4 new tests, 2 updated)

Updated all `router.resolve()` calls to unpack 2-tuple. Added:
- `test_dict_form_with_template_returns_tuple`
- `test_dict_form_without_template_returns_none_template`
- `test_mixed_projects_list_and_dict_form`
- `test_invalid_project_entry_raises_value_error`

### tests/test_cli.py (4 new tests)

Added `TestCliArtifacts` class:
- `test_artifacts_included_in_payload` — two artifacts parsed and sent correctly
- `test_artifacts_url_with_equals_in_query_string` — first-`=`-only split preserves query strings
- `test_artifacts_bad_format_exits_1` — no `=` in value exits 1 with error to stderr
- `test_no_artifacts_omitted_from_payload` — no `--artifacts` flag sends `artifacts: []`

### Mock updates (test_webhook_routing.py, test_webhook_notifications.py, test_webhook.py)

All `resolve.return_value = [...]` changed to `resolve.return_value = ([...], None)` to match the new 2-tuple contract.

## Verification Results

Full test suite: **73 passed, 0 failed**

- `tests/test_router.py` — 12 passed (was 8)
- `tests/test_webhook_template_override.py` — 3 passed (new)
- `tests/test_cli.py` — 9 passed (was 5)
- `tests/test_webhook_routing.py` — 5 passed
- `tests/test_webhook_notifications.py` — 4 passed
- `tests/test_webhook.py` — 7 passed
- `tests/test_formatter.py` — 22 passed
- `tests/test_task1_units.py` — 11 passed

ChannelRouter tuple check: `channels: ['-100123'] template: None` — confirmed.

CLI help: `--artifacts NAME=URL  Artifact link as 'Name=URL'. Repeat for multiple artifacts.` — confirmed.

## Deviations from Plan

**1. [Rule 1 - Bug] Updated test_webhook.py mock returns**

- **Found during:** Task 2 GREEN
- **Issue:** `test_webhook.py` also contained `resolve.return_value = ["-100123456789"]` list mocks (3 occurrences) that would break after the 2-tuple change to webhook.py. The plan listed `test_webhook_routing.py` and `test_webhook_notifications.py` as needing mock updates but did not mention `test_webhook.py`.
- **Fix:** Updated all 3 occurrences in `test_webhook.py` to `(["-100123456789"], None)`.
- **Files modified:** `tests/test_webhook.py`
- **Commit:** 55c3504

## TDD Gate Compliance

Task 1:
- RED: `340a29d` — `test(03-02): add failing tests for ChannelRouter tuple return and dict-form config` (5 tests failed as expected)
- GREEN: `46ae7f9` — `feat(03-02): extend ChannelRouter to return (channels, template|None) tuple`

Task 2:
- RED: `86002a8` + `c885cb7` — failing template override integration tests and CLI artifact tests (5 tests failed as expected)
- GREEN: `55c3504` — `feat(03-02): wire template override into webhook.py; add --artifacts to CLI; update test mocks`

## Known Stubs

None.

## Threat Flags

No new security-relevant surface introduced. All threat items in the plan's threat model are addressed:
- T-03-04: Template from operator-controlled config file; `str.format_map` with fixed dict prevents code execution
- T-03-05: `item.split("=", 1)` mitigated in cli.py — verified by `test_artifacts_url_with_equals_in_query_string`
- T-03-06: Existing KeyError behavior unchanged in ChannelRouter
- T-03-SC: No new packages installed

## Self-Check: PASSED

- FOUND: src/bot/router.py
- FOUND: src/bot/webhook.py
- FOUND: src/bot/cli.py
- FOUND: channels.yaml
- FOUND: tests/test_webhook_template_override.py
- FOUND: tests/test_router.py
- FOUND: tests/test_cli.py
- FOUND: commit 340a29d (RED: router tests)
- FOUND: commit 46ae7f9 (GREEN: router implementation)
- FOUND: commit 86002a8 (RED: template override tests)
- FOUND: commit c885cb7 (RED: CLI artifact tests)
- FOUND: commit 55c3504 (GREEN: webhook + CLI implementation)
