# Phase 2: Routing and CLI - Context

**Gathered:** 2026-06-13
**Status:** Ready for planning

<domain>
## Phase Boundary

Incoming webhook requests are routed to the correct Telegram channel(s) based on a project name resolved from a YAML config file loaded at startup. A CLI tool (`release-notify`) wraps the webhook call for use in CI/CD pipelines.

</domain>

<decisions>
## Implementation Decisions

### Config File Format
- **D-01:** Config format is **YAML** (add `pyyaml` dependency).
- **D-02:** Config file path is set via env var **`ROUTING_CONFIG_PATH`** — fits the existing pydantic-settings pattern, injected as a Docker environment variable.
- **D-03:** Config file structure is a **flat project→channel-list map**:
  ```yaml
  projects:
    myapp: ["-1001234567", "-1009876543"]
    otherapp: ["-1005551234"]
  ```
- **D-04:** If `ROUTING_CONFIG_PATH` points to a non-existent file at startup, **fail fast** — log error and exit non-zero. Same behavior as missing `TELEGRAM_BOT_TOKEN`.

### Multi-Channel Fanout
- **D-05:** When a project maps to multiple channels, use **best-effort fanout** — attempt all channels regardless of partial failures.
- **D-06:** Response on partial failure: **HTTP 200** with `ok: true` if at least one channel succeeded; `detail` lists per-channel outcomes. Full failure returns HTTP 500 with `ok: false`.

### CLI Interface
- **D-07:** CLI binary name: **`release-notify`**, installed as a `console_scripts` entry point via `pip install .`.
- **D-08:** CLI uses **named flags only**: `--project`, `--version`, `--message`.
- **D-09:** Webhook URL and secret from **env vars**: `WEBHOOK_URL` and `WEBHOOK_SECRET`.
- **D-10:** On success, CLI **prints the JSON response** from the webhook and exits 0. On failure, exits 1.

### Config Reload Behavior
- **D-11:** Config is loaded **once at startup only**. To apply changes, restart the container. No file-watch or signal-based reload for v1.

### Claude's Discretion
- Async vs sequential channel sends during fanout (async parallel preferred for latency)
- Error message wording for unknown project name (404-style JSON response)
- Internal class/module structure for the router and CLI modules

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Existing Phase 1 Code (must extend, not replace)
- `src/bot/config.py` — pydantic-settings pattern; `ROUTING_CONFIG_PATH` must be added here
- `src/bot/webhook.py` — current single-channel handler; routing logic replaces `settings.telegram_chat_id` lookup
- `src/bot/telegram.py` — `TelegramSender` is reused as-is for each channel send
- `src/bot/auth.py` — `require_auth` dependency is unchanged

### Requirements
- `.planning/REQUIREMENTS.md` — ROUT-01 through ROUT-04, DEPLOY-02, INTG-02

### Project Context
- `.planning/PROJECT.md` — core value and constraints
- `.planning/ROADMAP.md` — Phase 2 goal and success criteria

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `TelegramSender.send_message(chat_id, text)` — already injectable via httpx.AsyncClient; call once per channel in the fanout loop
- `require_auth` FastAPI dependency — unchanged, still applied to `/webhook`
- `Settings` (pydantic-settings) — extend with `routing_config_path: str` field

### Established Patterns
- pydantic-settings with `lru_cache` for config — new `ROUTING_CONFIG_PATH` field follows this pattern
- `{"ok": bool, "detail": str}` JSON response shape — maintain for all responses including routing errors
- FastAPI `Depends()` for injecting settings and auth — continue this pattern for the router

### Integration Points
- `handle_webhook` in `webhook.py` currently reads `settings.telegram_chat_id` directly — Phase 2 replaces this lookup with a config-file router that returns a list of channel IDs
- `pyproject.toml` needs `[project.scripts]` entry: `release-notify = "bot.cli:main"`
- Docker volume for config: `ROUTING_CONFIG_PATH=/etc/bot/channels.yaml` set in env; file mounted at that path

</code_context>

<specifics>
## Specific Ideas

- Config file is version-controlled in the bot's own repo (per PROJECT.md) and mounted into Docker via volume — the path env var makes this flexible without baking a path into the image
- CLI is intended for use in GitHub Actions, GitLab CI, Jenkins etc. with a single `release-notify` call — keep it minimal and CI-friendly
- The `release-notify` CLI calls the same `/webhook` endpoint the bot exposes — no separate API surface

</specifics>

<deferred>
## Deferred Ideas

- SIGHUP-triggered config reload — v2 feature (ADMN-02 territory)
- Per-request config re-read (hot-reload) — deferred; restart-on-change is sufficient for v1
- Branch/tag-pattern filtering in routing rules (ADVR-01 in REQUIREMENTS.md) — v2

</deferred>

---

*Phase: 2-routing-and-cli*
*Context gathered: 2026-06-13*
