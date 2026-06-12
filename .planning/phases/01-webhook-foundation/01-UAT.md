---
status: testing
phase: 01-webhook-foundation
source: [01-VERIFICATION.md]
started: 2026-06-12T00:00:00Z
updated: 2026-06-12T00:00:00Z
---

## Current Test

number: 1
name: Real curl POST triggers Telegram message
expected: |
  A curl POST to the running webhook endpoint with a valid Authorization header causes
  a message to appear in the configured Telegram channel.
awaiting: user response

## Tests

### 1. Real curl POST triggers Telegram message
expected: A `curl POST` to the running webhook endpoint with a valid Authorization header and JSON payload causes a message to appear in the configured Telegram channel
result: [pending]

### 2. Docker container starts with real env vars
expected: `docker compose up` (with `.env` containing real TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, WEBHOOK_SECRET) starts the bot and it listens on port 8080
result: [pending]

### 3. Docker container exits without env vars
expected: Starting the Docker container with no env vars (or empty values) causes the process to exit non-zero (code 3) at startup due to the lifespan validation
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
