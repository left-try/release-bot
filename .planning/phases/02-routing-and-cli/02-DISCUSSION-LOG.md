# Phase 2: Routing and CLI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-13
**Phase:** 2-routing-and-cli
**Areas discussed:** Config file format, Multi-channel fanout, CLI interface design, Config reload behavior

---

## Config File Format

| Option | Description | Selected |
|--------|-------------|----------|
| YAML | Human-friendly, supports comments, requires pyyaml dep | ✓ |
| JSON | No extra dependency, less readable | |

**User's choice:** YAML

| Option | Description | Selected |
|--------|-------------|----------|
| Env var ROUTING_CONFIG_PATH | Fits pydantic-settings pattern, easy Docker injection | ✓ |
| Fixed default with optional override | Default path with env var override | |

**User's choice:** Env var ROUTING_CONFIG_PATH

| Option | Description | Selected |
|--------|-------------|----------|
| Flat map: project → list | `projects: { myapp: [ids] }` — simple | ✓ |
| Nested with metadata | `projects: { myapp: { channels: [...] } }` — extensible | |

**User's choice:** Flat map

| Option | Description | Selected |
|--------|-------------|----------|
| Fail fast at startup | Exit non-zero if config file missing | ✓ |
| Warn and continue | Start with empty routing | |

**User's choice:** Fail fast

---

## Multi-Channel Fanout

| Option | Description | Selected |
|--------|-------------|----------|
| Best-effort: send all, report partial failure | All channels attempted, outcome reported per-channel | ✓ |
| Fail-fast: stop on first error | Simpler but less transparent | |
| All-or-nothing | All attempted, 500 if any failed | |

**User's choice:** Best-effort

| Option | Description | Selected |
|--------|-------------|----------|
| HTTP 200 with per-channel detail | ok: true if ≥1 succeeded | ✓ |
| HTTP 207 Multi-Status | Semantically correct but complex | |
| HTTP 500 for any failure | Simplest but harsh | |

**User's choice:** HTTP 200 with detail listing successes and failures

---

## CLI Interface Design

| Option | Description | Selected |
|--------|-------------|----------|
| Named flags: --project --version --message | Explicit, easy to script | ✓ |
| Positional args | Shorter but harder to remember order | |
| python -m bot.cli | No install needed but verbose | |

**User's choice:** Named flags

| Option | Description | Selected |
|--------|-------------|----------|
| Env vars WEBHOOK_URL + WEBHOOK_SECRET | Set once in CI environment | ✓ |
| Required flags --url --secret | Explicit per-call | |
| Both env vars and flags | Most flexible | |

**User's choice:** Env vars

| Option | Description | Selected |
|--------|-------------|----------|
| Print JSON response | Shows server response, exit 0/1 | ✓ |
| Silent on success | Unix-style minimal output | |

**User's choice:** Print JSON response

| Option | Description | Selected |
|--------|-------------|----------|
| console_scripts entry point | pip install . installs release-notify | ✓ |
| Standalone script in bin/ | No install needed | |

**User's choice:** console_scripts entry point

---

## Config Reload Behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Once at startup only | Restart to apply changes, simple | ✓ |
| On every request | Hot-reload, adds I/O latency | |
| On SIGHUP signal | Operator-controlled, more complex | |

**User's choice:** Once at startup only

---

## Claude's Discretion

- Async vs sequential channel fanout (async parallel preferred)
- Error message wording for unknown project (404-style JSON)
- Internal module/class structure for router and CLI

## Deferred Ideas

- SIGHUP-triggered config reload — v2 (ADMN-02)
- Per-request config re-read — v1 restart-on-change is sufficient
- Branch/tag-pattern routing filters — v2 (ADVR-01)
