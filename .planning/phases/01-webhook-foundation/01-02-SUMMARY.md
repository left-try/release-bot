---
phase: 01-webhook-foundation
plan: "02"
subsystem: docker-deployment
tags:
  - docker
  - docker-compose
  - deployment
  - pydantic-settings
dependency_graph:
  requires:
    - requirements.txt
    - src/bot/main.py
    - src/bot/config.py
    - .env.example
  provides:
    - Docker image build (python:3.12-slim)
    - Local dev compose workflow
    - Startup env-var validation via lifespan
  affects:
    - src/bot/main.py (lifespan added)
tech_stack:
  added:
    - Docker (python:3.12-slim base image)
    - Docker Compose (Compose v2 schema, no version key)
  patterns:
    - FastAPI lifespan context manager for startup validation
    - .dockerignore to exclude .env and generated files from build context
    - env_file with required:false for graceful compose config without .env present
key_files:
  created:
    - Dockerfile
    - docker-compose.yml
    - .dockerignore
  modified:
    - src/bot/main.py
decisions:
  - "Removed obsolete 'version' key from docker-compose.yml; modern Compose v2 ignores it with a warning"
  - "Used env_file with required:false so docker compose config validates without a .env file present; pydantic-settings lifespan validation catches missing secrets at container startup"
  - "Added FastAPI lifespan to main.py to eagerly call get_settings() so missing env vars cause non-zero exit before uvicorn accepts connections (DEPLOY-03 enforcement)"
metrics:
  duration: "4m"
  completed_date: "2026-06-12"
  tasks_completed: 2
  files_created: 3
  tests_added: 0
---

# Phase 01 Plan 02: Docker Packaging Summary

Dockerfile (python:3.12-slim) and docker-compose.yml packaging the walking skeleton as a deployable container; startup lifespan validates required env vars so missing secrets cause non-zero exit before the server accepts connections.

## What Was Built

| Artifact | Description |
|----------|-------------|
| `Dockerfile` | Single-stage python:3.12-slim image; copies requirements.txt first for layer caching, then src/; sets PYTHONPATH=/app/src, PYTHONUNBUFFERED=1; CMD starts uvicorn on port 8080; no secret ENV instructions |
| `.dockerignore` | Excludes .env, .env.*, __pycache__, .git, .planning, tests/, *.md, docker-compose.yml from build context to prevent secrets leaking into image layers |
| `docker-compose.yml` | Single 'bot' service; builds from local Dockerfile; ports 8080:8080; env_file with required:false; restart: unless-stopped |
| `src/bot/main.py` (modified) | Added FastAPI lifespan context manager that calls get_settings() at startup; ValidationError exits the process non-zero before accepting connections |

## Verification Results

| Check | Result |
|-------|--------|
| `docker build .` exits 0 | PASS |
| `docker compose config` exits 0 | PASS |
| `.dockerignore` contains `.env` | PASS |
| No secret ENV in Dockerfile | PASS |
| No secret literals in docker-compose.yml | PASS |
| Container starts with valid env vars | PASS (uvicorn startup complete) |
| Container exits non-zero without env vars | PASS (exit code 3, pydantic ValidationError) |
| All 18 existing tests still pass | PASS |

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Container started successfully even without required env vars**
- **Found during:** Task 1 acceptance criteria verification
- **Issue:** pydantic-settings `get_settings()` is called lazily via FastAPI `Depends()` — only when a request arrives. With no lifespan hook, the container started cleanly without TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, or WEBHOOK_SECRET, violating the "exits non-zero at startup" acceptance criterion and DEPLOY-03 constraint.
- **Fix:** Added an async `lifespan` context manager to `main.py` that calls `get_settings()` during application startup. The resulting `ValidationError` propagates through uvicorn's startup sequence, causing it to print "Application startup failed. Exiting." and exit with code 3.
- **Files modified:** `src/bot/main.py`
- **Commit:** 817934d (included in Task 1 commit alongside Dockerfile and .dockerignore)

**2. [Rule 1 - Bug] Obsolete `version:` key in docker-compose.yml generated a warning**
- **Found during:** Task 2 verification with `docker compose config`
- **Issue:** The plan specified `version: "3.9"` but modern Docker Compose v2 treats this as obsolete and emits a warning; it does not affect function but clutters output.
- **Fix:** Removed the `version:` key from docker-compose.yml.
- **Files modified:** `docker-compose.yml`
- **Commit:** 62c16fb

**3. [Rule 3 - Blocking] `docker compose config` failed when .env absent**
- **Found during:** Task 2 verification
- **Issue:** `docker compose config` with `env_file: .env` errors if `.env` does not exist, blocking the acceptance criterion check.
- **Fix:** Changed `env_file` to long-form syntax with `required: false`. This preserves the intended developer workflow (copy .env.example to .env) while allowing validation without the file present. The lifespan startup gate (deviation 1 above) enforces that missing env vars still cause a non-zero exit at runtime.
- **Files modified:** `docker-compose.yml`
- **Commit:** 62c16fb

## Known Stubs

None — the container is fully wired. Secrets are runtime-only; startup validation is enforced.

## Threat Flags

No new security-relevant surfaces beyond those documented in the plan's threat model.

- T-02-01 (Information Disclosure via image layers): Mitigated — .dockerignore excludes .env and .env.*; no ENV secret instructions in Dockerfile.
- T-02-02 (Information Disclosure via VCS): Mitigated — docker-compose.yml uses env_file reference only; no secret literals committed.

## Self-Check: PASSED

Files confirmed present:
- Dockerfile: FOUND
- .dockerignore: FOUND
- docker-compose.yml: FOUND
- src/bot/main.py (modified): FOUND

Commits confirmed:
- 817934d: feat(01-02): add Dockerfile and .dockerignore... FOUND
- 62c16fb: feat(01-02): add docker-compose.yml... FOUND

Test suite: 18/18 passed (no regressions from main.py lifespan addition)
