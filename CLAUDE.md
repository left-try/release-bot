<!-- GSD:project-start source:PROJECT.md -->

## Project

**TG Release Bot**

A Python-based Telegram bot that receives release events from CI/CD pipelines (via HTTP webhook or CLI) and posts formatted release notifications to configured Telegram channels. Channel-to-project mappings are declared in a YAML/JSON config file, making the bot easy to integrate with any pipeline (GitHub Actions, GitLab CI, Jenkins, etc.) through a single API call.

**Core Value:** Any CI/CD pipeline can post a release to the right Telegram channel(s) with one command — no Telegram knowledge required from the pipeline author.

### Constraints

- **Tech Stack**: Python — preferred language; good Telegram library ecosystem
- **Deployment**: Docker — must run as a container; no host-specific dependencies
- **Integration**: Webhook + CLI — must be callable from any CI/CD system with just `curl` or a simple script
- **Auth**: Shared secret token — passed in request header; no per-project key management overhead
- **Config**: YAML/JSON file — channel mappings in source control, no database

<!-- GSD:project-end -->

<!-- GSD:stack-start source:STACK.md -->

## Technology Stack

Technology stack not yet documented. Will populate after codebase mapping or first phase.
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->

## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->

## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:skills-start source:skills/ -->

## Project Skills

No project skills found. Add skills to any of: `.claude/skills/`, `.agents/skills/`, `.cursor/skills/`, `.github/skills/`, or `.codex/skills/` with a `SKILL.md` index file.
<!-- GSD:skills-end -->

<!-- GSD:workflow-start source:GSD defaults -->

## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:

- `/gsd-quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd-debug` for investigation and bug fixing
- `/gsd-execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:profile-start -->

## Developer Profile

> Profile not yet configured. Run `/gsd-profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
