---
phase: 02-routing-and-cli
reviewed: 2026-06-14T00:00:00Z
depth: deep
files_reviewed: 11
files_reviewed_list:
  - src/bot/router.py
  - src/bot/cli.py
  - src/bot/webhook.py
  - src/bot/config.py
  - src/bot/main.py
  - tests/test_router.py
  - tests/test_webhook_routing.py
  - tests/test_cli.py
  - tests/conftest.py
  - channels.yaml
  - pyproject.toml
  - docker-compose.yml
  - requirements.txt
findings:
  critical: 1
  warning: 4
  info: 3
  total: 8
status: issues_found
---

# Phase 02: Code Review Report

**Reviewed:** 2026-06-14  
**Depth:** deep  
**Files Reviewed:** 13  
**Status:** issues_found

---

## Summary

Phase 2 introduces `ChannelRouter` (YAML-based project→channel resolution), a `release-notify` CLI, and a fan-out webhook handler. The security baseline is mostly sound: `yaml.safe_load` is used, the 404 response does not leak channel IDs or other project names, and `WEBHOOK_SECRET` is never echoed. The fan-out semantics (HTTP 200 on partial success, 500 on total failure, 404 on unknown project) are correctly implemented.

However, there is one critical security vulnerability: the Telegram bot token is exposed in the webhook response body whenever a Telegram API call fails. There are also three warnings covering input validation gaps in the router and two packaging/API-response quality issues.

---

## Critical Issues

### CR-01: Telegram Bot Token Leaked in Webhook Response Body

**File:** `src/bot/webhook.py:72`  
**Issue:** When `TelegramSender.send_message` raises `httpx.HTTPStatusError` (e.g. the Telegram API returns a 4xx), the exception's string representation includes the full request URL — which embeds the bot token as a path component (`https://api.telegram.org/bot<TOKEN>/sendMessage`). This string is written directly into the response body under `results[n].error` and returned to every caller of `POST /webhook`.

Verified reproduction:
```
httpx.HTTPStatusError.__str__ → "Client error '400 Bad Request' for url
'https://api.telegram.org/botSECRET_TOKEN_HERE/sendMessage'\n..."
```

Any CI/CD system, proxy log, or pipeline that captures the webhook response will obtain the bot token from a routine Telegram API error.

**Fix:** Sanitize the error message before including it in the response. Strip or replace the URL, or use a generic message for Telegram transport errors:

```python
# In send_to_channel, replace:
return {"channel": chat_id, "ok": False, "error": str(exc)}

# With:
import re as _re
_TOKEN_RE = _re.compile(r"(https?://[^\s]*bot)[^/]*/")

def _sanitize_error(exc: Exception) -> str:
    """Remove bot token from httpx error messages before external exposure."""
    return _TOKEN_RE.sub(r"\1[REDACTED]/", str(exc))

# Then:
return {"channel": chat_id, "ok": False, "error": _sanitize_error(exc)}
```

Alternatively, and more simply: detect `httpx.HTTPStatusError` and return a fixed string, letting the status code carry the meaning:

```python
except httpx.HTTPStatusError as exc:
    return {
        "channel": chat_id,
        "ok": False,
        "error": f"Telegram API error: HTTP {exc.response.status_code}",
    }
except Exception as exc:  # noqa: BLE001
    return {"channel": chat_id, "ok": False, "error": str(exc)}
```

The test suite does not catch this because it mocks `TelegramSender` at the class level and never exercises the real `httpx.HTTPStatusError.__str__` path.

---

## Warnings

### WR-01: `ChannelRouter` Crashes on Empty or Non-mapping YAML File

**File:** `src/bot/router.py:21`  
**Issue:** `yaml.safe_load` returns `None` for an empty file (zero bytes or whitespace only). The following line calls `.get()` on `None`:

```python
self._routes: dict[str, list[str]] = data.get("projects", {})
```

This raises `AttributeError: 'NoneType' object has no attribute 'get'` at startup, which is an unhandled crash distinct from `FileNotFoundError`. The lifespan validator in `main.py` propagates this as an unformatted traceback rather than a clean startup-failure message.

**Fix:** Guard against non-dict YAML documents:

```python
if not isinstance(data, dict):
    raise ValueError(
        f"Routing config must be a YAML mapping at the top level, got: {type(data).__name__}"
    )
self._routes: dict[str, list[str]] = data.get("projects", {})
```

---

### WR-02: No Validation That Channel Values Are Lists — Silent Misbehavior on Malformed Config

**File:** `src/bot/router.py:21-38`  
**Issue:** There is no check that the value under each project key is a `list`. If a config author writes a scalar string (`myapp: "-100123"`) instead of a list, `resolve()` returns a string. In `webhook.py` line 74, `for cid in channels` then iterates the characters of that string (`["-", "1", "0", "0", ...]`), sending a separate Telegram API request for each character as a chat ID. This produces dozens of nonsensical API failures rather than a clear config error.

If a project key maps to `null` (`myapp: ~`), `resolve()` returns `None`, and iterating it in `asyncio.gather(*[send_to_channel(cid) for cid in channels])` raises `TypeError: 'NoneType' object is not iterable`, which is uncaught in `handle_webhook` and results in a 500 with no structured body (violating the response contract).

**Fix:** Validate channel list types in `ChannelRouter.__init__`:

```python
projects = data.get("projects", {})
if not isinstance(projects, dict):
    raise ValueError("'projects' key must be a YAML mapping")
for project_name, channels in projects.items():
    if not isinstance(channels, list) or not all(isinstance(c, str) for c in channels):
        raise ValueError(
            f"Project '{project_name}': channel list must be a list of strings, "
            f"got: {channels!r}"
        )
self._routes = projects
```

---

### WR-03: `str(KeyError)` Produces Double-Quoted Detail String in 404 Response

**File:** `src/bot/webhook.py:55`  
**Issue:** Python's `KeyError.__str__` wraps the exception argument in `repr()`, adding an extra layer of quoting. When `ChannelRouter.raise KeyError(f"Unknown project: {project!r}")` is caught and serialized via `str(exc)`, the response `detail` field contains:

```json
{"ok": false, "detail": "\"Unknown project: 'ghost'\""}
```

The extra outer double-quotes are part of the string value in JSON — the API caller receives `"Unknown project: 'ghost'"` (with literal surrounding quotes) as the detail text, which is malformed for a human-readable API message.

The test at `test_webhook_routing.py:143` passes (`assert "ghost" in body["detail"]`) because `ghost` is a substring of the double-quoted string, so the bug is masked.

**Fix:** Use `exc.args[0]` instead of `str(exc)` to get the unwrapped message:

```python
except KeyError as exc:
    return JSONResponse(
        content={"ok": False, "detail": exc.args[0]},
        status_code=404,
    )
```

---

### WR-04: `pyproject.toml` Declares `dependencies = []` — CLI Is Uninstallable as a Package

**File:** `pyproject.toml:9`  
**Issue:** The project section declares `dependencies = []`, meaning `pip install .` will install the `release-notify` CLI entry point without pulling in `httpx`, `pyyaml`, `fastapi`, or any other runtime dependency. A user installing the package from source or a wheel to use the CLI will get `ImportError: No module named 'httpx'` immediately.

**Fix:** Populate `dependencies` in `pyproject.toml` with the runtime requirements (not test tools):

```toml
[project]
dependencies = [
    "httpx>=0.27,<1",
    "fastapi[standard]>=0.111,<1",
    "uvicorn[standard]>=0.29,<1",
    "pydantic-settings>=2.2,<3",
    "python-dotenv>=1.0,<2",
    "pyyaml>=6,<7",
]
```

Move `pytest` and `pytest-asyncio` to an optional `[project.optional-dependencies]` group or remove them from `requirements.txt` into a `requirements-dev.txt`.

---

## Info

### IN-01: `ChannelRouter` Re-instantiated on Every Request — Unhandled Mid-Run Config Loss

**File:** `src/bot/webhook.py:49`  
**Issue:** `handle_webhook` constructs a new `ChannelRouter` on every request by calling `ChannelRouter(settings.routing_config_path)`. The lifespan startup check in `main.py` validates the file at boot, but if the file is deleted or replaced with invalid YAML after startup, subsequent requests raise `FileNotFoundError` or `AttributeError` (see WR-01) which are not caught by `handle_webhook`. FastAPI's default error handler will return a plain 500 without the `{"ok": bool, "detail": str}` contract shape.

This is a design trade-off (live config reload vs. stable behavior) — but the unhappy path is undocumented and the error response breaks the contract.

Consider caching `ChannelRouter` on the `app.state` during lifespan and injecting it as a dependency, or at minimum catching `(FileNotFoundError, ValueError)` in `handle_webhook` and returning a structured 500.

---

### IN-02: `pyproject.toml` Uses Non-Standard Build Backend

**File:** `pyproject.toml:3`  
**Issue:** The build backend is declared as `setuptools.backends.legacy:build`, which is an internal/experimental setuptools API. The canonical, documented backend is `setuptools.build_meta`. Using the legacy backend may produce different behavior across setuptools versions and is not guaranteed to remain available.

**Fix:**
```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"
```

---

### IN-03: `.env.example` `ROUTING_CONFIG_PATH` Inconsistent with `docker-compose.yml`

**File:** `.env.example:8` vs `docker-compose.yml:13`  
**Issue:** `.env.example` sets `ROUTING_CONFIG_PATH=/app/channels.yaml`, but `docker-compose.yml` overrides it to `ROUTING_CONFIG_PATH=/etc/bot/channels.yaml` and mounts the volume at `/etc/bot/channels.yaml`. A developer who copies `.env.example` to `.env` and runs `docker-compose up` will have the compose `environment:` block win (correct), but the `.env.example` value is misleading as documentation.

**Fix:** Update `.env.example` line 8 to match the compose convention:
```
ROUTING_CONFIG_PATH=/etc/bot/channels.yaml
```

---

_Reviewed: 2026-06-14_  
_Reviewer: Claude (gsd-code-reviewer)_  
_Depth: deep_
