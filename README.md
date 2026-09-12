# TG Release Bot

A lightweight Telegram bot that receives release events from any CI/CD pipeline and posts formatted notifications to a configured Telegram channel — with a single `curl` call.

```
CI/CD pipeline ──> POST /webhook ──> release-bot ──> sendMessage ──> Telegram channel
```

## Features

- **Any CI/CD system** — GitHub Actions, GitLab CI, Jenkins, Bitbucket, or a bare `curl`
- **Shared-secret auth** — `Authorization: Bearer <token>` header; returns 401 on bad/missing tokens
- **JSON responses** — every response is `{"ok": bool, "detail": "..."}` for easy pipeline scripting
- **Docker-first** — ships as a container; all config via environment variables, nothing hardcoded
- **Fail-fast startup** — missing env vars cause a non-zero exit at boot, not a silent runtime crash
- **AI release notes** — turn commit messages into concise, audience-appropriate release notes with OpenAI or any OpenAI-compatible API

## Quick start

### 1. Get a bot token

Message [@BotFather](https://t.me/BotFather) on Telegram → `/newbot` → copy the token.

Add the bot to your channel and get the chat ID (e.g. via `@userinfobot`).

### 2. Run with Docker Compose

```bash
cp .env.example .env
# Edit .env with your real values
docker compose up -d
```

### 3. Send a release notification

```bash
curl -X POST http://localhost:8080/webhook \
  -H "Authorization: Bearer your-shared-secret-here" \
  -H "Content-Type: application/json" \
  -d '{"project": "my-service", "version": "1.2.3", "message": "Bug fixes and performance improvements."}'
```

The bot posts to your Telegram channel:

```
my-service v1.2.3

Bug fixes and performance improvements.
```

## Configuration

All configuration is via environment variables (or a `.env` file for local dev).

| Variable | Required | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | ✓ | Bot API token from @BotFather |
| `ROUTING_CONFIG_PATH` | ✓ | Path to `channels.yaml` routing config |
| `WEBHOOK_SECRET` | ✓ | Shared secret for `Authorization: Bearer` header |
| `HOST` | — | Bind address (default: `0.0.0.0`) |
| `PORT` | — | Listen port (default: `8080`) |
| `OPENAI_API_KEY` | — | Enables AI release-note generation when a request includes `commits` |
| `OPENAI_MODEL` | — | Default model for AI release notes (default: `gpt-4.1-nano`) |
| `OPENAI_BASE_URL` | — | OpenAI-compatible endpoint (default: `https://api.openai.com/v1`) |

## API

### `POST /webhook`

Send a release notification.

**Headers**

```
Authorization: Bearer <WEBHOOK_SECRET>
Content-Type: application/json
```

**Body**

Provide either `message`, `commits` (which the bot summarizes with the LLM or formats as bullet points), or both:

```json
{
  "project": "my-service",
  "version": "1.2.3",
  "message": "Optional custom message or header notes",
  "commits": "- fix: crash on launch (abc1234)\n- feat: added notifications (def5678)",
  "artifacts": [
    {"name": "APK Download", "url": "https://example.com/app.apk"}
  ]
}
```

**Responses**

| Status | Body | Meaning |
|---|---|---|
| `200` | `{"ok": true, "detail": "Sent to N/M channels", "results": [...]}` | Notification delivered |
| `401` | `{"ok": false, "detail": "Unauthorized"}` | Missing or invalid token |
| `404` | `{"ok": false, "detail": "Unknown project: '...'"` | Project not found in routing config |
| `422` | `{"ok": false, "detail": "..."}` | Malformed request body |
| `500` | `{"ok": false, "detail": "..."}` | Telegram delivery error |

### AI-generated release notes

Include `commits` in a release payload to generate readable notes automatically. The field accepts either a newline-delimited string or a JSON array of commit messages. With `OPENAI_API_KEY` configured, the bot calls the configured OpenAI-compatible chat-completions endpoint; this works with OpenAI as well as compatible providers such as Ollama, vLLM, Groq, and DeepSeek.

If `message` is also provided, it is retained above the generated notes. If no API key is configured, AI is disabled for the project, or the provider request fails or times out, the bot still delivers the notification with the commits formatted as a bullet list.

Set the optional environment variables in `.env` (or your container environment):

```dotenv
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=gpt-4.1-nano
OPENAI_BASE_URL=https://api.openai.com/v1
```

You can customize the model and prompts for each project in `channels.yaml`:

```yaml
projects:
  mobile-app:
    channels:
      - "-1001234567890"
    llm:
      enabled: true
      system: "You write concise mobile app release notes for end users."
      prompt: >
        Write 2–5 friendly plain-text bullet points from these commits.
        Match the language of the commits. No headings or hype.
      model: "gpt-4.1-nano"
```

Set `llm.enabled: false` for a project that should always use the deterministic commit-list fallback. The project prompt may include `{commits}`; when it does, the bot replaces that placeholder with the submitted commit text.

## CI/CD integration examples

### GitHub Actions (Sending Commits for LLM Summarization)

```yaml
- name: Notify release-bot
  env:
    BEFORE: ${{ github.event.before }}
    SHA: ${{ github.sha }}
  run: |
    # Collect commit log
    if [ "${{ github.event_name }}" = "push" ] && [ -n "$BEFORE" ] && [ "$BEFORE" != "0000000000000000000000000000000000000000" ]; then
      RANGE="${BEFORE}..${SHA}"
    else
      RANGE="-20"
    fi
    COMMITS=$(git log --pretty=format:'- %s (%h)' "$RANGE" 2>/dev/null | head -40)
    [ -z "$COMMITS" ] && COMMITS=$(git log -15 --pretty=format:'- %s (%h)')

    # Send commits to release-bot (LLM processes notes and posts to Telegram)
    jq -n \
      --arg project "stovo-android" \
      --arg version "${{ steps.patch.outputs.version }}" \
      --arg commits "$COMMITS" \
      '{project: $project, version: $version, commits: $commits}' | \
    curl -fsSL -X POST "${{ secrets.RELEASE_BOT_URL }}/webhook" \
      -H "Authorization: Bearer ${{ secrets.RELEASE_BOT_SECRET }}" \
      -H "Content-Type: application/json" \
      -d @-
```

### GitLab CI

```yaml
notify:
  script:
    - |
      COMMITS=$(git log -10 --pretty=format:'- %s (%h)')
      jq -n \
        --arg project "$CI_PROJECT_NAME" \
        --arg version "${CI_COMMIT_TAG:-$CI_COMMIT_SHORT_SHA}" \
        --arg commits "$COMMITS" \
        '{project: $project, version: $version, commits: $commits}' | \
      curl -fsSL -X POST "$RELEASE_BOT_URL/webhook" \
        -H "Authorization: Bearer $RELEASE_BOT_SECRET" \
        -H "Content-Type: application/json" \
        -d @-
```

### Plain shell / any pipeline

```bash
curl -fsSL -X POST "$RELEASE_BOT_URL/webhook" \
  -H "Authorization: Bearer $RELEASE_BOT_SECRET" \
  -H "Content-Type: application/json" \
  -d "{\"project\": \"my-app\", \"version\": \"$VERSION\", \"message\": \"$RELEASE_NOTES\"}"
```

## Docker image

Pre-built images are published to GitHub Container Registry:

```bash
docker pull ghcr.io/left-try/release-bot:latest
```

```bash
docker run -d \
  -p 8080:8080 \
  -e TELEGRAM_BOT_TOKEN=... \
  -e TELEGRAM_CHAT_ID=... \
  -e WEBHOOK_SECRET=... \
  ghcr.io/left-try/release-bot:latest
```

## Development

**Requirements:** Python 3.12+

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in values
uvicorn bot.main:create_app --factory --reload
```

**Run tests:**

```bash
pytest
```

Tests use `httpx.AsyncClient` against the ASGI app directly — no real Telegram calls, no network required.

**Build Docker image:**

```bash
docker build -t release-bot .
```

## License

[MIT](LICENSE)
