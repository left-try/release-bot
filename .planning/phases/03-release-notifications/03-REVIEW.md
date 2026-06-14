---
phase: 03-release-notifications
reviewed: 2026-06-14T00:00:00Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - src/bot/formatter.py
  - src/bot/webhook.py
  - src/bot/router.py
  - src/bot/cli.py
  - tests/test_formatter.py
  - tests/test_webhook_notifications.py
  - tests/test_webhook_template_override.py
  - tests/test_router.py
  - tests/test_cli.py
  - tests/test_webhook_routing.py
  - tests/test_webhook.py
findings:
  critical: 2
  warning: 4
  info: 2
  total: 8
status: issues_found
---

# Phase 03: Code Review Report

**Reviewed:** 2026-06-14T00:00:00Z
**Depth:** standard
**Files Reviewed:** 11
**Status:** issues_found

## Summary

Reviewed four source modules (formatter, webhook, router, cli) and seven test files covering the Phase 03 release-notifications feature. The core logic is well-structured: HTML escaping is applied correctly, routing is isolated to `ChannelRouter`, and auth uses `secrets.compare_digest`. However two critical defects were found — one data-loss bug and one security vulnerability — along with four warnings that affect reliability or correctness.

---

## Critical Issues

### CR-01: Variable shadowing overwrites `url` in cli.py — HTTP request always fails or hits wrong target

**File:** `src/bot/cli.py:61`

**Issue:** The loop that parses `--artifacts` arguments re-uses the name `url` for the artifact URL parsed from each `NAME=URL` item:

```python
url = webhook_url.rstrip("/") + "/webhook"   # line 51 — the target URL
...
for item in args.artifacts:
    ...
    name, url = item.split("=", 1)            # line 61 — shadows the variable above!
    artifacts.append({"name": name, "url": url})
```

After the first artifact is processed, `url` (line 51) is overwritten with the artifact's URL string. The subsequent `httpx.post(url, ...)` call on line 72 then posts to the artifact URL (e.g. `https://example.com/linux`) instead of the webhook endpoint. If multiple artifacts are passed the variable is overwritten once per iteration, so the final POST always targets the last artifact's URL rather than the webhook.

This is a silent data-loss bug: the release notification is never delivered, no error is raised by the CLI (it just gets an unexpected HTTP response from an arbitrary server), and the pipeline author has no indication the notify failed.

**Fix:** Use a distinct local variable name inside the parsing loop:

```python
url = webhook_url.rstrip("/") + "/webhook"
...
for item in args.artifacts:
    if "=" not in item:
        print(f"Error: --artifacts value must be in 'Name=URL' format, got: {item!r}", file=sys.stderr)
        sys.exit(1)
    artifact_name, artifact_url = item.split("=", 1)       # renamed to avoid shadowing
    artifacts.append({"name": artifact_name, "url": artifact_url})
```

---

### CR-02: `format_map` on attacker-controlled template string allows KeyError / format-string information leakage

**File:** `src/bot/formatter.py:92`

**Issue:** `format_release` accepts a `template` argument and passes it directly to `str.format_map`. The template is sourced from the YAML routing config (`channels.yaml`). An attacker who can write to that file (or who can supply a template through any future API path) can inject arbitrary format-string specifiers. Two concrete attack vectors:

1. **Unknown placeholder crash:** A template containing `{unknown_key}` raises an unhandled `KeyError` from `format_map`. In `webhook.py` the exception propagates out of `format_release`, past `handle_webhook`, and FastAPI returns a 500 with the internal key name in the error detail — leaking internal variable names.

2. **Object attribute access via format spec:** CPython's `str.format_map` supports `{key!r}`, `{key.__class__.__name__}` and similar attribute-access syntax. A template such as `{notes.__class__}` will succeed and expose Python internal type info. The security note in the file docstring (T-03-01) claims only "known keys" are accessible, but the restriction applies to the *keys in the dict*, not to the attribute-access syntax supported by `str.format_map` for values already present in the dict.

The YAML config is in source control and edited by humans, so a typo (case 1) is a realistic production failure path even without a malicious actor.

**Fix:** Wrap `format_map` in a `try/except KeyError` and raise a descriptive error (so the webhook returns 400/500 with a useful message instead of a raw traceback). Optionally, use a safe `string.Template` with `$`-style placeholders, which does not support attribute traversal:

```python
from string import Template

def format_release(payload: ReleasePayload, template: str = DEFAULT_TEMPLATE) -> str:
    ...
    try:
        result = template.format_map({
            "project": escaped_project,
            "version": escaped_version,
            "notes": escaped_notes,
            "artifact_links": artifact_links,
        })
    except KeyError as exc:
        raise ValueError(f"Template contains unknown placeholder: {exc}") from exc
    return result.strip()
```

The `webhook.py` caller should catch this `ValueError` and return a 500 with a safe message.

---

## Warnings

### WR-01: `ChannelRouter` is reconstructed from disk on every request — no caching

**File:** `src/bot/webhook.py:41`

**Issue:** `ChannelRouter(settings.routing_config_path)` is called inside `handle_webhook`, meaning the YAML config file is opened and parsed on every incoming HTTP request. The `lifespan` function in `main.py` (line 27) constructs a throwaway `ChannelRouter` at startup only to validate the file — the instance is immediately discarded. Under any non-trivial load this doubles the per-request filesystem work unnecessarily, and more importantly it creates a TOCTOU window: if the file is temporarily invalid or missing between startup and request time, the server returns a 500 instead of the startup check preventing boot.

**Fix:** Construct `ChannelRouter` once in `lifespan` and store it in `app.state`, then inject it via `request.app.state`:

```python
# main.py lifespan
settings = get_settings()
app.state.channel_router = ChannelRouter(settings.routing_config_path)

# webhook.py handle_webhook
async def handle_webhook(request: Request, payload: ReleasePayload, ...) -> JSONResponse:
    channel_router = request.app.state.channel_router
    ...
```

---

### WR-02: `Exception` catch in `send_to_channel` exposes raw `str(exc)` in API response

**File:** `src/bot/webhook.py:67`

**Issue:** The broad `except Exception as exc` handler returns `str(exc)` as the `"error"` field in the response body:

```python
except Exception as exc:  # noqa: BLE001
    return {"channel": chat_id, "ok": False, "error": str(exc)}
```

The comment above the `httpx.HTTPStatusError` branch (lines 64-65) explicitly notes that `str(exc)` must NOT be used for HTTP errors because httpx embeds the full request URL — including the Telegram bot token. The generic `Exception` branch immediately below does not apply this same caution. Any exception type other than `httpx.HTTPStatusError` (e.g., `httpx.ConnectError`, `httpx.TimeoutException`, `asyncio.CancelledError`) will have `str(exc)` included verbatim. `httpx.ConnectError` for a failed DNS lookup includes the full URL with the token in its string representation.

**Fix:** Replace `str(exc)` with a generic message in the fallback handler, mirroring the logic already applied to `HTTPStatusError`:

```python
except Exception:  # noqa: BLE001
    return {"channel": chat_id, "ok": False, "error": "Unexpected error sending to channel"}
```

---

### WR-03: `ChannelRouter` silently accepts an empty channel list for a project

**File:** `src/bot/router.py:47`

**Issue:** When a project uses dict-form with an empty or missing `channels` key, `ChannelRouter.__init__` stores an empty list without raising an error:

```python
channels = value.get("channels", [])
```

A downstream call to `handle_webhook` then calls `asyncio.gather(*[])` (an empty gather), `succeeded = 0`, `total = 0`, and returns a 500 with `"Sent to 0/0 channels"`. The 500 response is misleading — the project exists in config, there is no Telegram failure, but the operator gets no diagnostic hint that the channels list is empty.

Additionally, `f"Sent to 0/{total} channels"` with `total=0` produces the string `"Sent to 0/0 channels"`, which could confuse monitoring.

**Fix:** Add a validation guard in `ChannelRouter.__init__`:

```python
if not channels:
    raise ValueError(
        f"Routing config error: project {project_name!r} has no channel IDs configured"
    )
```

---

### WR-04: CLI test `test_cli.py` does not verify that `--artifacts` variable-shadowing bug is caught (test gap mirrors CR-01)

**File:** `tests/test_cli.py:149`

**Issue:** The test `test_artifacts_url_with_equals_in_query_string` verifies the artifact payload is built correctly (`captured_payload["artifacts"]`), but it does not assert that `httpx.post` was called with the correct webhook URL. Because the `url` variable is shadowed (CR-01), the `mock_post` function's `url` positional argument would receive the artifact URL, not `http://localhost:8080/webhook`. The test passes despite the bug because it only checks `captured_payload` (populated by the mock regardless of the URL argument) and the exit code.

**Fix:** Assert the first positional argument to the mock POST call is the webhook URL:

```python
def mock_post(url, headers, json, timeout):
    assert url == "http://localhost:8080/webhook", f"Expected webhook URL, got: {url}"
    captured_payload.update(json)
    return mock_response
```

---

## Info

### IN-01: `escape_html(quote=False)` is unsafe when artifact URLs land in HTML attributes

**File:** `src/bot/formatter.py:58`

**Issue:** `escape_html` calls `html.escape(text, quote=False)`, intentionally leaving double-quote characters unescaped. The docstring explains this is safe because artifact URLs are "always wrapped in double quotes rendered from trusted template code." This is true for the default template where the anchor is built in Python code. However, a custom YAML template could include an unquoted or single-quoted attribute context (e.g., `<a href='{artifact_links}'>`), in which case an unescaped `"` in user-supplied data would break out of the attribute value and allow HTML injection.

The security note (T-03-03) defers URL scheme validation but does not acknowledge this attribute-quoting concern. This is a latent issue that becomes exploitable if the template format is ever relaxed.

**Fix (short-term):** Change to `html.escape(text, quote=True)` — the only downside is that `"` in human-readable fields like artifact names gets rendered as `&quot;`, which is acceptable in HTML display. Alternatively document explicitly that YAML templates must always use double-quoted HTML attributes.

---

### IN-02: `test_webhook.py` and `test_webhook_routing.py` duplicate the same `VALID_HEADERS` constant

**File:** `tests/test_webhook.py:6`, `tests/test_webhook_routing.py:6`, `tests/test_webhook_notifications.py:5`, `tests/test_webhook_template_override.py:6`

**Issue:** The dict `{"Authorization": "Bearer test-secret", "Content-Type": "application/json"}` is copy-pasted into all four test modules. If the test secret or header name changes, four files must be updated in sync.

**Fix:** Move `VALID_HEADERS` into `conftest.py` as a module-level constant or pytest fixture, and import/inject it into each test module.

---

_Reviewed: 2026-06-14T00:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
