# Walking Skeleton: TG Release Bot

**Phase:** 01 — Webhook Foundation
**Created:** 2026-06-12

This document records the architectural decisions made during Phase 1 that all subsequent phases build on without renegotiating.

---

## Stack Decisions

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Language | Python 3.12 | Project constraint (CLAUDE.md) |
| Web framework | FastAPI | Async-native, minimal overhead, OpenAPI docs free, ideal for webhook receivers |
| Telegram delivery | Raw `httpx` calls to Telegram Bot API | No heavy SDK needed for v1; direct HTTP is transparent and testable |
| Auth | `Authorization: Bearer <token>` header, `secrets.compare_digest` | ASVS L1 timing-safe comparison; shared secret per DEPLOY-03 |
| Config / env | `pydantic-settings` + `python-dotenv` | Typed env-var parsing; no hardcoded values |
| Async HTTP client | `httpx` (async) | Used for Telegram API calls and tests; consistent across the codebase |
| Testing | `pytest` + `pytest-asyncio` + `httpx.AsyncClient` | Full async test support; test the real app via ASGI transport |
| Containerisation | Docker, `python:3.12-slim` | Project constraint (CLAUDE.md) |
| Dependency management | `pip` + `requirements.txt` | Simple, universal, no build-tool lock-in |

---

## Directory Layout

```
release-bot/
  src/
    bot/
      __init__.py
      main.py          # FastAPI app factory, lifespan, route registration
      config.py        # pydantic-settings Settings model
      auth.py          # Bearer-token dependency (timing-safe)
      telegram.py      # TelegramSender — async send_message()
      webhook.py       # POST /webhook route handler
  tests/
    __init__.py
    conftest.py        # pytest fixtures (app, async client, env patching)
    test_webhook.py    # Integration tests for the /webhook endpoint
  Dockerfile
  docker-compose.yml
  requirements.txt
  .env.example
```

---

## Endpoint Contract

```
POST /webhook
Authorization: Bearer <WEBHOOK_SECRET>
Content-Type: application/json

{
  "project": "my-app",
  "version": "1.2.3",
  "message": "Release notes text"
}

200 OK  → { "ok": true,  "detail": "Message sent to Telegram" }
401     → { "ok": false, "detail": "Unauthorized" }
422     → FastAPI validation error (malformed body)
500     → { "ok": false, "detail": "<error description>" }
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `TELEGRAM_BOT_TOKEN` | Yes | Bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | Yes | Target channel/chat ID (Phase 1 hardcoded; Phase 2 replaces with config-driven routing) |
| `WEBHOOK_SECRET` | Yes | Shared secret for Authorization header |
| `HOST` | No | Bind host (default `0.0.0.0`) |
| `PORT` | No | Bind port (default `8080`) |

---

## Architectural Constraints (carry forward)

1. **No hardcoded secrets.** All secrets via env vars. Enforced by pydantic-settings validation at startup.
2. **Auth before processing.** The Bearer-token dependency runs before the request body is read or any Telegram API call is made.
3. **JSON responses everywhere.** All HTTP responses — including errors — return `application/json` with `{"ok": bool, "detail": str}`.
4. **Async throughout.** FastAPI + httpx async; do not introduce sync blocking I/O.
5. **Telegram coupling is isolated.** `telegram.py` is the only file that calls the Telegram API. Phase 2 routing and Phase 3 formatting inject into this layer.
6. **Config is validated at startup.** Missing required env vars raise a `ValidationError` before the server accepts connections.

---

## Phase Build-On Map

| Phase | Extends |
|-------|---------|
| Phase 2: Routing | Replace `TELEGRAM_CHAT_ID` env var with YAML config routing in `telegram.py`; add `config_loader.py`; add CLI wrapper |
| Phase 3: Notifications | Add `formatter.py`; inject structured payload into `telegram.py`; support per-project template overrides |
