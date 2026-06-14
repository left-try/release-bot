# Roadmap: TG Release Bot

**Project:** TG Release Bot
**Milestone:** M1 — v1 Delivery
**Granularity:** Coarse
**Mode:** mvp
**Created:** 2026-06-12
**Requirements:** 17 v1 requirements mapped across 3 phases

---

## Phases

- [x] **Phase 1: Webhook Foundation** - Authenticated HTTP webhook receives a POST and delivers a message to a Telegram channel (completed 2026-06-12)
- [x] **Phase 2: Routing and CLI** - Config-driven project-to-channel routing and CLI convenience wrapper (completed 2026-06-14)
- [x] **Phase 3: Release Notifications** - Structured release message content with Markdown formatting and per-project template overrides (completed 2026-06-14)

---

## Phase Details

### Phase 1: Webhook Foundation

**Goal**: A secured HTTP webhook receives a release POST and delivers a message to a Telegram channel — end-to-end proof the bot works.
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: INTG-01, INTG-03, SEC-01, SEC-02, DEPLOY-01, DEPLOY-03
**Success Criteria** (what must be TRUE):

  1. A `curl` POST to the webhook endpoint causes a message to appear in a Telegram channel
  2. A POST with a missing or invalid Authorization token receives HTTP 401 and no message is sent
  3. A valid POST receives a JSON response indicating success or failure with a descriptive message
  4. The bot starts from a Docker image using only environment variables for the bot token and shared secret (nothing hardcoded)

**Plans**: 2 plans
Plans:
**Wave 1**

- [x] 01-01-PLAN.md — FastAPI app scaffold: config, auth, telegram sender, webhook route, test suite

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01-02-PLAN.md — Docker packaging: Dockerfile, docker-compose.yml, .dockerignore

### Phase 2: Routing and CLI

**Goal**: Incoming requests are routed to the correct Telegram channel(s) based on a project name resolved from a YAML/JSON config file, and a CLI tool wraps the webhook call.
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: ROUT-01, ROUT-02, ROUT-03, ROUT-04, DEPLOY-02, INTG-02
**Success Criteria** (what must be TRUE):

  1. Bot reads project-to-channel mappings from a YAML or JSON config file at startup
  2. A POST specifying a known project name delivers the message to all channels mapped to that project
  3. A POST specifying an unknown project name returns a clear error response (404-style) and sends nothing to Telegram
  4. The config file is mounted into the Docker container via a volume at a configurable path
  5. A CLI tool can be used in place of `curl` to post a release, passing project name and other parameters as arguments

**Plans**: 2 plans
Plans:
**Wave 1**

- [x] 02-01-PLAN.md — ChannelRouter module, Settings update, webhook fanout handler, routing test suite

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02-02-PLAN.md — release-notify CLI, pyproject.toml console_scripts, pyyaml dependency, Docker volume mount

### Phase 3: Release Notifications

**Goal**: Release messages contain structured content (name, version, notes, artifact links) formatted with a default Markdown template that can be overridden per project in the config.
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: NOTIF-01, NOTIF-02, NOTIF-03, NOTIF-04, NOTIF-05
**Success Criteria** (what must be TRUE):

  1. A posted notification displays the package name and version in the Telegram message
  2. A posted notification displays the release notes or changelog text in the Telegram message
  3. A posted notification displays one or more artifact links that are clickable in Telegram
  4. Messages use a sensible default Markdown template when no override is configured
  5. A project entry in the config can declare a custom message template that replaces the default for that project's notifications

**Plans**: 2 plans
Plans:
**Wave 1**

- [x] 03-01-PLAN.md — formatter module (ArtifactLink, ReleasePayload, format_release, escape_html), webhook wiring, structured notification tests

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03-02-PLAN.md — per-project template override in ChannelRouter + channels.yaml, webhook template routing, CLI --artifacts argument

---

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Webhook Foundation | 2/2 | Complete   | 2026-06-12 |
| 2. Routing and CLI | 2/2 | Complete   | 2026-06-14 |
| 3. Release Notifications | 2/2 | Complete    | 2026-06-14 |

---

## Coverage

| Requirement | Phase |
|-------------|-------|
| INTG-01 | Phase 1 |
| INTG-02 | Phase 2 |
| INTG-03 | Phase 1 |
| ROUT-01 | Phase 2 |
| ROUT-02 | Phase 2 |
| ROUT-03 | Phase 2 |
| ROUT-04 | Phase 2 |
| NOTIF-01 | Phase 3 |
| NOTIF-02 | Phase 3 |
| NOTIF-03 | Phase 3 |
| NOTIF-04 | Phase 3 |
| NOTIF-05 | Phase 3 |
| SEC-01 | Phase 1 |
| SEC-02 | Phase 1 |
| DEPLOY-01 | Phase 1 |
| DEPLOY-02 | Phase 2 |
| DEPLOY-03 | Phase 1 |

**17/17 v1 requirements mapped. No orphans.**

---
*Roadmap created: 2026-06-12*
*Last updated: 2026-06-14 after Phase 3 planning*
