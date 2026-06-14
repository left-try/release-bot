---
phase: 02-routing-and-cli
plan: "01"
subsystem: api
tags: [pyyaml, fastapi, asyncio, fanout, routing, telegram]

# Dependency graph
requires:
  - phase: 01-skeleton
    provides: "TelegramSender, Settings (telegram_bot_token, webhook_secret), auth middleware, FastAPI app factory"
provides:
  - "ChannelRouter class — loads YAML config at init, resolves project→list[str] channel IDs, raises FileNotFoundError/KeyError"
  - "Settings.routing_config_path field — replaces telegram_chat_id; required env var ROUTING_CONFIG_PATH"
  - "handle_webhook fanout — asyncio.gather parallel sends to all channels; per-channel results in response"
  - "Startup validation — lifespan constructs ChannelRouter to fail fast if config file is missing"
affects: [03-cli-sender, docker, integration-testing]

# Tech tracking
tech-stack:
  added: [pyyaml>=6]
  patterns:
    - "ChannelRouter: load-once-at-init, resolve-per-request (class encapsulates YAML parse)"
    - "asyncio.gather fanout with per-channel exception capture (best-effort delivery)"
    - "Settings(_env_file=None) pattern in tests to bypass .env file for isolation"
    - "conftest.pytest_configure hook to redirect tmp_path to project-local .pytest_tmp (Windows permission workaround)"

key-files:
  created:
    - src/bot/router.py
    - tests/test_router.py
    - tests/test_webhook_routing.py
  modified:
    - src/bot/config.py
    - src/bot/webhook.py
    - src/bot/main.py
    - tests/conftest.py
    - tests/test_task1_units.py
    - tests/test_webhook.py
    - requirements.txt
    - .env
    - .env.example
    - .gitignore
    - pyproject.toml

key-decisions:
  - "D-01: Config format YAML (pyyaml 6.x, yaml.safe_load enforced for T-02-01)"
  - "D-02: Config path from env var ROUTING_CONFIG_PATH (required, no default)"
  - "D-03: Flat projects map: projects: { myapp: ['-100123', '-100456'] }"
  - "D-04: Fail fast at startup — lifespan constructs ChannelRouter; FileNotFoundError exits process"
  - "D-05: Best-effort fanout — asyncio.gather with per-channel exception capture"
  - "D-06: HTTP 200 if ≥1 channel succeeded; HTTP 500 if all failed; HTTP 404 for unknown project"
  - "SECURITY: 404 response contains only 'Unknown project: X' — no channel IDs or other project names leaked (T-02-02)"
  - "SECURITY: 500 response per-channel error field is str(exc) only — no stack traces (T-02-03)"
  - "test_webhook.py updated alongside refactor — existing behavior tests adapted to new fanout response shape"

patterns-established:
  - "Router class pattern: __init__ loads config, resolve() raises KeyError on unknown project"
  - "Fanout pattern: asyncio.gather + inner async def send_to_channel with exception capture"
  - "Test isolation: Settings(_env_file=None) prevents .env file interference in unit tests"
  - "conftest.pytest_configure: override basetemp to project-local path for Windows compatibility"

requirements-completed: [ROUT-01, ROUT-02, ROUT-03, ROUT-04]

# Metrics
duration: 35min
completed: 2026-06-14
---

# Phase 02 Plan 01: ChannelRouter + Webhook Fanout Summary

**YAML-driven ChannelRouter resolving project names to Telegram channel lists, with asyncio.gather fanout delivering parallel per-channel sends and per-channel result detail in HTTP responses**

## Performance

- **Duration:** ~35 min
- **Started:** 2026-06-14T00:00:00Z
- **Completed:** 2026-06-14T00:35:00Z
- **Tasks:** 2 (both TDD — RED/GREEN cycles)
- **Files modified:** 11

## Accomplishments

- Created `ChannelRouter` class that loads `channels.yaml` at `__init__` time using `yaml.safe_load` (security: prevents YAML deserialization exploits), resolves project names to `list[str]` channel IDs, and raises typed exceptions (`FileNotFoundError` on missing file, `KeyError` on unknown project)
- Updated `Settings` to replace `telegram_chat_id` with `routing_config_path: str` (required env var `ROUTING_CONFIG_PATH`), and extended the FastAPI `lifespan` to construct `ChannelRouter` at startup for fail-fast validation
- Replaced single-channel webhook handler with `asyncio.gather` fanout: unknown project returns 404 (no channel data leaked), ≥1 success returns 200 with `"Sent to N/M channels"` detail and per-channel results, all-fail returns 500

## Task Commits

Note: This plan was executed without per-task commits per orchestrator instructions ("Do NOT commit — the orchestrator handles commits after review").

## Files Created/Modified

- `src/bot/router.py` — New: ChannelRouter class; yaml.safe_load; FileNotFoundError/KeyError raises
- `src/bot/config.py` — Modified: removed `telegram_chat_id`, added `routing_config_path: str`
- `src/bot/webhook.py` — Modified: asyncio.gather fanout replacing single-channel send
- `src/bot/main.py` — Modified: lifespan now constructs ChannelRouter for startup validation
- `tests/test_router.py` — New: 8 unit tests for ChannelRouter + Settings routing field
- `tests/test_webhook_routing.py` — New: 5 integration tests for fanout behavior
- `tests/conftest.py` — Modified: routing_config_file fixture, patch_env updated, pytest_configure basetemp hook
- `tests/test_task1_units.py` — Modified: removed telegram_chat_id tests, updated Settings/auth tests
- `tests/test_webhook.py` — Modified: updated existing tests to use new fanout response shape + ChannelRouter mock
- `requirements.txt` — Modified: added `pyyaml>=6,<7`
- `.env` — Modified: replaced TELEGRAM_CHAT_ID with ROUTING_CONFIG_PATH=channels.yaml
- `.env.example` — Modified: updated to reflect new env var schema
- `.gitignore` — Modified: added `.pytest_tmp/`
- `pyproject.toml` — No net change (tmp_path settings added then removed; reverted to original)

## Decisions Made

- Used `yaml.safe_load` exclusively (security requirement T-02-01 — prevents arbitrary Python object deserialization from crafted YAML)
- 404 response detail is `"Unknown project: 'X'"` only — no channel IDs, config path, or other project names exposed (T-02-02)
- Per-channel error field in results is `str(exc)` only — no stack traces or internal config in HTTP responses (T-02-03)
- Updated `test_webhook.py` alongside the webhook refactor — the response shape changed from `"Message sent to Telegram"` to `"Sent to 1/1 channels"`, requiring test updates to stay accurate
- Used `Settings(_env_file=None)` in unit tests rather than patching the `.env` file path — cleaner test isolation without filesystem side effects
- Added `pytest_configure` hook in `conftest.py` to redirect `tmp_path` basetemp to project-local `.pytest_tmp/` — resolves Windows `AppData/Temp/pytest-of-Ivan` permission lock issue

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Added `Settings(_env_file=None)` to unit tests that check for missing required fields**
- **Found during:** Task 1 (Settings + ChannelRouter implementation)
- **Issue:** Tests calling `Settings()` without all required env vars were not raising `ValidationError` because the `.env` file (which contains `TELEGRAM_BOT_TOKEN`, `WEBHOOK_SECRET`) was being loaded by pydantic-settings, satisfying the missing vars. The tests passed even when `monkeypatch.delenv` removed vars from the OS environment.
- **Fix:** Updated all "missing field" tests to use `Settings(_env_file=None)` to bypass `.env` loading. This correctly tests the ValidationError behavior.
- **Files modified:** `tests/test_task1_units.py`, `tests/test_router.py`
- **Verification:** All 31 tests pass

**2. [Rule 1 - Bug] Fixed `.env` file still containing removed `TELEGRAM_CHAT_ID` field**
- **Found during:** Task 1 (Settings update)
- **Issue:** `.env` had `TELEGRAM_CHAT_ID=-1003966072166` — when pydantic-settings loaded it, the extra field caused `ValidationError: Extra inputs are not permitted` because pydantic strict mode rejects unknown fields.
- **Fix:** Updated `.env` to remove `TELEGRAM_CHAT_ID` and add `ROUTING_CONFIG_PATH=channels.yaml`. Updated `.env.example` to match new schema.
- **Files modified:** `.env`, `.env.example`
- **Verification:** All tests pass; no extra-field validation errors

**3. [Rule 1 - Bug] Fixed Windows `tmp_path` permission error via `pytest_configure` hook**
- **Found during:** Task 1 (test execution)
- **Issue:** `C:\Users\Ivan\AppData\Local\Temp\pytest-of-Ivan` directory was inaccessible (PermissionError on `os.scandir`) from a previous test run lock. pytest's `tmp_path` fixture was failing at setup for all tests using `tmp_path`.
- **Fix:** Added `pytest_configure` hook in `conftest.py` to set `config.option.basetemp` to a project-local `.pytest_tmp/` directory. Added `.pytest_tmp/` to `.gitignore`.
- **Files modified:** `tests/conftest.py`, `.gitignore`
- **Verification:** All 31 tests pass without `--basetemp` flag

**4. [Rule 1 - Bug] Updated `test_webhook.py` for new fanout response shape**
- **Found during:** Task 2 (webhook refactor)
- **Issue:** `test_valid_request_returns_200` asserted `body["detail"] == "Message sent to Telegram"` — the old single-channel response. After fanout, the response is `{"ok": true, "detail": "Sent to 1/1 channels", "results": [...]}`. Also `test_no_real_telegram_calls` failed because it didn't mock `ChannelRouter.resolve`.
- **Fix:** Updated `test_webhook.py` to patch both `ChannelRouter` and `TelegramSender`, assert `"1/1"` in `body["detail"]`, and assert `send_message` called once.
- **Files modified:** `tests/test_webhook.py`
- **Verification:** All 7 existing webhook tests pass

---

**Total deviations:** 4 auto-fixed (3 Rule 1 bugs, 1 Rule 1 test adaptation)
**Impact on plan:** All fixes necessary for correct behavior. No scope creep. The `test_webhook.py` update was unavoidable — the API contract changed and the tests needed to reflect reality.

## Issues Encountered

- Windows `tmp_path` permission error required a `conftest.py` hook solution rather than a pyproject.toml setting (pytest 8.2.2 does not support `basetemp` as an ini option — it is CLI-only)

## Known Stubs

None — all routing paths are wired end-to-end. The `channels.yaml` path from `ROUTING_CONFIG_PATH` is a real file; no hardcoded empty data flows to the handler.

## Threat Flags

No new threat surface beyond the plan's documented threat model. All T-02-01 through T-02-06 mitigations are implemented:
- T-02-01: `yaml.safe_load` used exclusively
- T-02-02: 404 detail is `"Unknown project: 'X'"` only
- T-02-03: Error fields are `str(exc)` only (no stack traces)
- T-02-06: Auth runs before routing; project names resolved against allowlist only

## User Setup Required

**Environment variable change required:**

Replace `TELEGRAM_CHAT_ID` with `ROUTING_CONFIG_PATH` pointing to a `channels.yaml` file:

```bash
# channels.yaml format:
projects:
  myapp:
    - "-100123456789"
    - "-100987654321"
  other-project:
    - "-100111222333"
```

Set `ROUTING_CONFIG_PATH=/app/channels.yaml` (or the path where you mount the config in Docker).

## Next Phase Readiness

- ChannelRouter is ready for reuse in the CLI sender (Phase 2, Plan 2)
- Fanout handler is production-ready: parallel sends, per-channel results, typed error responses
- All 31 tests pass (31 = 8 router + 12 task1-units + 7 webhook regression + 5 routing)

## Self-Check: PASSED

- `src/bot/router.py` — FOUND
- `src/bot/config.py` — FOUND (routing_config_path present, telegram_chat_id absent)
- `src/bot/webhook.py` — FOUND (ChannelRouter + asyncio.gather present)
- `src/bot/main.py` — FOUND (ChannelRouter import + lifespan validation present)
- `tests/test_router.py` — FOUND (8 tests)
- `tests/test_webhook_routing.py` — FOUND (5 tests)
- `tests/conftest.py` — FOUND (routing_config_file fixture + pytest_configure hook)
- `tests/test_task1_units.py` — FOUND (updated, telegram_chat_id tests removed)
- `.planning/phases/02-routing-and-cli/02-01-SUMMARY.md` — FOUND
- `python -m pytest tests/ -v` — 31 passed, 0 failed, 0 errors

---
*Phase: 02-routing-and-cli*
*Completed: 2026-06-14*
