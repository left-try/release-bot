# Requirements: TG Release Bot

**Defined:** 2026-06-12
**Core Value:** Any CI/CD pipeline can post a release to the right Telegram channel(s) with one command — no Telegram knowledge required from the pipeline author.

## v1 Requirements

### Integration

- [ ] **INTG-01**: Pipeline can POST a JSON release payload to a webhook endpoint (curl-compatible)
- [x] **INTG-02**: A CLI tool accepts release parameters and calls the webhook as a convenience wrapper
- [ ] **INTG-03**: Webhook returns a JSON response indicating success or failure with a descriptive message

### Routing

- [ ] **ROUT-01**: Bot loads project→channel mappings from a YAML or JSON config file at startup
- [ ] **ROUT-02**: Each project name maps to one or more Telegram channel IDs in the config
- [ ] **ROUT-03**: Incoming request specifies a project name; bot resolves target channels from config
- [ ] **ROUT-04**: Unknown project name in request returns a clear 404-style error response

### Notifications

- [x] **NOTIF-01**: Release notification includes package name and version
- [x] **NOTIF-02**: Release notification includes release notes or changelog text
- [x] **NOTIF-03**: Release notification includes one or more artifact links
- [x] **NOTIF-04**: Messages use a default Markdown template with sensible formatting
- [x] **NOTIF-05**: Per-project message template override is supported in the config file

### Security

- [ ] **SEC-01**: Webhook endpoint requires a shared secret token in the Authorization header
- [ ] **SEC-02**: Requests with missing or invalid token are rejected with HTTP 401

### Deployment

- [ ] **DEPLOY-01**: Bot runs as a Docker container with a published Dockerfile
- [x] **DEPLOY-02**: Config file is mounted via Docker volume at a configurable path
- [ ] **DEPLOY-03**: Telegram bot token and shared secret are loaded from environment variables (not hardcoded)

## v2 Requirements

### Reliability

- **RELI-01**: Bot retries failed Telegram API calls with exponential backoff
- **RELI-02**: Webhook supports idempotency key to prevent duplicate posts

### Advanced Routing

- **ADVR-01**: Channel routing can be filtered by branch name or tag pattern (e.g., only post `main` releases to `#prod`)
- **ADVR-02**: Per-project API keys for per-source audit trail

### Observability

- **OBS-01**: Structured JSON logging for all webhook requests and Telegram API calls
- **OBS-02**: Health check endpoint (`/health`) for uptime monitoring

### Admin

- **ADMN-01**: Bot responds to Telegram admin commands to list active project→channel mappings
- **ADMN-02**: Config hot-reload without container restart

## Out of Scope

| Feature | Reason |
|---------|--------|
| Interactive bot commands (inbound) | Bot is outbound-only for v1; adding inbound handling is a separate product decision |
| Per-project API keys | Shared secret is sufficient at this scale; upgrade path exists in v2 |
| Serverless deployment | Docker covers the target use case; serverless adds cold-start complexity without benefit |
| Database / persistence layer | Config file is the source of truth; no state needs to persist across requests |
| Web UI for config management | YAML/JSON in source control is simpler and more auditable at this scale |
| Rate limiting | Not needed for the expected low-volume release notification use case |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| INTG-01 | Phase 1 | Pending |
| INTG-02 | Phase 2 | Complete |
| INTG-03 | Phase 1 | Pending |
| ROUT-01 | Phase 2 | Pending |
| ROUT-02 | Phase 2 | Pending |
| ROUT-03 | Phase 2 | Pending |
| ROUT-04 | Phase 2 | Pending |
| NOTIF-01 | Phase 3 | Complete |
| NOTIF-02 | Phase 3 | Complete |
| NOTIF-03 | Phase 3 | Complete |
| NOTIF-04 | Phase 3 | Complete |
| NOTIF-05 | Phase 3 | Complete |
| SEC-01 | Phase 1 | Pending |
| SEC-02 | Phase 1 | Pending |
| DEPLOY-01 | Phase 1 | Pending |
| DEPLOY-02 | Phase 2 | Complete |
| DEPLOY-03 | Phase 1 | Pending |

**Coverage:**

- v1 requirements: 17 total
- Mapped to phases: 17
- Unmapped: 0

---
*Requirements defined: 2026-06-12*
*Last updated: 2026-06-12 after roadmap creation*
