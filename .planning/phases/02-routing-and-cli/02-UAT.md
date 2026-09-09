---
status: testing
phase: 02-routing-and-cli
source: [02-01-SUMMARY.md, 02-02-SUMMARY.md]
started: 2026-06-16T00:00:00Z
updated: 2026-06-16T00:00:00Z
---

## Current Test
<!-- OVERWRITE each test - shows where we are -->

number: 1
name: Cold Start Smoke Test
expected: |
  Kill any running server/service. Clear ephemeral state (temp DBs, caches, lock files). Start the application from scratch (docker compose up, or uvicorn directly with env vars set). Server boots without errors and a basic request (e.g. a POST to /webhook for a known project) returns a live response.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: Kill any running server/service. Clear ephemeral state (temp DBs, caches, lock files). Start the application from scratch (docker compose up, or uvicorn directly with env vars set). Server boots without errors and a basic request (e.g. a POST to /webhook for a known project) returns a live response.
result: [pending]

### 2. Post a Release for a Known Project
expected: POST to /webhook with a known project name (from channels.yaml) delivers the message to all Telegram channel(s) mapped to that project.
result: [pending]

### 3. Post a Release for an Unknown Project
expected: POST to /webhook with a project name not present in channels.yaml returns a clear 404-style error response, and no message is sent to any Telegram channel.
result: [pending]

### 4. Multi-Channel Fanout
expected: A project mapped to two or more channel IDs in channels.yaml receives the release message in all of its mapped channels when posted.
result: [pending]

### 5. release-notify CLI Posts a Release
expected: Running the release-notify CLI (in place of curl) with project name, version, and message arguments posts the release and delivers a Telegram message, without the user writing any curl/HTTP code.
result: [pending]

### 6. Docker Volume-Mounted Config
expected: Starting the bot via docker compose up reads project→channel mappings from channels.yaml mounted into the container (not baked into the image), and the bot uses the mounted file's content to route a POST.
result: [pending]

## Summary

total: 6
passed: 0
issues: 0
pending: 6
skipped: 0
blocked: 0

## Gaps

[none yet]
