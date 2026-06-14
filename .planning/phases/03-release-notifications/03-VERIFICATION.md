---
phase: 03-release-notifications
verified: 2026-06-14T00:00:00Z
status: gaps_found
score: 10/11 must-haves verified
overrides_applied: 0
gaps:
  - truth: "The CLI accepts --artifacts as a repeatable argument (--artifacts 'Name=URL') and includes them in the webhook payload"
    status: failed
    reason: "Variable shadowing bug in cli.py line 61: `name, url = item.split('=', 1)` overwrites the webhook `url` set on line 51. When --artifacts is used, httpx.post() on line 72 targets the last artifact URL instead of the webhook endpoint. Notification is silently never delivered."
    artifacts:
      - path: "src/bot/cli.py"
        issue: "Line 61: `name, url = item.split('=', 1)` shadows the webhook URL variable from line 51. Line 72: `httpx.post(url, ...)` posts to wrong target when any --artifacts argument is supplied."
    missing:
      - "Rename artifact URL variable to avoid shadowing: `artifact_name, artifact_url = item.split('=', 1)` and `artifacts.append({'name': artifact_name, 'url': artifact_url})`"
---

# Phase 03: Release Notifications Verification Report

**Phase Goal:** Deliver structured release notification messages with artifact links and per-project template overrides
**Verified:** 2026-06-14T00:00:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | A release POST with artifacts produces a Telegram message containing the package name and version | VERIFIED | `test_webhook_notifications.py::test_post_with_artifacts_produces_formatted_message` asserts "myapp v2.0.0" in text; passes |
| 2 | A release POST with artifacts produces a Telegram message containing the release notes text | VERIFIED | Same test asserts "Bugfixes" in text; `format_release` renders `{notes}` from `payload.message` |
| 3 | Each artifact link in the message is clickable in Telegram (HTML anchor tag) | VERIFIED | `test_formatter.py::test_format_release_one_artifact_renders_anchor` and webhook integration test confirm `<a href="...">Name</a>` in rendered output |
| 4 | User-supplied content is HTML-escaped before insertion into the template | VERIFIED | `html.escape(text, quote=False)` in `escape_html()`; tests confirm `<script>` → `&lt;script&gt;` for project, version, message, artifact name, artifact URL |
| 5 | The default template renders correctly when no artifacts are provided | VERIFIED | `test_formatter.py::test_format_release_no_artifacts_no_trailing_blank_lines` + webhook integration test for no-artifacts POST; `result.strip()` removes trailing blank lines |
| 6 | TelegramSender.send_message passes parse_mode='HTML' to the Telegram API | VERIFIED | `src/bot/telegram.py` line 41: `"parse_mode": "HTML"` is present in the json dict passed to the Telegram API |
| 7 | A project entry in channels.yaml can declare a 'template' key whose value is used instead of DEFAULT_TEMPLATE | VERIFIED | `ChannelRouter.__init__` parses dict-form entries; `test_router.py::test_dict_form_with_template_returns_tuple` confirms; `test_webhook_template_override.py::test_custom_template_applied_when_resolve_returns_template` confirms end-to-end |
| 8 | Projects without a 'template' key continue to use DEFAULT_TEMPLATE | VERIFIED | List-form entries store `(channels, None)`; webhook.py branches on `if template is not None`; `test_webhook_template_override.py::test_default_template_applied_when_resolve_returns_none_template` passes |
| 9 | ChannelRouter.resolve() returns both the channel list and the optional template string | VERIFIED | `src/bot/router.py` line 61: return type `tuple[list[str], str | None]`; line 76: returns `self._routes[project]` which is a stored tuple; 12 router tests pass |
| 10 | webhook.py passes the project template (or None) to format_release, which falls back to DEFAULT_TEMPLATE when None | VERIFIED | `src/bot/webhook.py` line 44: `channels, template = channel_router.resolve(payload.project)`; line 51: `format_release(payload, template=template) if template is not None else format_release(payload)` |
| 11 | The CLI accepts --artifacts as a repeatable argument (--artifacts 'Name=URL') and includes them in the webhook payload | FAILED | Variable shadowing bug: `cli.py` line 61 `name, url = item.split("=", 1)` overwrites the webhook URL set at line 51. `httpx.post(url, ...)` at line 72 posts to the last artifact URL, not the webhook endpoint. CLI silently fails to deliver notifications when any `--artifacts` argument is provided. |

**Score:** 10/11 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/bot/formatter.py` | ReleasePayload, ArtifactLink, DEFAULT_TEMPLATE, escape_html, format_release | VERIFIED | All 5 symbols present and substantive; 22 unit tests pass against real implementation |
| `src/bot/webhook.py` | Imports formatter, calls format_release, unpacks 2-tuple from resolve | VERIFIED | Line 14: `from bot.formatter import ReleasePayload, format_release`; line 44: 2-tuple unpack; line 51: conditional template pass-through |
| `src/bot/router.py` | ChannelRouter.resolve() returning tuple[list[str], str or None] | VERIFIED | Both Form A (list) and Form B (dict) handled; `_routes` typed as `dict[str, tuple[list[str], str | None]]`; 12 tests pass |
| `src/bot/cli.py` | --artifacts NAME=URL repeatable argument, included in payload | PARTIAL | Argument definition is correct (lines 32-37, `action="append"`); parsing logic is present; but variable shadowing bug (line 61) causes httpx.post to target wrong URL when --artifacts is used |
| `tests/test_formatter.py` | Unit tests for all formatter behaviors | VERIFIED | 22 tests; covers DEFAULT_TEMPLATE structure, escape_html edge cases, artifact rendering, HTML injection, custom template |
| `tests/test_webhook_notifications.py` | Integration tests for notification content via POST /webhook | VERIFIED | 4 tests; POST with/without artifacts, multiple artifacts, HTML injection — all pass |
| `tests/test_webhook_template_override.py` | Integration test for per-project template override | VERIFIED | 3 tests; custom template applied, DEFAULT_TEMPLATE fallback, custom template with {artifact_links} |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `src/bot/webhook.py` | `src/bot/formatter.py` | `from bot.formatter import format_release, ReleasePayload` | WIRED | Line 14 confirmed; `format_release(payload, ...)` called at line 51 |
| `src/bot/formatter.py` | html module | `html.escape()` called on every user-supplied string | WIRED | Lines 58, 81-87: `escape_html` wraps `html.escape(text, quote=False)` and is applied to project, version, message, artifact name, artifact URL |
| `src/bot/telegram.py` | Telegram API | `parse_mode='HTML'` in json body | WIRED | Line 41: `"parse_mode": "HTML"` confirmed |
| `src/bot/webhook.py` | `src/bot/router.py` | `channels, template = channel_router.resolve(payload.project)` | WIRED | Line 44 confirmed; 2-tuple unpack |
| `channels.yaml` | `src/bot/router.py` | `projects.<name>.template` key loaded from YAML | WIRED | router.py lines 47-48: `value.get("template", None)`; channels.yaml documents both form A and form B with template |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `src/bot/formatter.py::format_release` | `payload` (ReleasePayload) | POST /webhook JSON body parsed by FastAPI/Pydantic | Yes — Pydantic model validated from request body, not static | FLOWING |
| `src/bot/webhook.py::handle_webhook` | `text` | `format_release(payload, ...)` with real payload fields | Yes — rendered from actual request data after HTML escaping | FLOWING |
| `src/bot/router.py::ChannelRouter` | `_routes` | YAML file read at `__init__` via `yaml.safe_load` | Yes — live file read; dict/list parsing | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full test suite | `python -m pytest tests/ -v` | 73 passed, 0 failed | PASS |
| Artifact anchor rendering | `test_formatter.py::test_format_release_one_artifact_renders_anchor` | PASSED | PASS |
| HTML injection escape | `test_formatter.py::test_format_release_escapes_project_html` | PASSED | PASS |
| Custom template applied end-to-end | `test_webhook_template_override.py::test_custom_template_applied_when_resolve_returns_template` | PASSED | PASS |
| CLI --artifacts parsing (webhook URL shadow bug) | CLI posts to artifact URL not webhook when --artifacts is used | Bug confirmed at `cli.py:61` | FAIL |

### Probe Execution

No phase-declared probes. No conventional `scripts/*/tests/probe-*.sh` found. Step 7c: SKIPPED.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| NOTIF-01 | 03-01 | Release notification includes package name and version | SATISFIED | `format_release` renders `{project} v{version}` from DEFAULT_TEMPLATE; tests assert presence |
| NOTIF-02 | 03-01 | Release notification includes release notes or changelog text | SATISFIED | `{notes}` placeholder maps to `payload.message`; escape and render confirmed by tests |
| NOTIF-03 | 03-01 | Release notification includes one or more artifact links | SATISFIED | `ArtifactLink` model, anchor tag rendering in `format_release`, webhook integration tests confirm |
| NOTIF-04 | 03-01 | Messages use a default Markdown template with sensible formatting | SATISFIED | Note: REQUIREMENTS.md says "Markdown" but implementation uses HTML (`parse_mode='HTML'`). The plan explicitly chose HTML + `html.escape` for injection safety. DEFAULT_TEMPLATE provides structured formatting; `telegram.py` passes `parse_mode='HTML'`. Functionally equivalent to requirement intent. |
| NOTIF-05 | 03-02 | Per-project message template override is supported in the config file | SATISFIED | `channels.yaml` dict-form with `template` key; `ChannelRouter` parses and stores per-project template; `webhook.py` passes to `format_release`; confirmed by `test_webhook_template_override.py` |

**Note on NOTIF-04:** The requirement text says "Markdown template" but the implementation uses HTML mode throughout. The PLAN was explicit in choosing HTML + `html.escape` for T-03-01/T-03-02 safety. This is a naming discrepancy in REQUIREMENTS.md, not an implementation gap — Telegram's HTML parse mode provides equivalent rich-text formatting to MarkdownV2 and is the safer choice here.

**Orphaned requirements check:** REQUIREMENTS.md maps NOTIF-01 through NOTIF-05 to Phase 3. All five are claimed by plans 03-01 and 03-02. No orphaned requirements found.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/bot/cli.py` | 61 | `name, url = item.split("=", 1)` — shadows the webhook `url` variable from line 51 | BLOCKER | `httpx.post(url, ...)` at line 72 posts to the artifact URL instead of the webhook endpoint. CLI notifications silently fail when any `--artifacts` argument is provided. Confirmed by code review CR-01 in 03-REVIEW.md. |

No `TBD`, `FIXME`, or `XXX` debt markers found in any modified source files.

### Human Verification Required

None. All critical behaviors are verifiable programmatically. Note from code review (03-REVIEW.md) that CR-02 (format_map attribute-access leakage from attacker-controlled templates) and WR-02 (httpx exception `str(exc)` in response body) are code quality issues but do not block the phase goal truths.

### Gaps Summary

**1 gap blocking full goal achievement:**

**CLI artifact delivery is broken (BLOCKER).** The `--artifacts` flag in `src/bot/cli.py` introduces a variable name collision: the variable `url` used to hold the webhook endpoint (line 51) is overwritten by the artifact URL parsing loop (line 61). When the CLI is invoked with any `--artifacts` argument, `httpx.post()` targets the last artifact's URL instead of the webhook. The release notification is never sent; the CLI exits without error (it receives an unexpected response from a third-party server). This directly breaks the "CLI is a first-class citizen of the new payload shape" goal from 03-02.

**Fix required:** Rename the artifact URL variable in the parsing loop:
```python
# line 61 — change:
name, url = item.split("=", 1)
# to:
artifact_name, artifact_url = item.split("=", 1)
artifacts.append({"name": artifact_name, "url": artifact_url})
```

All other must-haves are fully verified (10/11). The core formatter, HTML escaping, webhook routing, template override, and ChannelRouter 2-tuple return are all implemented correctly and backed by 73 passing tests. Only the CLI artifact delivery path is broken.

---

_Verified: 2026-06-14T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
