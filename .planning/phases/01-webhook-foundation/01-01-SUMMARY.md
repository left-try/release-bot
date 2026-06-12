---
phase: 01-webhook-foundation
plan: "01"
subsystem: core-webhook
tags:
  - fastapi
  - pydantic-settings
  - httpx
  - telegram-bot-api
  - tdd
  - auth
dependency_graph:
  requires: []
  provides:
    - POST /webhook endpoint
    - bot.config.Settings
    - bot.config.get_settings
    - bot.auth.require_auth
    - bot.telegram.TelegramSender
    - bot.webhook.router
    - bot.webhook.ReleasePayload
    - bot.main.app
    - bot.main.create_app
  affects: []
tech_stack:
  added:
    - fastapi>=0.111,<1
    - uvicorn>=0.29,<1
    - httpx>=0.27,<1
    - pydantic-settings>=2.2,<3
    - python-dotenv>=1.0,<2
    - pytest>=8,<9
    - pytest-asyncio>=0.23,<1
  patterns:
    - FastAPI dependency injection via Depends()
    - pydantic-settings BaseSettings for typed env-var validation
    - secrets.compare_digest for timing-safe token comparison
    - httpx.AsyncClient injected into TelegramSender (testability)
    - Custom HTTPException handler to enforce {"ok", "detail"} response shape
    - pytest-asyncio with asyncio_mode=auto and ASGITransport for integration tests
key_files:
  created:
    - requirements.txt
    - .env.example
    - pyproject.toml
    - src/bot/__init__.py
    - src/bot/config.py
    - src/bot/auth.py
    - src/bot/telegram.py
    - src/bot/webhook.py
    - src/bot/main.py
    - tests/__init__.py
    - tests/conftest.py
    - tests/test_task1_units.py
    - tests/test_webhook.py
  modified: []
decisions:
  - "Custom HTTPException handler added to main.py to enforce {\"ok\": bool, \"detail\": str} shape on all HTTP error responses, matching the architectural constraint in SKELETON.md"
  - "TelegramSender accepts injected httpx.AsyncClient to keep it testable without network calls"
  - "pyproject.toml used for pytest configuration (asyncio_mode=auto, pythonpath=src)"
metrics:
  duration: "5m"
  completed_date: "2026-06-12"
  tasks_completed: 2
  files_created: 13
  tests_added: 18
---

# Phase 01 Plan 01: Walking Skeleton (Webhook + Core Modules) Summary

FastAPI walking skeleton with authenticated POST /webhook that validates Bearer token, sends Telegram messages via injected httpx client, and returns {"ok", "detail"} JSON on all paths.

## What Was Built

| Module | Description |
|--------|-------------|
| `src/bot/config.py` | pydantic-settings `Settings` model with `lru_cache` factory; raises ValidationError at startup if TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, or WEBHOOK_SECRET are absent |
| `src/bot/auth.py` | FastAPI `require_auth` dependency using `secrets.compare_digest` for timing-safe Bearer token validation; 401 + WWW-Authenticate header on failure |
| `src/bot/telegram.py` | `TelegramSender` class with `send_message(chat_id, text)` posting to Telegram Bot API; client injected for testability |
| `src/bot/webhook.py` | `POST /webhook` route with `ReleasePayload` Pydantic model; formats and sends message, returns 200/500 JSON |
| `src/bot/main.py` | `create_app()` factory; registers router; custom HTTPException handler for consistent JSON error shape |
| `requirements.txt` | Pinned dependencies for fastapi, uvicorn, httpx, pydantic-settings, python-dotenv, pytest, pytest-asyncio |
| `.env.example` | Documents all required env vars with placeholder values |
| `pyproject.toml` | pytest config: asyncio_mode=auto, testpaths=tests, pythonpath=src |

## Test Coverage

18 tests across 2 files, all passing:

- **tests/test_task1_units.py** (11 tests): Settings validation on missing env vars, require_auth token acceptance/rejection, compare_digest source assertion, TelegramSender HTTP call verification
- **tests/test_webhook.py** (7 tests): 6 endpoint behaviors + guard that no real Telegram API calls are made

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] FastAPI default HTTPException response shape did not match spec**
- **Found during:** Task 2 (GREEN phase) — tests `test_missing_auth_returns_401` and `test_wrong_token_returns_401` failed
- **Issue:** FastAPI's default HTTPException handler returns `{"detail": "Unauthorized"}`, but the spec and SKELETON.md architectural constraint require all responses to use `{"ok": bool, "detail": str}`
- **Fix:** Added `@application.exception_handler(HTTPException)` in `create_app()` that wraps all HTTP exceptions as `{"ok": False, "detail": exc.detail}`
- **Files modified:** `src/bot/main.py`
- **Commit:** cf5df29

## TDD Gate Compliance

Both tasks followed the RED/GREEN cycle:

- **Task 1 RED:** `tests/test_task1_units.py` written first → ModuleNotFoundError confirmed RED
- **Task 1 GREEN:** `src/bot/config.py`, `src/bot/auth.py`, `src/bot/telegram.py` implemented → 11 tests pass
- **Task 2 RED:** `tests/test_webhook.py` written first → ModuleNotFoundError confirmed RED  
- **Task 2 GREEN:** `src/bot/webhook.py`, `src/bot/main.py` implemented → 7 tests pass

Commit sequence: `feat(01-01): scaffold...` (Task 1) → `feat(01-01): add webhook route...` (Task 2)

## Known Stubs

None — all paths are wired end-to-end. The walking skeleton is fully functional.

## Threat Flags

No new security-relevant surfaces beyond those documented in the plan's threat model.

## Self-Check: PASSED

Files confirmed present:
- src/bot/config.py: FOUND
- src/bot/auth.py: FOUND
- src/bot/telegram.py: FOUND
- src/bot/webhook.py: FOUND
- src/bot/main.py: FOUND
- requirements.txt: FOUND
- .env.example: FOUND
- tests/test_webhook.py: FOUND

Commits confirmed:
- d5737db: feat(01-01): scaffold project... FOUND
- cf5df29: feat(01-01): add webhook route... FOUND

Test suite: 18/18 passed
