# TG Release Bot

## What This Is

A Python-based Telegram bot that receives release events from CI/CD pipelines (via HTTP webhook or CLI) and posts formatted release notifications to configured Telegram channels. Channel-to-project mappings are declared in a YAML/JSON config file, making the bot easy to integrate with any pipeline (GitHub Actions, GitLab CI, Jenkins, etc.) through a single API call.

## Core Value

Any CI/CD pipeline can post a release to the right Telegram channel(s) with one command — no Telegram knowledge required from the pipeline author.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Pipeline can POST to a webhook endpoint to trigger a release notification
- [ ] A CLI tool wraps the webhook call for convenience in pipeline steps
- [ ] Webhook is secured with a shared secret token
- [ ] Release notifications include: package name & version, release notes/changelog, and artifact links
- [ ] Messages are formatted in Markdown with a sensible default template
- [ ] Per-project channel mappings are declared in a YAML/JSON config file in the bot's repo
- [ ] Multiple projects can map to different channels (or overlapping channels)
- [ ] Bot runs as a Docker container for easy deployment anywhere
- [ ] Config-driven message template can be overridden per-project
- [ ] Bot admin can manage the project→channel mapping by editing the config file

### Out of Scope

- Telegram bot commands / interactive chat — bot only posts outbound, no inbound handling needed for v1
- Per-project API keys (shared secret is sufficient for v1 scope)
- Serverless deployment — Docker is the target; serverless adds complexity without clear benefit at this scale
- Large-scale channel management (20+ channels) — starting small (2–5 channels), scale later if needed
- Database / persistence layer — config file is the source of truth; no DB needed for v1

## Context

- The bot will be deployed as a Docker container, making it portable across VMs, Kubernetes, and Docker Compose setups
- Pipelines interact with the bot via a simple HTTP POST (curl-friendly) or a CLI wrapper — no Telegram SDK knowledge required by pipeline authors
- Channel mappings live in a YAML/JSON config file committed to the bot's own repo, making them version-controlled and auditable
- Python has excellent Telegram bot library support (`python-telegram-bot`) and is a natural fit for this kind of lightweight service
- The initial use case is a small number of channels (2–5), so simplicity over scalability is the right early tradeoff

## Constraints

- **Tech Stack**: Python — preferred language; good Telegram library ecosystem
- **Deployment**: Docker — must run as a container; no host-specific dependencies
- **Integration**: Webhook + CLI — must be callable from any CI/CD system with just `curl` or a simple script
- **Auth**: Shared secret token — passed in request header; no per-project key management overhead
- **Config**: YAML/JSON file — channel mappings in source control, no database

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Webhook + CLI dual interface | Webhook is universal; CLI reduces boilerplate in pipeline steps | — Pending |
| Per-project config in YAML/JSON | Version-controlled, diffable, auditable — no admin UI needed at this scale | — Pending |
| Python for bot runtime | Strong Telegram library support, easy to deploy in Docker, familiar ecosystem | — Pending |
| Shared secret auth (not per-project keys) | Simpler for v1 scope; upgrade path available if audit trail is needed later | — Pending |
| Markdown with defaults + per-project override | Consistency by default, flexibility when needed | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-06-12 after initialization*
