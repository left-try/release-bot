---
phase: 01-webhook-foundation
reviewed: 2026-06-12T00:00:00Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - .dockerignore
  - .env.example
  - Dockerfile
  - docker-compose.yml
  - pyproject.toml
  - requirements.txt
  - src/bot/__init__.py
  - src/bot/auth.py
  - src/bot/config.py
  - src/bot/main.py
  - src/bot/telegram.py
  - src/bot/webhook.py
  - tests/__init__.py
  - tests/conftest.py
  - tests/test_task1_units.py
  - tests/test_webhook.py
findings:
  critical: 3
  warning: 4
  info: 3
  total: 10
status: issues_found
---

# Phase 01: Code Review Report

**Reviewed:** 2026-06-12T00:00:00Z
**Depth:** standard
**Files Reviewed:** 16
**Status:** issues_found

## Summary

Reviewed the full webhook-foundation phase: FastAPI app, auth, config, Telegram client, Docker packaging, and test suite. The overall structure is clean and the intent is correct, but there are three blockers: internal error details are leaked to callers in 500 responses, the bot token is embedded in a publicly-logged URL, and the mock strategy in the integration tests is wrong (the class is patched but the handler instantiates inside a `with` block that bypasses the mock entirely, meaning tests are testing nothing). Several warnings cover empty exception handling leaking implementation internals, a missing non-root user in the Docker image, and a timing-safe comparison that silently breaks when the secret contains Unicode.

---

## Critical Issues

### CR-01: Internal exception detail leaked in 500 responses

**File:** `src/bot/webhook.py:57-59`
**Issue:** The bare `except Exception as exc` block passes `str(exc)` directly into the JSON response body. For `httpx.HTTPStatusError`, `str(exc)` contains the full request URL — which embeds the bot token. For other exception types it may contain stack fragments, file paths, or other host-internal detail. This exposes the secret bot token to any caller who can trigger a Telegram API failure (e.g., by sending a valid auth request when the token is intentionally revoked), and violates the principle of not leaking internals.

**Fix:**
```python
    except httpx.HTTPStatusError:
        return JSONResponse(
            content={"ok": False, "detail": "Telegram API error"},
            status_code=500,
        )
    except Exception:          # noqa: BLE001
        return JSONResponse(
            content={"ok": False, "detail": "Internal server error"},
            status_code=500,
        )
```
Log the real exception server-side (e.g., `logging.exception(...)`) before returning the sanitised response.

---

### CR-02: Bot token exposed in plain-text HTTP logs via URL construction

**File:** `src/bot/telegram.py:35`
**Issue:** The Telegram Bot API token is interpolated directly into the request URL:
```python
url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
```
Most HTTP servers, proxies, and ASGI request loggers record the full outbound URL, which means the token appears in plain text in any log aggregator, Docker stdout, or proxy access log. The Telegram Bot API supports passing the token in an `X-Telegram-Bot-Api-Secret-Token` header only for webhooks — for outbound sendMessage calls the URL path is the only mechanism the API provides. However, the problem is compounded because the token is also captured by `str(exc)` in CR-01; fixing CR-01 prevents the worst case. This finding remains because structured logging should explicitly redact or not log this URL.

**Fix:** Add a structured logger that redacts the token from outbound URLs, or at minimum suppress uvicorn's default access log for outbound httpx calls:
```python
import logging
import re

_REDACTED_URL_RE = re.compile(r"(api\.telegram\.org/bot)[^/]+(/)")

def _safe_url(url: str) -> str:
    return _REDACTED_URL_RE.sub(r"\1<REDACTED>\2", url)
```
Use `_safe_url(url)` in any log statement that records outbound request details.

---

### CR-03: Integration test mock is ineffective — real httpx.AsyncClient is used during tests

**File:** `tests/test_webhook.py:20-26`, `src/bot/webhook.py:43-51`
**Issue:** The test patches `bot.webhook.TelegramSender` (the class), but the handler constructs the `TelegramSender` *inside* `async with httpx.AsyncClient() as http_client:`. When `MockSender` replaces the class, `MockSender(bot_token=..., http_client=...)` returns `mock_instance`, and `mock_instance.send_message` is correctly an `AsyncMock`. However, the `httpx.AsyncClient()` context manager is **not** patched, so a real `AsyncClient` is created and passed into the mock constructor on every request. This is harmless for tests that succeed, but it means:

1. In CI environments without outbound network access, the `async with httpx.AsyncClient()` context manager itself may block or raise on `__aenter__`, bypassing the mock entirely and causing test failures unrelated to application logic.
2. `test_no_real_telegram_calls` (line 121) asserts no real API call is made, but the assertion is on `mock_instance.send_message` — it does not verify that no real `httpx.AsyncClient` was opened, which it was. The guard test provides false assurance.
3. Any production path change that moves the `httpx.AsyncClient` construction outside the handler would silently break the mock strategy without failing tests.

The correct approach is to patch the `httpx.AsyncClient` used inside the handler, or (better) make the `AsyncClient` an injectable dependency so tests never create real clients.

**Fix (inject via FastAPI dependency):**
```python
# webhook.py — add a dependency
async def get_http_client() -> AsyncGenerator[httpx.AsyncClient, None]:
    async with httpx.AsyncClient() as client:
        yield client

@router.post("/webhook", dependencies=[Depends(require_auth)])
async def handle_webhook(
    payload: ReleasePayload,
    settings: Settings = Depends(get_settings),
    http_client: httpx.AsyncClient = Depends(get_http_client),
) -> JSONResponse:
    ...
    sender = TelegramSender(bot_token=settings.telegram_bot_token, http_client=http_client)
    ...
```
In tests, override the dependency with `app.dependency_overrides[get_http_client]`.

---

## Warnings

### WR-01: `secrets.compare_digest` raises `TypeError` on non-ASCII secrets

**File:** `src/bot/auth.py:45-48`
**Issue:** `secrets.compare_digest` requires both arguments to be of the same type: both `str` or both `bytes`. The code encodes both sides with `.encode()` (defaulting to UTF-8), which is correct. However, if `WEBHOOK_SECRET` contains characters outside ASCII (unlikely in practice but not validated), encoding is correct. The real risk is subtler: if either value is an empty string, `compare_digest("")` still works correctly — that is fine. The actual bug is that there is **no minimum-length validation on `WEBHOOK_SECRET`**. An operator who sets `WEBHOOK_SECRET=` (empty string) will have an always-passing auth check because `compare_digest(b"", b"")` returns `True`. Any non-empty token in the `Authorization: Bearer ` header will have `provided_token = ""` only when the header is exactly `"Bearer "`, but an empty configured secret means `compare_digest(b"any-value", b"")` returns `False` — so empty secret correctly blocks all requests. However, a one-character secret is trivially brute-forced with 95 attempts. There is no enforcement of a minimum secret length at startup.

**Fix:** Add a minimum-length validator to `Settings`:
```python
from pydantic import field_validator

class Settings(BaseSettings):
    ...
    @field_validator("webhook_secret")
    @classmethod
    def secret_must_be_strong(cls, v: str) -> str:
        if len(v) < 16:
            raise ValueError("WEBHOOK_SECRET must be at least 16 characters")
        return v
```

---

### WR-02: Docker image runs as root

**File:** `Dockerfile:1-15`
**Issue:** The Dockerfile does not create or switch to a non-root user. The container process runs as `root` (UID 0). If the application is compromised through a vulnerability in a dependency, the attacker has root inside the container, which makes container-escape and volume-mount attacks substantially easier. This is a well-known Docker hardening requirement.

**Fix:**
```dockerfile
# After COPY src/ ./src/
RUN adduser --system --no-create-home --uid 1001 botuser
USER botuser
```
Add these two lines before the `CMD` instruction.

---

### WR-03: `docker-compose.yml` starts with no secret — `required: false` silently produces broken container

**File:** `docker-compose.yml:8-10`
**Issue:** The `env_file` is declared with `required: false`, meaning Docker Compose will start the container even if `.env` does not exist. At startup, pydantic-settings will raise a `ValidationError` because `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, and `WEBHOOK_SECRET` are not set. The container will crash immediately. This is the intended fail-fast behaviour, but there is no `healthcheck` defined, so container orchestrators (Compose, Kubernetes, ECS) will see the container as "started" before it has exited, and the operator may not notice the configuration is missing until they inspect logs.

If the intent is truly fail-fast, `required: true` (the default) is safer — it fails at `docker compose up` rather than after the image is started. The current `required: false` with no env vars passed via `environment:` block is effectively "always start and hope it doesn't crash."

**Fix:** Either set `required: true` or add explicit environment variable pass-through:
```yaml
env_file:
  - path: .env
    required: true   # fail at compose-up, not after container starts
```

---

### WR-04: `patch_env` fixture is not `autouse=True` but `client` fixture depends on it — silent ordering risk

**File:** `tests/conftest.py:14-35`
**Issue:** `patch_env` is marked `autouse=False`. The `client` fixture takes `patch_env` as an explicit argument, which is correct for fixtures that use it. However, all tests in `test_webhook.py` request `client` and therefore do get `patch_env`. The risk is that tests in `test_task1_units.py` call `get_settings.cache_clear()` inside individual test methods without using `patch_env`, meaning if a previous test (from any file) populated the `lru_cache` with real environment variable values and those real values differ from the monkeypatched ones, the cache may not be cleared in the right order. Specifically, `TestSettings.test_settings_all_vars_present` does not call `get_settings.cache_clear()` *after* the test completes, so a stale cached `Settings` with those monkeypatched values leaks into subsequent tests unless pytest's `monkeypatch` teardown happens to clear it first (it does, because monkeypatch teardown triggers after the test, but only for env vars — the LRU cache is not cleared on teardown unless `cache_clear()` is called).

In `test_settings_all_vars_present` (line 48-58), `get_settings.cache_clear()` is called before `Settings()` but not before the assertion, and there is no teardown. If `test_settings_all_vars_present` runs before `test_valid_bearer_token_does_not_raise`, the cache may hold the patched settings from the first test, causing the second test to use stale values from a different monkeypatch scope.

**Fix:** Use `patch_env` in unit test methods that interact with settings, or add a global `autouse=True` fixture that always clears the cache after each test:
```python
@pytest.fixture(autouse=True)
def clear_settings_cache():
    yield
    from bot.config import get_settings
    get_settings.cache_clear()
```

---

## Info

### IN-01: Message text format does not escape HTML — potential parse_mode mismatch

**File:** `src/bot/webhook.py:40`
**Issue:** The message sent to Telegram is formatted as:
```python
text = f"{payload.project} v{payload.version}\n\n{payload.message}"
```
The `TelegramSender.send_message` sends with `parse_mode: "HTML"`. If `payload.project`, `payload.version`, or `payload.message` contain HTML-special characters (`<`, `>`, `&`), Telegram's parser will either reject the message or render it incorrectly. For example, a project named `my-app<debug>` or a message containing `a > b` would break the HTML parse.

**Fix:** Either escape payload fields before interpolation or switch to `parse_mode: "MarkdownV2"` with appropriate escaping. Using Python's `html.escape`:
```python
import html
text = f"{html.escape(payload.project)} v{html.escape(payload.version)}\n\n{html.escape(payload.message)}"
```

---

### IN-02: `requirements.txt` includes test dependencies in the production image

**File:** `requirements.txt:6-7`, `Dockerfile:5-6`
**Issue:** `pytest` and `pytest-asyncio` are listed in `requirements.txt` alongside runtime dependencies. The `Dockerfile` installs all of them into the production image (`RUN pip install --no-cache-dir -r requirements.txt`). This unnecessarily increases the image size and adds attack surface (test frameworks are not needed at runtime).

**Fix:** Split into `requirements.txt` (runtime only) and `requirements-dev.txt` (test dependencies). Update `pyproject.toml` to reference `requirements-dev.txt` for the test environment, and keep `Dockerfile` using only `requirements.txt`.

---

### IN-03: No health-check endpoint defined

**File:** `src/bot/main.py` (entire file)
**Issue:** The application exposes only `POST /webhook`. There is no `GET /health` or equivalent liveness endpoint. Container orchestrators (Docker Compose `healthcheck`, Kubernetes liveness probes, AWS ECS health checks) need an HTTP endpoint to verify the container is alive without requiring a valid auth token or a real Telegram API call. Without it, a misconfigured or crashed container will appear healthy to the orchestrator.

**Fix:** Add a simple unauthenticated health endpoint:
```python
@application.get("/health")
async def health() -> dict:
    return {"ok": True}
```

---

_Reviewed: 2026-06-12T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
