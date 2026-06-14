---
phase: 03-release-notifications
verified: 2026-06-14T00:00:00Z
status: passed
score: 11/11 must-haves verified
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 10/11
  gaps_closed:
    - "The CLI accepts --artifacts as a repeatable argument (--artifacts 'Name=URL') and includes them in the webhook payload"
  gaps_remaining: []
  regressions: []
---

# Phase 03: Release Notifications Verification Report

**Phase Goal:** Deliver structured release notification messages with artifact links and per-project template overrides
**Verified:** 2026-06-14T00:00:00Z
**Status:** passed
**Re-verification:** Yes — after gap closure (variable shadowing bug in cli.py)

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
| 11 | The CLI accepts --artifacts as a repeatable argument (--artifacts 'Name=URL') and includes them in the webhook payload | VERIFIED | **Gap closed.** `cli.py` line 61: `artifact_name, artifact_url = item.split("=", 1)` — renamed variables eliminate the shadow. `url` is assigned exactly once (line 51, webhook endpoint). `httpx.post(url, ...)` at line 72 targets the correct endpoint. `TestCliArtifacts` (4 tests) all pass including `test_artifacts_included_in_payload` and `test_artifacts_url_with_equals_in_query_string`. |

**Score:** 11/11 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/bot/formatter.py` | ReleasePayload, ArtifactLink, DEFAULT_TEMPLATE, escape_html, format_release | VERIFIED | All 5 symbols present and substantive; 22 unit tests pass against real implementation |
| `src/bot/webhook.py` | Imports formatter, calls format_release, unpacks 2-tuple from resolve | VERIFIED | Line 14: `from bot.formatter import ReleasePayload, format_release`; line 44: 2-tuple unpack; line 51: conditional template pass-through |
| `src/bot/router.py` | ChannelRouter.resolve() returning tuple[list[str], str or None] | VERIFIED | Both Form A (list) and Form B (dict) handled; `_routes` typed as `dict[str, tuple[list[str], str | None]]`; 12 tests pass |
| `src/bot/cli.py` | --artifacts NAME=URL repeatable argument, included in payload | VERIFIED | Gap resolved: `artifact_name, artifact_url = item.split("=", 1)` on line 61; `url` variable (line 51) is only assigned once; `httpx.post(url, ...)` targets the webhook endpoint; 4 CLI artifact tests pass |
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
| `channels.yaml` | `src/bot/router.py` | `projects.<name>.template` key loaded from YAML | WIRED | router.py lines 47-48: `value.get("template", None)`; channels.yaml documents both Form A and Form B with template |
| `src/bot/cli.py` | webhook endpoint | `httpx.post(url, ...)` where `url = webhook_url.rstrip("/") + "/webhook"` | WIRED | `url` assigned once at line 51; `artifact_name, artifact_url` loop variables (line 61) do not shadow it; `httpx.post(url, ...)` at line 72 targets correct endpoint |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `src/bot/formatter.py::format_release` | `payload` (ReleasePayload) | POST /webhook JSON body parsed by FastAPI/Pydantic | Yes — Pydantic model validated from request body, not static | FLOWING |
| `src/bot/webhook.py::handle_webhook` | `text` | `format_release(payload, ...)` with real payload fields | Yes — rendered from actual request data after HTML escaping | FLOWING |
| `src/bot/router.py::ChannelRouter` | `_routes` | YAML file read at `__init__` via `yaml.safe_load` | Yes — live file read; dict/list parsing | FLOWING |
| `src/bot/cli.py::main` | `artifacts` (list of dicts) | `args.artifacts` parsed from CLI arguments via argparse `action="append"` | Yes — built from real CLI input; each `artifact_name, artifact_url = item.split("=", 1)` extracts from user-supplied strings | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full test suite | `python -m pytest tests/ -v` | 73 passed, 0 failed | PASS |
| Artifact anchor rendering | `test_formatter.py::test_format_release_one_artifact_renders_anchor` | PASSED | PASS |
| HTML injection escape | `test_formatter.py::test_format_release_escapes_project_html` | PASSED | PASS |
| Custom template applied end-to-end | `test_webhook_template_override.py::test_custom_template_applied_when_resolve_returns_template` | PASSED | PASS |
| CLI --artifacts included in payload | `test_cli.py::TestCliArtifacts::test_artifacts_included_in_payload` | PASSED | PASS |
| CLI --artifacts with query-string "=" preserved | `test_cli.py::TestCliArtifacts::test_artifacts_url_with_equals_in_query_string` | PASSED | PASS |
| CLI --artifacts bad format exits 1 | `test_cli.py::TestCliArtifacts::test_artifacts_bad_format_exits_1` | PASSED | PASS |
| CLI no --artifacts sends empty list | `test_cli.py::TestCliArtifacts::test_no_artifacts_omitted_from_payload` | PASSED | PASS |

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

No blockers. No `TBD`, `FIXME`, or `XXX` debt markers found in any modified source files. No stub patterns in production code paths.

### Human Verification Required

None. All critical behaviors are verifiable programmatically and confirmed by the 73-test suite.

### Gap Closure Summary

**1 gap closed (was BLOCKER, now RESOLVED):**

**CLI artifact delivery — variable shadow eliminated.** The previously reported shadowing of `url` (line 51) by `name, url = item.split("=", 1)` (old line 61) is gone. The fix renames the loop variables to `artifact_name, artifact_url` (line 61). Confirmation:

- `url` appears exactly once as an assignment target in `main()` — line 51: `url = webhook_url.rstrip("/") + "/webhook"`
- `httpx.post(url, ...)` at line 72 now always targets the webhook endpoint, regardless of how many `--artifacts` arguments are passed
- `TestCliArtifacts::test_artifacts_included_in_payload` intercepts the `httpx.post` call and asserts the payload contains both artifacts — this test would have failed under the old shadowing bug

All 11 must-haves are now fully verified. The phase goal is achieved.

---

_Verified: 2026-06-14T00:00:00Z_
_Verifier: Claude (gsd-verifier)_
