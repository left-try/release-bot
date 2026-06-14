---
phase: 02-routing-and-cli
plan: "02"
subsystem: cli
tags: [python, httpx, argparse, docker, yaml, setuptools, console_scripts]

# Dependency graph
requires:
  - phase: 02-01
    provides: "ChannelRouter, routing config path setting, WEBHOOK_SECRET auth — all consumed by the CLI and Docker config"
provides:
  - "src/bot/cli.py — release-notify CLI entry point reading WEBHOOK_URL + WEBHOOK_SECRET from env"
  - "pyproject.toml [project.scripts] — console_scripts entry point for pip install -e ."
  - "docker-compose.yml volumes mount — channels.yaml bound read-only at /etc/bot/channels.yaml"
  - "channels.yaml — operator-editable sample routing config at project root"
  - "tests/test_cli.py — 5 unit tests covering success, non-2xx, missing env vars, network errors"
affects: [phase-03, deployment, ci-cd-integration]

# Tech tracking
tech-stack:
  added: [argparse (stdlib), setuptools>=68 (build-system), wheel (build-system)]
  patterns:
    - "CLI reads WEBHOOK_URL and WEBHOOK_SECRET from env vars; validates both before making HTTP call"
    - "httpx.post used for HTTP calls with timeout=30; exits 0 on 2xx, 1 on non-2xx or exception"
    - "Volume mounted read-only (:ro) in docker-compose for static config files"
    - "ROUTING_CONFIG_PATH set explicitly in compose environment section (not .env) so it's always present"

key-files:
  created:
    - src/bot/cli.py
    - tests/test_cli.py
    - channels.yaml
  modified:
    - pyproject.toml
    - docker-compose.yml

key-decisions:
  - "Used httpx (already a project dependency) for CLI HTTP calls — no new runtime dependency needed"
  - "pyyaml>=6,<7 was already added by Wave 1 (02-01); not duplicated in requirements.txt"
  - "ROUTING_CONFIG_PATH set in docker-compose environment section (not .env) so the path is always injected when using Docker, without requiring operators to add it to .env"
  - "Volume mounted :ro (read-only) for channels.yaml per T-02-09 threat mitigation"
  - "console_scripts entry point uses setuptools.backends.legacy:build per plan D-07 spec"

patterns-established:
  - "CLI tool pattern: argparse + env var validation + httpx.post + json.dumps(response.json()) + sys.exit(0/1)"
  - "Docker config pattern: static config files mounted read-only via volumes; path injected via environment section"

requirements-completed: [INTG-02, DEPLOY-02]

# Metrics
duration: 12min
completed: 2026-06-14
---

# Phase 2 Plan 02: Routing and CLI — CLI Tool and Docker Volume Summary

**release-notify CLI with argparse + httpx POSTing to /webhook, registered as console_scripts entry point via setuptools, with channels.yaml mounted read-only into Docker container at ROUTING_CONFIG_PATH**

## Performance

- **Duration:** 12 min
- **Started:** 2026-06-14T00:00:00Z
- **Completed:** 2026-06-14T00:12:00Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments

- Created `src/bot/cli.py` with `main()` entry point: argparse for `--project`, `--version`, `--message`; reads `WEBHOOK_URL` and `WEBHOOK_SECRET` from env; validates both; POSTs to `/webhook` with Bearer auth; prints JSON response; exits 0 on 2xx, 1 on non-2xx or exception
- Added `[build-system]`, `[project]`, `[project.scripts]`, and `[tool.setuptools.packages.find]` to `pyproject.toml` without disturbing `[tool.pytest.ini_options]`; `pip install -e .` now registers `release-notify` on PATH
- Updated `docker-compose.yml` to mount `./channels.yaml:/etc/bot/channels.yaml:ro` and inject `ROUTING_CONFIG_PATH=/etc/bot/channels.yaml` via the `environment` section; created sample `channels.yaml` for operators
- 5 new CLI unit tests pass alongside all 31 Wave-1 tests (36 total)

## Task Commits

Note: The orchestrator handles commits after review per plan instructions.

1. **Task 1: CLI tool release-notify (TDD RED)** - tests/test_cli.py created (failing import)
2. **Task 1: CLI tool release-notify (TDD GREEN)** - src/bot/cli.py created; pyproject.toml updated; all 5 CLI tests pass
3. **Task 2: Docker volume mount** - docker-compose.yml updated; channels.yaml created

## Files Created/Modified

- `src/bot/cli.py` — release-notify CLI entry point; argparse + env var validation + httpx POST + sys.exit
- `tests/test_cli.py` — 5 unit tests: success/non-2xx/missing WEBHOOK_URL/missing WEBHOOK_SECRET/network error
- `pyproject.toml` — added [build-system], [project], [project.scripts] (release-notify = "bot.cli:main"), [tool.setuptools.packages.find]; [tool.pytest.ini_options] preserved unchanged
- `docker-compose.yml` — added volumes mount and environment section; env_file and restart preserved
- `channels.yaml` — sample operator config at project root; valid YAML; mounted read-only into container

## Decisions Made

- Used `httpx` (already a project dependency from Wave 1) for CLI HTTP calls — avoids adding `requests` or other HTTP libraries
- `pyyaml>=6,<7` was already added by Wave 1 (02-01); not duplicated in `requirements.txt`
- `ROUTING_CONFIG_PATH` set in the `environment` section of `docker-compose.yml` (not `.env`) so it is always present when running via Docker without operator action
- Volume mounted `:ro` (read-only) per threat T-02-09 mitigation — container process cannot write back to host config

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - both tasks completed cleanly on first attempt.

## User Setup Required

None — no external service configuration required for this plan. Operators fill in real Telegram channel IDs in `channels.yaml` before starting the bot container.

## Threat Surface Scan

All security-relevant surfaces were covered by the plan's threat model:

| Threat ID | Status |
|-----------|--------|
| T-02-07 | Mitigated — CLI never prints WEBHOOK_SECRET; only used in Authorization header |
| T-02-09 | Mitigated — volume mounted `:ro` in docker-compose.yml |

No new threat surface introduced beyond what was analyzed in the plan's threat model.

## Next Phase Readiness

- Phase 2 is now complete: both integration modes (curl and `release-notify`) work against the config-driven routing bot
- `pip install -e .` makes `release-notify` available on PATH as a console_scripts entry point
- Docker container reads routing config from `channels.yaml` via the volume mount at `ROUTING_CONFIG_PATH`
- Full test suite: 36 tests passing (0 failures)
- Ready for Phase 3 whenever planned

## Self-Check: PASSED

All created files verified to exist on disk:
- `src/bot/cli.py` — FOUND
- `tests/test_cli.py` — FOUND
- `channels.yaml` — FOUND
- `pyproject.toml` — FOUND (modified)
- `docker-compose.yml` — FOUND (modified)
- `.planning/phases/02-routing-and-cli/02-02-SUMMARY.md` — FOUND

All acceptance criteria passed. Full test suite: 36/36 tests passing.

---
*Phase: 02-routing-and-cli*
*Completed: 2026-06-14*
